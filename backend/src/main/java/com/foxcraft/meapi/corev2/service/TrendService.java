package com.foxcraft.meapi.corev2.service;

import com.foxcraft.meapi.auth.access.AccessScope;
import com.foxcraft.meapi.auth.access.AccessService;
import com.foxcraft.meapi.corev2.dto.request.OutcomeFilter;
import com.foxcraft.meapi.corev2.dto.request.TrendGranularity;
import com.foxcraft.meapi.corev2.dto.request.TrendRequest;
import com.foxcraft.meapi.corev2.dto.response.KpiBreakdownResponse;
import com.foxcraft.meapi.corev2.dto.response.KpiDetailResponse;
import com.foxcraft.meapi.corev2.dto.response.KpiTrendResponse;
import com.foxcraft.meapi.corev2.dto.response.ProgramSummaryResponse;
import com.foxcraft.meapi.corev2.dto.response.ProjectSummaryResponse;
import com.foxcraft.meapi.corev2.dto.response.TrendPointResponse;
import com.foxcraft.meapi.corev2.mapper.CoreV2Mapper;
import com.foxcraft.meapi.corev2.model.AdminAreas;
import com.foxcraft.meapi.corev2.model.AdminLevel;
import com.foxcraft.meapi.corev2.model.AggregationMethod;
import com.foxcraft.meapi.corev2.model.Kpi;
import com.foxcraft.meapi.corev2.model.KpiMeasurement;
import com.foxcraft.meapi.corev2.model.KpiOutcome;
import com.foxcraft.meapi.corev2.model.KpiStatus;
import com.foxcraft.meapi.corev2.model.KpiTargetBaseline;
import com.foxcraft.meapi.corev2.model.Program;
import com.foxcraft.meapi.corev2.model.Project;
import com.foxcraft.meapi.corev2.model.TargetBaselineType;
import com.foxcraft.meapi.corev2.repository.CoreV2Specifications;
import com.foxcraft.meapi.corev2.repository.KpiRepository;
import com.foxcraft.meapi.corev2.repository.KpiTargetBaselineRepository;
import com.foxcraft.meapi.corev2.repository.ProgramKpiRepository;
import com.foxcraft.meapi.corev2.repository.ProgramRepository;
import com.foxcraft.meapi.corev2.repository.ProjectKpiRepository;
import com.foxcraft.meapi.corev2.repository.ProjectRepository;
import com.foxcraft.meapi.lib.Quarter;
import jakarta.persistence.EntityManager;
import jakarta.persistence.Tuple;
import jakarta.persistence.criteria.CriteriaBuilder;
import jakarta.persistence.criteria.CriteriaQuery;
import jakarta.persistence.criteria.Expression;
import jakarta.persistence.criteria.Path;
import jakarta.persistence.criteria.Root;
import jakarta.persistence.criteria.Selection;
import lombok.RequiredArgsConstructor;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.TreeMap;
import java.util.UUID;
import java.util.stream.Collectors;

/**
 * KPI trends for the dashboards: per KPI, one point per year (or quarter) with the value, the
 * target, and progress/variance against the baseline.
 *
 * Outcomes and targets are read with one grouped query each (per KPI and reporting period) over
 * the same filter and access scope as the dashboard metrics: only total rows unless a disaggregate
 * is asked for, within the caller's tenant/program/project, published or donor KPIs only where the
 * role says so. The grouped rows are then rolled up into the requested periods with the KPI's
 * aggregation method, the same way the headline metric is:
 * - SUM, COUNT, DISTINCT_COUNT: the sum;
 * - LATEST: the latest reporting period inside the year/quarter (a snapshot, not a sum over time),
 *   its rows added across projects and areas, or averaged for a KPI measured in %;
 * - the averaging methods: where every row carries its numerator and denominator, the sum of the
 *   numerators over the sum of the denominators; otherwise (e.g. outcomes entered by hand) the mean.
 * Progress and variance are then computed from those aggregates (TrendCalculator's formulas), so a
 * small project doesn't weigh as much as a large one.
 */
