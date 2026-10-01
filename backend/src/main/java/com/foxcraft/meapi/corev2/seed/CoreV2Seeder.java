package com.foxcraft.meapi.corev2.seed;

import com.foxcraft.meapi.corev2.model.AdminLevel;
import com.foxcraft.meapi.corev2.model.AggregationMethod;
import com.foxcraft.meapi.corev2.model.DisaggregatorConfig;
import com.foxcraft.meapi.corev2.model.Kpi;
import com.foxcraft.meapi.corev2.model.KpiMeasurement;
import com.foxcraft.meapi.corev2.model.KpiOutcome;
import com.foxcraft.meapi.corev2.model.KpiTargetBaseline;
import com.foxcraft.meapi.corev2.model.OutcomeStatus;
import com.foxcraft.meapi.corev2.model.Period;
import com.foxcraft.meapi.corev2.model.Program;
import com.foxcraft.meapi.corev2.model.ProgramKpi;
import com.foxcraft.meapi.corev2.model.Project;
import com.foxcraft.meapi.corev2.model.ProjectKpi;
import com.foxcraft.meapi.corev2.model.ProjectStatus;
import com.foxcraft.meapi.corev2.model.TargetBaselineType;
import com.foxcraft.meapi.corev2.repository.KpiOutcomeRepository;
import com.foxcraft.meapi.corev2.repository.KpiRepository;
import com.foxcraft.meapi.corev2.repository.KpiTargetBaselineRepository;
import com.foxcraft.meapi.corev2.repository.ProgramKpiRepository;
import com.foxcraft.meapi.corev2.repository.ProgramRepository;
import com.foxcraft.meapi.corev2.repository.ProjectKpiRepository;
import com.foxcraft.meapi.corev2.repository.ProjectRepository;
import com.foxcraft.meapi.corev2.service.TrendCalculator;
import com.foxcraft.meapi.lib.Quarter;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.CommandLineRunner;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionTemplate;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.regex.Pattern;

/**
 * Seeds the v2 framework from the IITA reference data in resources/seed/corev2
 * (KPIs, programs, projects, countries), then sample ProgramKpi/ProjectKpi links
 * and synthetic targets, baselines and outcomes for 2023-2025. Each part runs
 * only when its tables are empty; disable with app.seed.corev2=false.
 * Output is deterministic (fixed random seed).
 */
@Component
@ConditionalOnProperty(prefix = "app.seed", name = "corev2", havingValue = "true")
@RequiredArgsConstructor
@Slf4j
public class CoreV2Seeder implements CommandLineRunner {

    private static final String DIR = "seed/corev2/";
    private static final int KPIS_PER_PROGRAM = 8;
    private static final int KPIS_PER_PROJECT = 3;
    private static final int COUNTRIES_PER_PROJECT = 2;
    private static final int BASELINE_YEAR = 2022;
    private static final List<Integer> YEARS = List.of(2023, 2024, 2025);
    private static final int FIRST_UNVERIFIED_YEAR = 2025;
    /** KPIs 4-7 are fed by individually identifiable beneficiary records. */
    private static final Pattern BENEFICIARY_KPI = Pattern.compile("(?i)KPI\\s*[4-7](\\D.*)?");

    private final KpiRepository kpiRepository;
    private final ProgramRepository programRepository;
    private final ProjectRepository projectRepository;
    private final ProgramKpiRepository programKpiRepository;
    private final ProjectKpiRepository projectKpiRepository;
    private final KpiTargetBaselineRepository targetBaselineRepository;
    private final KpiOutcomeRepository outcomeRepository;
    private final TransactionTemplate transactionTemplate;

    @Override
    public void run(String... args) {
        transactionTemplate.executeWithoutResult(status -> {
            if (kpiRepository.count() == 0) {
                seedFramework();
            }
            if (outcomeRepository.count() == 0 && targetBaselineRepository.count() == 0) {
                seedMeasurements();
            }
        });
    }

    // ---------------------------------------------------------------- framework

