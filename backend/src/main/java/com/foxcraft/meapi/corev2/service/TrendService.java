package com.foxcraft.meapi.corev2.service;

import com.foxcraft.meapi.auth.access.AccessScope;
import com.foxcraft.meapi.auth.access.AccessService;
import com.foxcraft.meapi.corev2.dto.request.OutcomeFilter;
import com.foxcraft.meapi.corev2.dto.request.TrendGranularity;
import com.foxcraft.meapi.corev2.dto.request.TrendRequest;
import com.foxcraft.meapi.corev2.dto.response.KpiTrendResponse;
import com.foxcraft.meapi.corev2.dto.response.ProgramSummaryResponse;
import com.foxcraft.meapi.corev2.dto.response.ProjectSummaryResponse;
import com.foxcraft.meapi.corev2.dto.response.TrendPointResponse;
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
import lombok.RequiredArgsConstructor;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Comparator;
import java.util.HashMap;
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
 * - LATEST: the mean of the latest reporting period inside the year/quarter (a snapshot, not a sum);
 * - the averaging methods: the mean over the outcomes.
 * Progress and variance are then computed from those aggregates (TrendCalculator's formulas), so a
 * small project doesn't weigh as much as a large one.
 */
@Service("v2TrendService")
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class TrendService {
    private static final OutcomeFilter NO_FILTER = new OutcomeFilter(null, null, null, null, null, null, null, null,
            null, null, null, null, null, null);

    private final EntityManager entityManager;
    private final KpiRepository kpiRepository;
    private final KpiTargetBaselineRepository targetBaselineRepository;
    private final ProgramRepository programRepository;
    private final ProgramKpiRepository programKpiRepository;
    private final ProjectKpiRepository projectKpiRepository;
    private final ProjectRepository projectRepository;
    private final AccessService access;

    public List<KpiTrendResponse> trends(TrendRequest request) {
        TrendGranularity granularity = request.granularity() == null ? TrendGranularity.YEARS : request.granularity();
        OutcomeFilter filter = request.filter() == null ? NO_FILTER : request.filter();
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
            BigDecimal baseline = baseline(method, baselineRows.getOrDefault(kpi.getId(), List.of()));
            result.add(new KpiTrendResponse(kpi.getId(), kpi.getCode(), kpi.getName(), kpi.getUnit(), method,
                    granularity, baseline,
                    points(method, granularity, baseline, actualRows.getOrDefault(kpi.getId(), List.of()),
                            targetRows.getOrDefault(kpi.getId(), List.of()))));
        }
        return result;
    }

    /**
     * The institutional dashboard's program cards: per visible program, its projects and KPIs, the
     * years with data, and how many of its KPIs are on track, at risk or off track in `year` (each
     * KPI's latest year with data when null), from the program's own outcomes and targets.
     */
    public List<ProgramSummaryResponse> programSummaries(Integer year) {
        AccessScope scope = access.scope();
        List<Program> programs = programRepository.findAll(CoreV2Specifications.idIn(scope.programIds())).stream()
                .sorted(Comparator.comparing(Program::getCode, CoreV2Codes.NATURAL_ORDER))
                .toList();
        if (programs.isEmpty()) {
            return List.of();
        }
        List<UUID> programIds = programs.stream().map(Program::getId).toList();
        Map<UUID, Set<UUID>> kpisByProgram = pairs(programKpiRepository.findKpiIdsByPrograms(programIds));
        Map<UUID, Set<UUID>> projectsByProgram = pairs(projectKpiRepository.findProjectIdsByPrograms(programIds));

        List<ProgramSummaryResponse> result = new ArrayList<>();
        for (Program program : programs) {
            Set<UUID> kpiIds = kpisByProgram.getOrDefault(program.getId(), Set.of());
            List<UUID> projectIds = projectsByProgram.getOrDefault(program.getId(), Set.of()).stream()
                    .filter(scope::canSeeProject).sorted().toList();
            List<KpiTrendResponse> trends = kpiIds.isEmpty() ? List.of()
                    : trends(new TrendRequest(kpiIds, filter(program.getId(), null), TrendGranularity.YEARS));

            Tally tally = tally(trends, year);
            result.add(new ProgramSummaryResponse(program.getId(), program.getCode(), program.getName(),
                    program.getSummary(), projectIds.size(), projectIds, trends.size(), tally.firstYear(), tally.lastYear(),
                    tally.count(KpiStatus.ON_TRACK), tally.count(KpiStatus.AT_RISK), tally.count(KpiStatus.OFF_TRACK),
                    tally.count(KpiStatus.NO_TARGET), tally.outcomes()));
        }
        return result;
    }

    /**
     * Project cards and headers: per project the caller can see (reporting under `programId`, or
     * just `projectId`, when given), its KPIs, years with data and KPI status counts for `year`
     * (each KPI's latest year when null), from the project's own outcomes. `status` sums the
     * project up: its worst KPI status among those with a target.
     */
    public List<ProjectSummaryResponse> projectSummaries(UUID programId, UUID projectId, Integer year) {
        return projectSummaries(programId, projectId, null, year);
    }

    /** As above, optionally limited to `projectIds` (e.g. one page of a projects list). */
    public List<ProjectSummaryResponse> projectSummaries(UUID programId, UUID projectId, Collection<UUID> projectIds,
            Integer year) {
        AccessScope scope = access.scope();
        if (programId != null)
            access.requireProgram(programId);
        if (projectId != null)
            access.requireProject(projectId);
        List<Object[]> links = projectKpiRepository.findKpiLinks(programId, projectId);
        Map<UUID, Set<UUID>> kpisByProject = pairs(links);
        Map<UUID, Set<UUID>> programsByProject = pairs(links.stream().map(r -> new Object[] { r[0], r[2] }).toList());
        List<Project> projects = projectRepository.findAllById(kpisByProject.keySet()).stream()
                .filter(p -> scope.canSeeProject(p.getId()))
                .filter(p -> projectIds == null || projectIds.contains(p.getId()))
                .sorted(Comparator.comparing(Project::getCode, CoreV2Codes.NATURAL_ORDER))
                .toList();

        List<ProjectSummaryResponse> result = new ArrayList<>();
        for (Project project : projects) {
            Set<UUID> kpiIds = kpisByProject.get(project.getId());
            List<KpiTrendResponse> trends = trends(new TrendRequest(kpiIds,
                    filter(programId, project.getId()), TrendGranularity.YEARS));
            Tally tally = tally(trends, year);
            result.add(new ProjectSummaryResponse(project.getId(), project.getCode(), project.getName(),
                    project.getSummary(), project.getCurrency(), programId,
                    programsByProject.getOrDefault(project.getId(), Set.of()).stream()
                            .filter(scope::canSeeProgram).sorted().toList(),
                    trends.stream().map(KpiTrendResponse::kpiId).toList(), tally.firstYear(), tally.lastYear(),
                    tally.count(KpiStatus.ON_TRACK), tally.count(KpiStatus.AT_RISK), tally.count(KpiStatus.OFF_TRACK),
                    tally.count(KpiStatus.NO_TARGET), tally.outcomes(), tally.worst()));
        }
        return result;
    }

    /** KPI statuses of a set of trends for `year` (each KPI's latest year with data when null). */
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

    static Tally tally(List<KpiTrendResponse> trends, Integer year) {
        Map<KpiStatus, Long> statuses = new java.util.EnumMap<>(KpiStatus.class);
        long outcomes = 0;
        Integer firstYear = null;
        Integer lastYear = null;
        for (KpiTrendResponse trend : trends) {
            List<TrendPointResponse> withData = trend.points().stream().filter(p -> p.outcomeCount() > 0).toList();
            TrendPointResponse point = year == null
                    ? (withData.isEmpty() ? null : withData.get(withData.size() - 1))
                    : trend.points().stream().filter(p -> p.year() == year).findFirst().orElse(null);
            statuses.merge(point == null ? KpiStatus.NO_TARGET : point.status(), 1L, Long::sum);
            for (TrendPointResponse p : withData) {
                outcomes += p.outcomeCount();
                firstYear = firstYear == null ? p.year() : Math.min(firstYear, p.year());
                lastYear = lastYear == null ? p.year() : Math.max(lastYear, p.year());
            }
        }
        return new Tally(statuses, outcomes, firstYear, lastYear);
    }

    /** All of a program's (and optionally one project's) outcomes: the year is picked per KPI from its points. */
    private static OutcomeFilter filter(UUID programId, UUID projectId) {
        return new OutcomeFilter(null, null, programId, projectId, null, null, null, null, null, null, null, null,
                null, null);
    }

    private static Map<UUID, Set<UUID>> pairs(List<Object[]> rows) {
        Map<UUID, Set<UUID>> result = new HashMap<>();
        for (Object[] row : rows) {
            result.computeIfAbsent((UUID) row[0], k -> new java.util.HashSet<>()).add((UUID) row[1]);
        }
        return result;
    }

    // ---------------------------------------------------------------- roll-up (pure, unit tested)

    /** Sum and count of the values of one KPI in one reporting period (as stored: year, quarter?, month?). */
    record PeriodSum(int year, Quarter quarter, Integer month, BigDecimal sum, long count) {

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
        Map<Bucket, List<PeriodSum>> actualByBucket = bucket(actual, granularity);
        Map<Bucket, List<PeriodSum>> targetByBucket = bucket(targets, granularity);
        TreeMap<Bucket, Boolean> buckets = new TreeMap<>();
        actualByBucket.keySet().forEach(b -> buckets.put(b, true));
        targetByBucket.keySet().forEach(b -> buckets.put(b, true));

        List<TrendPointResponse> points = new ArrayList<>();
        for (Bucket b : buckets.keySet()) {
            List<PeriodSum> rows = actualByBucket.getOrDefault(b, List.of());
            BigDecimal value = aggregate(method, rows);
            BigDecimal target = aggregate(method, targetByBucket.getOrDefault(b, List.of()));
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

    /** Combines the reporting periods of one trend point with the KPI's method; null without values. */
    static BigDecimal aggregate(AggregationMethod method, List<PeriodSum> rows) {
        List<PeriodSum> withValues = rows.stream().filter(r -> r.count() > 0 && r.sum() != null).toList();
        if (withValues.isEmpty())
            return null;
        return switch (method) {
            case SUM, COUNT, DISTINCT_COUNT -> withValues.stream().map(PeriodSum::sum)
                    .reduce(BigDecimal.ZERO, BigDecimal::add);
            case LATEST -> {
                int latest = withValues.stream().mapToInt(PeriodSum::positionInYear).max().orElseThrow();
                yield mean(withValues.stream().filter(r -> r.positionInYear() == latest).toList());
            }
            default -> mean(withValues);
        };
    }

    private static BigDecimal mean(List<PeriodSum> rows) {
        BigDecimal sum = rows.stream().map(PeriodSum::sum).reduce(BigDecimal.ZERO, BigDecimal::add);
        long count = rows.stream().mapToLong(PeriodSum::count).sum();
        return sum.divide(BigDecimal.valueOf(count), 4, RoundingMode.HALF_UP);
    }

    /**
     * The starting point progress is measured from: the latest baseline of every cell (program,
     * project, admin area, disaggregate), combined with the KPI's method (summed for count/sum
     * KPIs, averaged otherwise).
     */
    static BigDecimal baseline(AggregationMethod method, List<KpiTargetBaseline> baselines) {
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
        query.select(cb.tuple(kpiId, year, quarter, month, cb.sum(value), cb.count(value)))
                .where(spec.toPredicate(root, query, cb))
                .groupBy(kpiId, year, quarter, month);

        Map<UUID, List<PeriodSum>> result = new HashMap<>();
        for (Tuple row : entityManager.createQuery(query).getResultList()) {
            Integer y = row.get(1, Integer.class);
            if (y == null)
                continue;
            result.computeIfAbsent(row.get(0, UUID.class), k -> new ArrayList<>()).add(new PeriodSum(y,
                    row.get(2, Quarter.class), row.get(3, Integer.class), toDecimal(row.get(4)),
                    Objects.requireNonNullElse(row.get(5, Long.class), 0L)));
        }
        return result;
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