@Service("v2TrendService")
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class TrendService {
    private final EntityManager entityManager;
    private final KpiRepository kpiRepository;
    private final KpiTargetBaselineRepository targetBaselineRepository;
    private final ProgramRepository programRepository;
    private final ProgramKpiRepository programKpiRepository;
    private final ProjectKpiRepository projectKpiRepository;
    private final ProjectRepository projectRepository;
    private final AccessService access;
    private final CoreV2Mapper mapper;

    public List<KpiTrendResponse> trends(TrendRequest request) {
        TrendGranularity granularity = request.granularity() == null ? TrendGranularity.YEARS : request.granularity();
        OutcomeFilter filter = request.filter() == null ? OutcomeFilter.NONE : request.filter();
        AccessScope scope = access.scope();

        List<Kpi> kpis = kpiRepository.findAllById(request.kpiIds()).stream()
                .filter(k -> !scope.policy().donorKpisOnly() || k.isDonorRelevant())
                .sorted(Comparator.comparing(Kpi::getCode, CoreV2Codes.NATURAL_ORDER))
                .toList();
        if (kpis.isEmpty()) {
            return List.of();
        }
        Set<UUID> kpiIds = kpis.stream().map(Kpi::getId).collect(Collectors.toSet());

        Specification<KpiOutcome> outcomes = CoreV2Specifications.outcomes(filter, true)
                .and(CoreV2Specifications.visibleOutcomes(scope))
                .and(kpiIn(kpiIds));
        Specification<KpiTargetBaseline> targets = CoreV2Specifications.<KpiTargetBaseline>measurementDimensions(filter, true)
                .and(CoreV2Specifications.visibleMeasurements(scope))
                .and(kpiIn(kpiIds))
                .and(typeIs(TargetBaselineType.TARGET));
        // baselines predate the filtered period, so the period filter doesn't apply to them
        Specification<KpiTargetBaseline> baselines = CoreV2Specifications.<KpiTargetBaseline>measurementDimensions(filter, false)
                .and(CoreV2Specifications.visibleMeasurements(scope))
                .and(kpiIn(kpiIds))
                .and(typeIs(TargetBaselineType.BASELINE));

        Map<UUID, List<PeriodSum>> actualRows = periodSums(KpiOutcome.class, outcomes);
        Map<UUID, List<PeriodSum>> targetRows = periodSums(KpiTargetBaseline.class, targets);
        Map<UUID, List<KpiTargetBaseline>> baselineRows = targetBaselineRepository.findAll(baselines).stream()
                .collect(Collectors.groupingBy(b -> b.getKpi().getId()));

        List<KpiTrendResponse> result = new ArrayList<>();
        for (Kpi kpi : kpis) {
            AggregationMethod method = kpi.getAggregationMethod();
            boolean percent = measuredInPercent(kpi.getUnit());
            BigDecimal baseline = baseline(method, percent, baselineRows.getOrDefault(kpi.getId(), List.of()));
            result.add(new KpiTrendResponse(kpi.getId(), kpi.getCode(), kpi.getName(), kpi.getUnit(), method,
                    granularity, baseline,
                    points(method, percent, granularity, baseline, actualRows.getOrDefault(kpi.getId(), List.of()),
                            targetRows.getOrDefault(kpi.getId(), List.of()))));
        }
        return result;
    }

    /**
     * The KPI's yearly values along each of its disaggregates, over the outcomes matching the
     * filter and the caller's access scope (so none for roles limited to totals, or for a
     * sensitive KPI without data:sensitive:view). Only rows broken down by a single disaggregate
     * are used: a cross of two (sex and age group) belongs to neither breakdown.
     */
    public List<KpiBreakdownResponse> breakdowns(OutcomeFilter f) {
        if (f.kpiId() == null || f.kpiId().size() != 1) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "exactly one kpiId is required");
        }
        Kpi kpi = kpiRepository.findById(f.kpiId().get(0)).orElse(null);
        if (kpi == null) {
            return List.of();
        }
        OutcomeFilter filter = f.forBreakdownOf(kpi.getId());
        Specification<KpiOutcome> spec = CoreV2Specifications.outcomes(filter)
                .and(CoreV2Specifications.visibleOutcomes(access.scope()))
                .and(CoreV2Specifications.breakdownRows());
        return breakdowns(kpi.getAggregationMethod(), measuredInPercent(kpi.getUnit()), disaggregateSums(spec));
    }

    /**
     * One KPI across the levels it is reported at: the institution, each program it is linked to
     * and each project reporting it (per program), with how many of those are on track, at risk
     * or off track. Every level is computed from its own outcomes matching the filter, within the
     * caller's access; the filter's own KPI, program and project picks don't apply here.
     */
    public KpiDetailResponse kpiDetail(UUID kpiId, OutcomeFilter f) {
        AccessScope scope = access.scope();
        Kpi kpi = kpiRepository.findById(kpiId)
                .filter(k -> !scope.policy().donorKpisOnly() || k.isDonorRelevant())
                .orElseThrow(() -> CoreV2Errors.notFound("Kpi", kpiId));
        OutcomeFilter filter = new OutcomeFilter(null, null, null, null, f.year(), f.quarter(), f.month(),
                f.admin0En(), f.region(), f.admin1En(), f.disaggregate(), f.status(), f.onTrack(), f.datasetId());
        Set<UUID> one = Set.of(kpiId);

        KpiDetailResponse.Performance institution = performance(null, null, null, null, null,
                trendOf(one, filter));

        Map<UUID, Program> programs = programRepository
                .findAllById(programKpiRepository.findProgramIdsByKpi(kpiId).stream().filter(scope::canSeeProgram)
                        .collect(Collectors.toSet()))
                .stream().collect(Collectors.toMap(Program::getId, p -> p));
        List<KpiDetailResponse.Performance> programRows = programs.values().stream()
                .sorted(Comparator.comparing(Program::getCode, CoreV2Codes.NATURAL_ORDER))
                .map(p -> performance(p.getId(), p.getCode(), p.getName(), null, null,
                        trendOf(one, filter.withProgram(p.getId()))))
                .toList();

        List<Object[]> links = projectKpiRepository.findLinksByKpi(kpiId).stream()
                .filter(r -> scope.canSeeProject((UUID) r[0]) && programs.containsKey((UUID) r[1]))
                .toList();
        Map<UUID, Project> projects = projectRepository
                .findAllById(links.stream().map(r -> (UUID) r[0]).collect(Collectors.toSet()))
                .stream().collect(Collectors.toMap(Project::getId, p -> p));
        List<KpiDetailResponse.Performance> projectRows = links.stream()
                .filter(r -> projects.containsKey((UUID) r[0]))
                .map(r -> {
                    Project project = projects.get((UUID) r[0]);
                    Program program = programs.get((UUID) r[1]);
                    return performance(project.getId(), project.getCode(), project.getName(), program.getId(),
                            program.getCode(),
                            trendOf(one, filter.withProgram(program.getId()).withProject(project.getId())));
                })
                .sorted(Comparator.comparing(KpiDetailResponse.Performance::code, CoreV2Codes.NATURAL_ORDER)
                        .thenComparing(KpiDetailResponse.Performance::programCode, CoreV2Codes.NATURAL_ORDER))
                .toList();

        return new KpiDetailResponse(kpi.getId(), kpi.getCode(), kpi.getName(), kpi.getDetails(), kpi.getCategory(),
                kpi.getUnit(), kpi.getAggregationMethod(), institution, programRows.size(),
                projectRows.stream().map(KpiDetailResponse.Performance::id).distinct().count(),
                statusCounts(programRows), statusCounts(projectRows), programRows, projectRows);
    }

    /** The single KPI's trend under the filter; null when the caller may not see the KPI. */
    private KpiTrendResponse trendOf(Set<UUID> kpiId, OutcomeFilter filter) {
        List<KpiTrendResponse> trends = trends(new TrendRequest(kpiId, filter, TrendGranularity.YEARS));
        return trends.isEmpty() ? null : trends.get(0);
    }

    /** A level's headline figures: those of its latest year with data. */
    static KpiDetailResponse.Performance performance(UUID id, String code, String name, UUID programId,
            String programCode, KpiTrendResponse trend) {
        List<TrendPointResponse> points = trend == null ? List.of() : trend.points();
        TrendPointResponse latest = points.stream().filter(p -> p.outcomeCount() > 0)
                .reduce((first, second) -> second).orElse(null);
        return new KpiDetailResponse.Performance(id, code, name, programId, programCode,
                latest == null ? null : latest.year(),
                latest == null ? null : latest.value(),
                latest == null ? null : latest.target(),
                trend == null ? null : trend.baseline(),
                latest == null ? null : latest.progress(),
                latest == null ? null : latest.variance(),
                latest == null ? KpiStatus.NO_TARGET : latest.status(),
                points.stream().mapToLong(TrendPointResponse::outcomeCount).sum(), points);
    }

    static KpiDetailResponse.StatusCounts statusCounts(List<KpiDetailResponse.Performance> rows) {
        Map<KpiStatus, Long> counts = rows.stream()
                .collect(Collectors.groupingBy(KpiDetailResponse.Performance::status, Collectors.counting()));
        return new KpiDetailResponse.StatusCounts(counts.getOrDefault(KpiStatus.ON_TRACK, 0L),
                counts.getOrDefault(KpiStatus.AT_RISK, 0L), counts.getOrDefault(KpiStatus.OFF_TRACK, 0L),
                counts.getOrDefault(KpiStatus.NO_TARGET, 0L));
    }

    /**
     * The institutional dashboard's program cards: per visible program, its projects and KPIs, the
     * years with data, and how many of its KPIs are on track, at risk or off track in their latest
     * year with data, from the program's own outcomes and targets matching the filter (which can
     * also narrow the programs and KPIs).
     */
    public List<ProgramSummaryResponse> programSummaries(OutcomeFilter filter) {
        AccessScope scope = access.scope();
        List<Program> programs = programRepository.findAll(CoreV2Specifications.idIn(scope.programIds())).stream()
                .filter(p -> !has(filter.programId()) || filter.programId().contains(p.getId()))
                .sorted(Comparator.comparing(Program::getCode, CoreV2Codes.NATURAL_ORDER))
                .toList();
        if (programs.isEmpty()) {
            return List.of();
        }
        List<UUID> programIds = programs.stream().map(Program::getId).toList();
        Map<UUID, Set<UUID>> kpisByProgram = pairs(programKpiRepository.findKpiIdsByPrograms(programIds));
        Map<UUID, Set<UUID>> projectsByProgram = pairs(projectKpiRepository.findProjectIdsByPrograms(programIds));
        // plus the projects put in a program (even before they have indicators)
        pairs(projectRepository.findProgramProjectPairs(programIds))
                .forEach((program, ids) -> projectsByProgram.computeIfAbsent(program, k -> new HashSet<>()).addAll(ids));
        // the visible projects of all the programs, once, for their years, budgets and areas
        Map<UUID, Project> projectsById = projectRepository
                .findAllById(projectsByProgram.values().stream().flatMap(Set::stream).filter(scope::canSeeProject)
                        .collect(Collectors.toSet()))
                .stream().collect(Collectors.toMap(Project::getId, p -> p));

        List<ProgramSummaryResponse> result = new ArrayList<>();
        for (Program program : programs) {
            Set<UUID> kpiIds = wanted(kpisByProgram.getOrDefault(program.getId(), Set.of()), filter);
            List<UUID> projectIds = projectsByProgram.getOrDefault(program.getId(), Set.of()).stream()
                    .filter(scope::canSeeProject).sorted().toList();
            List<KpiTrendResponse> trends = kpiIds.isEmpty() ? List.of()
                    : trends(new TrendRequest(kpiIds, filter.withProgram(program.getId()), TrendGranularity.YEARS));

            Tally tally = tally(trends);
            Portfolio portfolio = portfolio(projectIds.stream().map(projectsById::get).filter(Objects::nonNull)
                    .toList()).preferring(program);
            result.add(new ProgramSummaryResponse(program.getId(), program.getCode(), program.getName(),
                    program.getSummary(), projectIds.size(), projectIds, trends.size(), tally.firstYear(), tally.lastYear(),
                    tally.count(KpiStatus.ON_TRACK), tally.count(KpiStatus.AT_RISK), tally.count(KpiStatus.OFF_TRACK),
                    tally.count(KpiStatus.NO_TARGET), tally.outcomes(), portfolio.startYear(), portfolio.endYear(),
                    portfolio.budgets(), portfolio.areas()));
        }
        return result;
    }

    /**
     * Project cards and headers: per project the caller can see, its KPIs, years with data and
     * KPI status counts (each KPI's latest year with data), from the project's own outcomes
     * matching the filter. The filter's programs and projects (and `projectIds`, e.g. one page of
     * a list) say which projects: those reporting under the programs, or just those projects.
     * `status` sums the project up: its worst KPI status among those with a target.
     */
    public List<ProjectSummaryResponse> projectSummaries(Collection<UUID> projectIds, OutcomeFilter filter) {
        AccessScope scope = access.scope();
        List<UUID> programs = has(filter.programId()) ? filter.programId() : List.of();
        List<UUID> only = has(filter.projectId()) ? filter.projectId() : null;
        programs.forEach(access::requireProgram);
        if (only != null)
            only.forEach(access::requireProject);
        UUID programId = programs.size() == 1 ? programs.get(0) : null;
        List<Object[]> links = projectKpiRepository
                .findKpiLinks(programId, only != null && only.size() == 1 ? only.get(0) : null).stream()
                .filter(r -> programs.isEmpty() || programs.contains((UUID) r[2]))
                .toList();
        Map<UUID, Set<UUID>> kpisByProject = pairs(links);
        Map<UUID, Set<UUID>> programsByProject = pairs(links.stream().map(r -> new Object[] { r[0], r[2] }).toList());
        // projects put in a program count too, even before they have indicators
        Set<UUID> projectKeys = new HashSet<>(kpisByProject.keySet());
        for (Object[] declared : projectRepository.findProjectProgramPairs()) {
            if (programs.isEmpty() || programs.contains((UUID) declared[1])) {
                projectKeys.add((UUID) declared[0]);
                programsByProject.computeIfAbsent((UUID) declared[0], k -> new HashSet<>()).add((UUID) declared[1]);
            }
        }
        List<Project> projects = projectRepository.findAllById(projectKeys).stream()
                .filter(p -> scope.canSeeProject(p.getId()))
                .filter(p -> only == null || only.contains(p.getId()))
                .filter(p -> projectIds == null || projectIds.contains(p.getId()))
                .sorted(Comparator.comparing(Project::getCode, CoreV2Codes.NATURAL_ORDER))
                .toList();

        List<ProjectSummaryResponse> result = new ArrayList<>();
        for (Project project : projects) {
            Set<UUID> kpiIds = wanted(kpisByProject.getOrDefault(project.getId(), Set.of()), filter);
            List<KpiTrendResponse> trends = kpiIds.isEmpty() ? List.of()
                    : trends(new TrendRequest(kpiIds, filter.withProject(project.getId()), TrendGranularity.YEARS));
            Tally tally = tally(trends);
            result.add(new ProjectSummaryResponse(project.getId(), project.getCode(), project.getName(),
                    project.getSummary(), project.getCurrency(), programId,
                    programsByProject.getOrDefault(project.getId(), Set.of()).stream()
                            .filter(scope::canSeeProgram).sorted().toList(),
                    trends.stream().map(KpiTrendResponse::kpiId).toList(), tally.firstYear(), tally.lastYear(),
                    tally.count(KpiStatus.ON_TRACK), tally.count(KpiStatus.AT_RISK), tally.count(KpiStatus.OFF_TRACK),
                    tally.count(KpiStatus.NO_TARGET), tally.outcomes(), tally.worst(), project.getStartYear(),
                    project.getEndYear(), project.getBudget(), project.getStatus(), mapper.toUser(project.getManager()),
                    project.getAreas()));
        }
        return result;
    }

    /** A program's projects taken together: the years they span, their budgets per currency and where they work. */
    record Portfolio(Integer startYear, Integer endYear, Map<String, BigDecimal> budgets, AdminAreas areas) {

        /** What is recorded on the program itself (years, grant value, areas) takes the place of the roll-up. */
        Portfolio preferring(Program program) {
            AdminAreas own = program.getAreas();
            boolean ownAreas = own != null && java.util.stream.Stream
                    .of(own.getRegion(), own.getAdmin0(), own.getAdmin1(), own.getAdmin2())
                    .anyMatch(l -> l != null && !l.isEmpty());
            return new Portfolio(
                    program.getStartYear() != null ? program.getStartYear() : startYear,
                    program.getEndYear() != null ? program.getEndYear() : endYear,
                    program.getBudget() != null
                            ? Map.of(program.getCurrency() == null ? "" : program.getCurrency(), program.getBudget())
                            : budgets,
                    ownAreas ? own : areas);
        }
    }

    static Portfolio portfolio(List<Project> projects) {
        Integer start = null;
        Integer end = null;
        Map<String, BigDecimal> budgets = new TreeMap<>();
        Set<String> regions = new java.util.TreeSet<>();
        Set<String> admin0 = new java.util.TreeSet<>();
        Set<String> admin1 = new java.util.TreeSet<>();
        Set<String> admin2 = new java.util.TreeSet<>();
        for (Project p : projects) {
            if (p.getStartYear() != null)
                start = start == null ? p.getStartYear() : Math.min(start, p.getStartYear());
            if (p.getEndYear() != null)
                end = end == null ? p.getEndYear() : Math.max(end, p.getEndYear());
            if (p.getBudget() != null)
                budgets.merge(p.getCurrency() == null ? "" : p.getCurrency(), p.getBudget(), BigDecimal::add);
            AdminAreas a = p.getAreas();
            if (a != null) {
                addAll(regions, a.getRegion());
                addAll(admin0, a.getAdmin0());
                addAll(admin1, a.getAdmin1());
                addAll(admin2, a.getAdmin2());
            }
        }
        return new Portfolio(start, end, budgets,
                new AdminAreas(List.copyOf(regions), List.copyOf(admin0), List.copyOf(admin1), List.copyOf(admin2)));
    }

    private static void addAll(Set<String> target, List<String> values) {
        if (values != null)
            values.stream().filter(v -> v != null && !v.isBlank()).forEach(target::add);
    }

    /** KPI statuses of a set of trends, each KPI judged on its latest period with data. */
    record Tally(Map<KpiStatus, Long> statuses, long outcomes, Integer firstYear, Integer lastYear) {
        long count(KpiStatus status) {
            return statuses.getOrDefault(status, 0L);
        }

        /** The worst status among KPIs judged against a target; NO_TARGET when none has one. */
        KpiStatus worst() {
            for (KpiStatus s : List.of(KpiStatus.OFF_TRACK, KpiStatus.AT_RISK, KpiStatus.ON_TRACK)) {
                if (count(s) > 0)
                    return s;
            }
            return KpiStatus.NO_TARGET;
        }
    }

    static Tally tally(List<KpiTrendResponse> trends) {
        Map<KpiStatus, Long> statuses = new java.util.EnumMap<>(KpiStatus.class);
        long outcomes = 0;
        Integer firstYear = null;
        Integer lastYear = null;
        for (KpiTrendResponse trend : trends) {
            List<TrendPointResponse> withData = trend.points().stream().filter(p -> p.outcomeCount() > 0).toList();
            TrendPointResponse point = withData.isEmpty() ? null : withData.get(withData.size() - 1);
            statuses.merge(point == null ? KpiStatus.NO_TARGET : point.status(), 1L, Long::sum);
            for (TrendPointResponse p : withData) {
                outcomes += p.outcomeCount();
                firstYear = firstYear == null ? p.year() : Math.min(firstYear, p.year());
                lastYear = lastYear == null ? p.year() : Math.max(lastYear, p.year());
            }
        }
        return new Tally(statuses, outcomes, firstYear, lastYear);
    }

    /** The KPIs of a program or project the filter asks for (all of them when it names none). */
    private static Set<UUID> wanted(Set<UUID> kpiIds, OutcomeFilter filter) {
        return has(filter.kpiId())
                ? kpiIds.stream().filter(filter.kpiId()::contains).collect(Collectors.toSet())
                : kpiIds;
    }

    private static boolean has(List<?> values) {
        return values != null && !values.isEmpty();
    }

    private static Map<UUID, Set<UUID>> pairs(List<Object[]> rows) {
        Map<UUID, Set<UUID>> result = new HashMap<>();
        for (Object[] row : rows) {
            result.computeIfAbsent((UUID) row[0], k -> new java.util.HashSet<>()).add((UUID) row[1]);
        }
        return result;
    }

    // ---------------------------------------------------------------- roll-up (pure, unit tested)

    /** Rows measured in % can't be added across projects and areas. */
    static boolean measuredInPercent(String unit) {
        return unit != null && unit.contains("%");
    }

    /**
     * Sum and count of the values of one KPI in one reporting period (as stored: year, quarter?,
     * month?), with the sums of the numerators and denominators of the ratioCount rows having both.
     */
    record PeriodSum(int year, Quarter quarter, Integer month, BigDecimal sum, long count, BigDecimal numerator,
            BigDecimal denominator, long ratioCount) {

        PeriodSum(int year, Quarter quarter, Integer month, BigDecimal sum, long count) {
            this(year, quarter, month, sum, count, null, null, 0);
        }

        /** The quarter the period falls in, from the quarter or the month; null for a whole year. */
        Quarter derivedQuarter() {
            if (quarter != null)
                return quarter;
            return month == null ? null : Quarter.values()[(month - 1) / 3];
        }

        /** Position within the year, for LATEST: month, else a quarter's last month, else year end. */
        int positionInYear() {
            if (month != null)
                return month;
            return quarter != null ? (quarter.ordinal() + 1) * 3 : 13;
        }
    }

    /** A trend point's period. */
    record Bucket(int year, Quarter quarter) implements Comparable<Bucket> {
        private static final Comparator<Bucket> ORDER = Comparator.comparingInt(Bucket::year)
                .thenComparing(b -> b.quarter() == null ? -1 : b.quarter().ordinal());

        @Override
        public int compareTo(Bucket other) {
            return ORDER.compare(this, other);
        }
    }

    static List<TrendPointResponse> points(AggregationMethod method, TrendGranularity granularity, BigDecimal baseline,
            List<PeriodSum> actual, List<PeriodSum> targets) {
        return points(method, false, granularity, baseline, actual, targets);
    }

    static List<TrendPointResponse> points(AggregationMethod method, boolean percent, TrendGranularity granularity,
            BigDecimal baseline, List<PeriodSum> actual, List<PeriodSum> targets) {
        Map<Bucket, List<PeriodSum>> actualByBucket = bucket(actual, granularity);
        Map<Bucket, List<PeriodSum>> targetByBucket = bucket(targets, granularity);
        TreeMap<Bucket, Boolean> buckets = new TreeMap<>();
        actualByBucket.keySet().forEach(b -> buckets.put(b, true));
        targetByBucket.keySet().forEach(b -> buckets.put(b, true));

        List<TrendPointResponse> points = new ArrayList<>();
        for (Bucket b : buckets.keySet()) {
            List<PeriodSum> rows = actualByBucket.getOrDefault(b, List.of());
            BigDecimal value = aggregate(method, percent, rows);
            BigDecimal target = aggregate(method, percent, targetByBucket.getOrDefault(b, List.of()));
            points.add(new TrendPointResponse(b.year(), b.quarter(), value, target,
                    TrendCalculator.progress(value, target, baseline),
                    TrendCalculator.variance(value, target),
                    value == null || target == null ? null : value.compareTo(target) >= 0,
                    KpiStatus.of(value, target),
                    rows.stream().mapToLong(PeriodSum::count).sum()));
        }
        return points;
    }

    /**
     * Groups reporting periods into years or quarters. At quarter granularity, periods of a whole
     * year (no quarter or month) can't be placed in a quarter and are left out.
     */
    static Map<Bucket, List<PeriodSum>> bucket(List<PeriodSum> rows, TrendGranularity granularity) {
        Map<Bucket, List<PeriodSum>> buckets = new HashMap<>();
        for (PeriodSum row : rows) {
            Quarter quarter = granularity == TrendGranularity.QUARTERS ? row.derivedQuarter() : null;
            if (granularity == TrendGranularity.QUARTERS && quarter == null)
                continue;
            buckets.computeIfAbsent(new Bucket(row.year(), quarter), k -> new ArrayList<>()).add(row);
        }
        return buckets;
    }

    static BigDecimal aggregate(AggregationMethod method, List<PeriodSum> rows) {
        return aggregate(method, false, rows);
    }

    /** Combines the reporting periods of one trend point with the KPI's method; null without values. */
    static BigDecimal aggregate(AggregationMethod method, boolean percent, List<PeriodSum> rows) {
        List<PeriodSum> withValues = rows.stream().filter(r -> r.count() > 0 && r.sum() != null).toList();
        if (withValues.isEmpty())
            return null;
        return switch (method) {
            case SUM, COUNT, DISTINCT_COUNT -> withValues.stream().map(PeriodSum::sum)
                    .reduce(BigDecimal.ZERO, BigDecimal::add);
            case LATEST -> {
                int latest = withValues.stream().mapToInt(PeriodSum::positionInYear).max().orElseThrow();
                List<PeriodSum> snapshot = withValues.stream().filter(r -> r.positionInYear() == latest).toList();
                yield percent ? combined(method, true, snapshot)
                        : snapshot.stream().map(PeriodSum::sum).reduce(BigDecimal.ZERO, BigDecimal::add);
            }
            default -> combined(method, percent, withValues);
        };
    }

    /** The ratio of the summed parts when every row has them, else the mean of the rows. */
    private static BigDecimal combined(AggregationMethod method, boolean percent, List<PeriodSum> rows) {
        if (rows.stream().allMatch(r -> r.ratioCount() == r.count() && r.numerator() != null
                && r.denominator() != null)) {
            BigDecimal denominator = rows.stream().map(PeriodSum::denominator).reduce(BigDecimal.ZERO, BigDecimal::add);
            if (denominator.signum() != 0) {
                BigDecimal numerator = rows.stream().map(PeriodSum::numerator).reduce(BigDecimal.ZERO, BigDecimal::add);
                boolean hundred = method == AggregationMethod.PERCENTAGE || (method == AggregationMethod.LATEST && percent);
                return (hundred ? numerator.multiply(BigDecimal.valueOf(100)) : numerator)
                        .divide(denominator, 4, RoundingMode.HALF_UP);
            }
        }
        return mean(rows);
    }

    private static BigDecimal mean(List<PeriodSum> rows) {
        BigDecimal sum = rows.stream().map(PeriodSum::sum).reduce(BigDecimal.ZERO, BigDecimal::add);
        long count = rows.stream().mapToLong(PeriodSum::count).sum();
        return sum.divide(BigDecimal.valueOf(count), 4, RoundingMode.HALF_UP);
    }

    /** Sum and count of one KPI's values for one disaggregate in one reporting period. */
    record DisaggregateSum(Map<String, String> disaggregate, PeriodSum period) {
    }

    /** Rolls single-disaggregate rows up per disaggregate, value and year with the KPI's method. */
    static List<KpiBreakdownResponse> breakdowns(AggregationMethod method, List<DisaggregateSum> rows) {
        return breakdowns(method, false, rows);
    }

    static List<KpiBreakdownResponse> breakdowns(AggregationMethod method, boolean percent,
            List<DisaggregateSum> rows) {
        // key -> value -> that value's reporting periods
        Map<String, Map<String, List<PeriodSum>>> byKey = new TreeMap<>();
        for (DisaggregateSum row : rows) {
            if (row.disaggregate() == null || row.disaggregate().size() != 1)
                continue;
            Map.Entry<String, String> pair = row.disaggregate().entrySet().iterator().next();
            byKey.computeIfAbsent(pair.getKey(), k -> new TreeMap<>())
                    .computeIfAbsent(pair.getValue(), v -> new ArrayList<>()).add(row.period());
        }
        List<KpiBreakdownResponse> result = new ArrayList<>();
        byKey.forEach((key, values) -> {
            List<KpiBreakdownResponse.Segment> segments = new ArrayList<>();
            values.forEach((value, periods) -> {
                Map<Integer, BigDecimal> years = new TreeMap<>();
                bucket(periods, TrendGranularity.YEARS).forEach((bucket, sums) -> {
                    BigDecimal aggregate = aggregate(method, percent, sums);
                    if (aggregate != null)
                        years.put(bucket.year(), aggregate);
                });
                if (!years.isEmpty())
                    segments.add(new KpiBreakdownResponse.Segment(value, years));
            });
            if (!segments.isEmpty())
                result.add(new KpiBreakdownResponse(key, segments));
        });
        return result;
    }

    /**
     * The starting point progress is measured from: the latest baseline of every cell (program,
     * project, admin area, disaggregate), combined with the KPI's method (summed for count/sum
     * KPIs, averaged otherwise).
     */
    static BigDecimal baseline(AggregationMethod method, List<KpiTargetBaseline> baselines) {
        return baseline(method, false, baselines);
    }

    static BigDecimal baseline(AggregationMethod method, boolean percent, List<KpiTargetBaseline> baselines) {
        Map<List<Object>, KpiTargetBaseline> latestPerCell = new HashMap<>();
        for (KpiTargetBaseline b : baselines) {
            if (b.getValue() == null)
                continue;
            latestPerCell.merge(cell(b), b, (x, y) -> TrendCalculator.PERIOD_ORDER.compare(x.getPeriod(),
                    y.getPeriod()) >= 0 ? x : y);
        }
        List<BigDecimal> values = latestPerCell.values().stream().map(KpiTargetBaseline::getValue).toList();
        if (values.isEmpty())
            return null;
        BigDecimal sum = values.stream().reduce(BigDecimal.ZERO, BigDecimal::add);
        return switch (method) {
            case SUM, COUNT, DISTINCT_COUNT -> sum;
            case LATEST -> percent ? sum.divide(BigDecimal.valueOf(values.size()), 4, RoundingMode.HALF_UP) : sum;
            default -> sum.divide(BigDecimal.valueOf(values.size()), 4, RoundingMode.HALF_UP);
        };
    }

    private static List<Object> cell(KpiMeasurement m) {
        AdminLevel admin = m.getAdmin() == null ? new AdminLevel() : m.getAdmin();
        return java.util.Arrays.asList(
                m.getProgram() == null ? null : m.getProgram().getId(),
                m.getProject() == null ? null : m.getProject().getId(),
                admin.getAdmin0En(), admin.getRegion(), admin.getAdmin1En(),
                m.getDisaggregate());
    }

    // ---------------------------------------------------------------- queries

    /** Value sum and count per KPI and reporting period, over the measurements matching the spec. */
    private <T extends KpiMeasurement> Map<UUID, List<PeriodSum>> periodSums(Class<T> type, Specification<T> spec) {
        CriteriaBuilder cb = entityManager.getCriteriaBuilder();
        CriteriaQuery<Tuple> query = cb.createTupleQuery();
        Root<T> root = query.from(type);
        Path<UUID> kpiId = root.get("kpi").get("id");
        Path<Integer> year = root.get("period").get("year");
        Path<Quarter> quarter = root.get("period").get("quarter");
        Path<Integer> month = root.get("period").get("month");
        Expression<BigDecimal> value = root.get("value");
        List<Selection<?>> columns = new ArrayList<>(List.of(kpiId, year, quarter, month, cb.sum(value), cb.count(value)));
        if (type == KpiOutcome.class) {
            columns.addAll(ratioColumns(cb, root));
        }
        query.select(cb.tuple(columns.toArray(new Selection<?>[0])))
                .where(spec.toPredicate(root, query, cb))
                .groupBy(kpiId, year, quarter, month);

        Map<UUID, List<PeriodSum>> result = new HashMap<>();
        for (Tuple row : entityManager.createQuery(query).getResultList()) {
            Integer y = row.get(1, Integer.class);
            if (y == null)
                continue;
            boolean ratios = type == KpiOutcome.class;
            result.computeIfAbsent(row.get(0, UUID.class), k -> new ArrayList<>()).add(new PeriodSum(y,
                    row.get(2, Quarter.class), row.get(3, Integer.class), toDecimal(row.get(4)),
                    Objects.requireNonNullElse(row.get(5, Long.class), 0L),
                    ratios ? toDecimal(row.get(6)) : null, ratios ? toDecimal(row.get(7)) : null,
                    ratios ? Objects.requireNonNullElse(row.get(8, Long.class), 0L) : 0L));
        }
        return result;
    }

    /** Value sum and count per disaggregate and reporting period, over the outcomes matching the spec. */
    @SuppressWarnings("unchecked")
    private List<DisaggregateSum> disaggregateSums(Specification<KpiOutcome> spec) {
        CriteriaBuilder cb = entityManager.getCriteriaBuilder();
        CriteriaQuery<Tuple> query = cb.createTupleQuery();
        Root<KpiOutcome> root = query.from(KpiOutcome.class);
        Path<Map<String, String>> disaggregate = root.get("disaggregate");
        Path<Integer> year = root.get("period").get("year");
        Path<Quarter> quarter = root.get("period").get("quarter");
        Path<Integer> month = root.get("period").get("month");
        Expression<BigDecimal> value = root.get("value");
        List<Selection<?>> columns = new ArrayList<>(
                List.of(disaggregate, year, quarter, month, cb.sum(value), cb.count(value)));
        columns.addAll(ratioColumns(cb, root));
        query.select(cb.tuple(columns.toArray(new Selection<?>[0])))
                .where(spec.toPredicate(root, query, cb))
                .groupBy(disaggregate, year, quarter, month);

        List<DisaggregateSum> result = new ArrayList<>();
        for (Tuple row : entityManager.createQuery(query).getResultList()) {
            Integer y = row.get(1, Integer.class);
            if (y == null)
                continue;
            result.add(new DisaggregateSum((Map<String, String>) row.get(0), new PeriodSum(y,
                    row.get(2, Quarter.class), row.get(3, Integer.class), toDecimal(row.get(4)),
                    Objects.requireNonNullElse(row.get(5, Long.class), 0L), toDecimal(row.get(6)),
                    toDecimal(row.get(7)), Objects.requireNonNullElse(row.get(8, Long.class), 0L))));
        }
        return result;
    }

    /** The sums of the numerators and denominators, and how many rows have a denominator. */
    private static List<Selection<?>> ratioColumns(CriteriaBuilder cb, Root<?> root) {
        Expression<BigDecimal> numerator = root.get("numerator");
        Expression<BigDecimal> denominator = root.get("denominator");
        return List.of(cb.sum(numerator), cb.sum(denominator), cb.count(denominator));
    }

    private static BigDecimal toDecimal(Object sum) {
        if (sum == null)
            return null;
        return sum instanceof BigDecimal d ? d : new BigDecimal(sum.toString());
    }

    private static <T extends KpiMeasurement> Specification<T> kpiIn(Set<UUID> kpiIds) {
        return (root, query, cb) -> root.get("kpi").get("id").in(kpiIds);
    }

    private static Specification<KpiTargetBaseline> typeIs(TargetBaselineType type) {
        return (root, query, cb) -> cb.equal(root.get("type"), type);
    }
}