    private void seedFramework() {
        Random random = new Random(42);

        List<Kpi> kpis = SeedCsv.read(DIR + "kpis.csv").stream().map(r -> {
            Kpi kpi = new Kpi();
            kpi.setCode(r.get("code"));
            kpi.setName(r.get("name"));
            kpi.setCategory(r.get("category"));
            kpi.setUnit(r.get("unit"));
            kpi.setAggregationMethod(AggregationMethod.valueOf(r.get("aggregation_method")));
            kpi.setDetails(r.get("details"));
            kpi.setSensitive(BENEFICIARY_KPI.matcher(kpi.getCode()).matches());
            return kpi;
        }).toList();
        kpiRepository.saveAll(kpis);

        Map<String, Program> programs = new LinkedHashMap<>();
        for (Map<String, String> r : SeedCsv.read(DIR + "programs.csv")) {
            Program program = new Program();
            program.setCode(r.get("program_id"));
            program.setName(r.get("name"));
            program.setSummary(blankToNull(r.get("theme")));
            programs.put(program.getCode(), programRepository.save(program));
        }

        Map<String, List<Kpi>> kpisByProgram = new HashMap<>();
        List<ProgramKpi> programKpis = new ArrayList<>();
        for (Program program : programs.values()) {
            List<Kpi> picked = pick(kpis, KPIS_PER_PROGRAM, random);
            kpisByProgram.put(program.getCode(), picked);
            for (Kpi kpi : picked) {
                ProgramKpi link = new ProgramKpi();
                link.setProgram(program);
                link.setKpi(kpi);
                programKpis.add(link);
            }
        }
        programKpiRepository.saveAll(programKpis);

        List<ProjectKpi> projectKpis = new ArrayList<>();
        for (Map<String, String> r : SeedCsv.read(DIR + "projects.csv")) {
            Project project = new Project();
            project.setCode(r.get("project_id"));
            project.setName(r.get("name"));
            project.setSummary(String.format("%s (%s–%s, %s)", r.get("acronym"), r.get("start_year"),
                    r.get("end_year"), r.get("status")));
            project.setStartYear(year(r.get("start_year")));
            project.setEndYear(year(r.get("end_year")));
            project.setStatus("closed".equalsIgnoreCase(r.get("status")) ? ProjectStatus.COMPLETED
                    : ProjectStatus.ACTIVE);
            projectRepository.save(project);

            Program program = programs.get(r.get("program_id"));
            String assetUid = koboUid(random);
            for (Kpi kpi : pick(kpisByProgram.get(program.getCode()), KPIS_PER_PROJECT, random)) {
                projectKpis.add(projectKpi(project, program, kpi, assetUid));
            }
        }
        projectKpiRepository.saveAll(projectKpis);

        log.info("corev2 seed: {} KPIs, {} programs, {} program KPIs, {} project KPIs", kpis.size(),
                programs.size(), programKpis.size(), projectKpis.size());
    }

    private static Integer year(String text) {
        return text != null && text.matches("\\d{4}") ? Integer.valueOf(text) : null;
    }

    private static ProjectKpi projectKpi(Project project, Program program, Kpi kpi, String assetUid) {
        String blockKey = kpi.getCode().toLowerCase().replace(' ', '_'); // "KPI 4a" -> "kpi_4a"
        AggregationMethod method = kpi.getAggregationMethod();

        ProjectKpi pk = new ProjectKpi();
        pk.setProject(project);
        pk.setProgram(program);
        pk.setKpi(kpi);
        pk.setLocalIndicators(List.of(kpi.getName() + " (" + project.getCode() + ")"));
        pk.setLocalOutcomes(List.of());
        pk.setDataSourceConfig(Map.of("type", "kobo", "server", "https://kf.kobotoolbox.org"));
        pk.setAssetUid(assetUid);
        pk.setBlockKey(blockKey);
        pk.setValueQuestion(method.isCountBased() ? null : blockKey + "_value");
        pk.setDisaggregatorConfig(new DisaggregatorConfig(
                hasSexBreakdown(method) ? Map.of("sex", "rsp_sex") : Map.of(),
                null,
                Map.of("admin0_en", "adm0", "region", "adm_region", "admin1_en", "adm1"),
                Map.of("consent", "yes")));
        return pk;
    }

    // ------------------------------------------------------------- measurements

    private void seedMeasurements() {
        Random random = new Random(7);
        Map<String, AdminLevel> countries = new HashMap<>();
        for (Map<String, String> r : SeedCsv.read(DIR + "countries.csv")) {
            countries.put(r.get("country_code"), new AdminLevel(r.get("name"), r.get("region"), null));
        }
        Map<String, List<AdminLevel>> countriesByProject = new HashMap<>();
        for (Map<String, String> r : SeedCsv.read(DIR + "project_countries.csv")) {
            List<AdminLevel> list = countriesByProject.computeIfAbsent(r.get("project_id"), k -> new ArrayList<>());
            if (list.size() < COUNTRIES_PER_PROJECT) {
                list.add(countries.get(r.get("country_code")));
            }
        }

        List<KpiTargetBaseline> targetBaselines = new ArrayList<>();
        List<KpiOutcome> outcomes = new ArrayList<>();
        LocalDateTime verifiedDate = LocalDateTime.of(FIRST_UNVERIFIED_YEAR, 1, 31, 12, 0);

        for (ProjectKpi pk : projectKpiRepository.findAll()) {
            AggregationMethod method = pk.getKpi().getAggregationMethod();
            for (AdminLevel admin : countriesByProject.getOrDefault(pk.getProject().getCode(), List.of())) {
                double base = baseValue(method, random);
                KpiTargetBaseline baseline = measurement(new KpiTargetBaseline(), pk, admin,
                        new Period(BASELINE_YEAR, null, null), value(method, base * 0.8));
                baseline.setType(TargetBaselineType.BASELINE);
                targetBaselines.add(baseline);

                int step = 0;
                for (int year : YEARS) {
                    for (Quarter quarter : Quarter.values()) {
                        double growth = 1 + 0.04 * ++step;
                        Period period = new Period(year, quarter, null);

                        KpiTargetBaseline target = measurement(new KpiTargetBaseline(), pk, admin, period,
                                value(method, base * growth * 1.05));
                        target.setType(TargetBaselineType.TARGET);
                        targetBaselines.add(target);

                        BigDecimal actual = value(method, base * growth * (0.85 + random.nextDouble() * 0.3));
                        KpiOutcome total = outcome(pk, admin, period, actual, year, verifiedDate);
                        TrendCalculator.apply(total, target, baseline);
                        outcomes.add(total);

                        if (hasSexBreakdown(method)) {
                            BigDecimal female = actual.multiply(BigDecimal.valueOf(0.3 + random.nextDouble() * 0.3))
                                    .setScale(0, RoundingMode.HALF_UP);
                            outcomes.add(withSex(outcome(pk, admin, period, female, year, verifiedDate), "female"));
                            outcomes.add(withSex(outcome(pk, admin, period, actual.subtract(female), year,
                                    verifiedDate), "male"));
                        }
                    }
                }
            }
        }
        targetBaselineRepository.saveAll(targetBaselines);
        outcomeRepository.saveAll(outcomes);
        log.info("corev2 seed: {} targets/baselines, {} outcomes", targetBaselines.size(), outcomes.size());
    }

    private static KpiOutcome outcome(ProjectKpi pk, AdminLevel admin, Period period, BigDecimal value, int year,
            LocalDateTime verifiedDate) {
        KpiOutcome outcome = measurement(new KpiOutcome(), pk, admin, period, value);
        if (year < FIRST_UNVERIFIED_YEAR) {
            outcome.setStatus(OutcomeStatus.VERIFIED);
            outcome.setVerifiedBy("seed");
            outcome.setVerifiedDate(verifiedDate);
        }
        return outcome;
    }

    private static <T extends KpiMeasurement> T measurement(T m, ProjectKpi pk,
            AdminLevel admin, Period period, BigDecimal value) {
        m.setKpi(pk.getKpi());
        m.setProgram(pk.getProgram());
        m.setProject(pk.getProject());
        m.setAdmin(new AdminLevel(admin.getAdmin0En(), admin.getRegion(), admin.getAdmin1En()));
        m.setPeriod(new Period(period.getYear(), period.getQuarter(), period.getMonth()));
        m.setValue(value);
        return m;
    }

    private static KpiOutcome withSex(KpiOutcome outcome, String sex) {
        outcome.setDisaggregate(new HashMap<>(Map.of("sex", sex)));
        return outcome;
    }

    /** Per-quarter starting level, in the KPI's unit. */
    private static double baseValue(AggregationMethod method, Random random) {
        return switch (method) {
            case SUM, COUNT, DISTINCT_COUNT -> 20 + random.nextInt(180);
            case PERCENTAGE, LATEST -> 30 + random.nextInt(40);
            case RATIO, WEIGHTED_AVERAGE, AVERAGE -> 0.5 + random.nextDouble() * 2;
        };
    }

    private static BigDecimal value(AggregationMethod method, double raw) {
        return switch (method) {
            case SUM, COUNT, DISTINCT_COUNT -> BigDecimal.valueOf(Math.round(raw));
            case PERCENTAGE, LATEST -> BigDecimal.valueOf(Math.min(raw, 100)).setScale(2, RoundingMode.HALF_UP);
            default -> BigDecimal.valueOf(raw).setScale(4, RoundingMode.HALF_UP);
        };
    }

    private static boolean hasSexBreakdown(AggregationMethod method) {
        return method == AggregationMethod.SUM || method.isCountBased();
    }

    private static <T> List<T> pick(List<T> items, int n, Random random) {
        List<T> copy = new ArrayList<>(items);
        Collections.shuffle(copy, random);
        return copy.subList(0, Math.min(n, copy.size()));
    }

    /** Kobo asset uids look like "aBcD3fGh1jKlMn0pQrStUv": 22 alphanumerics starting with 'a'. */
    private static String koboUid(Random random) {
        String alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789";
        StringBuilder uid = new StringBuilder("a");
        while (uid.length() < 22) {
            uid.append(alphabet.charAt(random.nextInt(alphabet.length())));
        }
        return uid.toString();
    }

    private static String blankToNull(String s) {
        return s == null || s.isBlank() ? null : s;
    }
}
