package com.foxcraft.meapi.corev2.seed;

import com.foxcraft.meapi.corev2.model.Activity;
import com.foxcraft.meapi.corev2.model.ActivityStatus;
import com.foxcraft.meapi.corev2.model.AdminAreas;
import com.foxcraft.meapi.corev2.model.AggregationMethod;
import com.foxcraft.meapi.corev2.model.DisaggregatorConfig;
import com.foxcraft.meapi.corev2.model.Kpi;
import com.foxcraft.meapi.corev2.model.Program;
import com.foxcraft.meapi.corev2.model.ProgramKpi;
import com.foxcraft.meapi.corev2.model.Project;
import com.foxcraft.meapi.corev2.model.ProjectKpi;
import com.foxcraft.meapi.corev2.model.ProjectStatus;
import com.foxcraft.meapi.corev2.repository.ActivityRepository;
import com.foxcraft.meapi.corev2.repository.KpiRepository;
import com.foxcraft.meapi.corev2.repository.ProgramKpiRepository;
import com.foxcraft.meapi.corev2.repository.ProgramRepository;
import com.foxcraft.meapi.corev2.repository.ProjectKpiRepository;
import com.foxcraft.meapi.corev2.repository.ProjectRepository;
import com.foxcraft.meapi.auth.seed.SeedMarkers;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.CommandLineRunner;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionTemplate;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Seeds the KPI framework from resources/seed/corev2 (written by backend/scripts/build_corev2_seed.py):
 * KPIs, programs and their KPIs, projects (with budget, status and the areas they work in), each project's
 * KPIs with the Kobo asset, block and questions they are read from, and the projects' activities. Everything
 * is linked by code. It runs once per database, and only with app.seed.corev2=true (APP_SEED_COREV2):
 * the COREV2_FRAMEWORK marker is written with the seed (or when KPIs already exist, which are left untouched),
 * so deleting the seeded data later doesn't bring it back.
 * <p>
 * It seeds no performance data (targets, baselines, outcomes: the Kobo pipeline writes those, see
 * `python -m kobo_pipeline demo`), and no tenants or users: the root tenant, the built-in roles and the super
 * admin come from DataInitializer, and service units, partners, donors and users are added from the platform.
 */
@Component
@ConditionalOnProperty(prefix = "app.seed", name = "corev2", havingValue = "true")
@RequiredArgsConstructor
@Slf4j
public class CoreV2Seeder implements CommandLineRunner {

    private static final String DIR = "seed/corev2/";

    private final KpiRepository kpiRepository;
    private final ProgramRepository programRepository;
    private final ProjectRepository projectRepository;
    private final ProgramKpiRepository programKpiRepository;
    private final ProjectKpiRepository projectKpiRepository;
    private final ActivityRepository activityRepository;
    private final TransactionTemplate transactionTemplate;
    private final SeedMarkers markers;

    @Override
    public void run(String... args) {
        if (markers.isDone(SeedMarkers.COREV2_FRAMEWORK)) {
            return;
        }
        transactionTemplate.executeWithoutResult(status -> {
            if (kpiRepository.count() == 0) {
                seedFramework();
            }
            markers.markDone(SeedMarkers.COREV2_FRAMEWORK);
        });
    }

    private void seedFramework() {
        Map<String, String> regionOfCountry = new LinkedHashMap<>();
        for (Map<String, String> r : SeedCsv.read(DIR + "countries.csv")) {
            regionOfCountry.put(r.get("name"), r.get("region"));
        }

        Map<String, Kpi> kpis = new LinkedHashMap<>();
        for (Map<String, String> r : SeedCsv.read(DIR + "kpis.csv")) {
            Kpi kpi = new Kpi();
            kpi.setCode(r.get("code"));
            kpi.setName(r.get("name"));
            kpi.setCategory(r.get("category"));
            kpi.setUnit(r.get("unit"));
            kpi.setAggregationMethod(AggregationMethod.valueOf(r.get("aggregation_method")));
            kpi.setDetails(r.get("details"));
            kpi.setDonorRelevant(Boolean.parseBoolean(r.get("donor_relevant")));
            kpi.setSensitive(Boolean.parseBoolean(r.get("sensitive")));
            kpis.put(kpi.getCode(), kpiRepository.save(kpi));
        }

        Map<String, Program> programs = new LinkedHashMap<>();
        for (Map<String, String> r : SeedCsv.read(DIR + "programs.csv")) {
            Program program = new Program();
            program.setCode(r.get("code"));
            program.setName(r.get("name"));
            program.setSummary(blankToNull(r.get("summary")));
            program.setCurrency(blankToNull(r.get("currency")));
            program.setStartYear(year(r.get("start_year")));
            program.setEndYear(year(r.get("end_year")));
            program.setStatus(ProjectStatus.valueOf(r.get("status")));
            programs.put(program.getCode(), programRepository.save(program));
        }

        List<ProgramKpi> programKpis = new ArrayList<>();
        for (Map<String, String> r : SeedCsv.read(DIR + "program_kpis.csv")) {
            ProgramKpi link = new ProgramKpi();
            link.setProgram(require(programs, r.get("program"), "program"));
            link.setKpi(require(kpis, r.get("kpi"), "KPI"));
            programKpis.add(link);
        }
        programKpiRepository.saveAll(programKpis);

        Map<String, Project> projects = new LinkedHashMap<>();
        for (Map<String, String> r : SeedCsv.read(DIR + "projects.csv")) {
            Project project = new Project();
            project.setCode(r.get("code"));
            project.setName(r.get("name"));
            project.setSummary(blankToNull(r.get("summary")));
            project.setCurrency(blankToNull(r.get("currency")));
            project.setStartYear(year(r.get("start_year")));
            project.setEndYear(year(r.get("end_year")));
            project.setBudget(new BigDecimal(r.get("budget")));
            project.setStatus(ProjectStatus.valueOf(r.get("status")));
            List<String> countries = split(r.get("countries"));
            countries.forEach(c -> require(regionOfCountry, c, "country"));
            project.setAreas(new AdminAreas(split(r.get("regions")), countries, List.of(), List.of()));
            projects.put(project.getCode(), projectRepository.save(project));
        }

        List<ProjectKpi> projectKpis = new ArrayList<>();
        for (Map<String, String> r : SeedCsv.read(DIR + "project_kpis.csv")) {
            Program program = require(programs, r.get("program"), "program");
            Kpi kpi = require(kpis, r.get("kpi"), "KPI");
            // a project reports a KPI under a program that has it
            if (programKpis.stream().noneMatch(l -> l.getProgram() == program && l.getKpi() == kpi)) {
                throw new IllegalStateException("Seed: " + program.getCode() + " does not list " + kpi.getCode());
            }
            projectKpis.add(projectKpi(require(projects, r.get("project"), "project"), program, kpi, r));
        }
        projectKpiRepository.saveAll(projectKpis);

        List<Activity> activities = new ArrayList<>();
        for (Map<String, String> r : SeedCsv.read(DIR + "activities.csv")) {
            Activity activity = new Activity();
            activity.setProject(require(projects, r.get("project"), "project"));
            activity.setCode(r.get("code"));
            activity.setName(r.get("name"));
            activity.setDescription(blankToNull(r.get("description")));
            activity.setLead(blankToNull(r.get("lead")));
            activity.setStartDate(LocalDate.parse(r.get("start_date")));
            activity.setEndDate(LocalDate.parse(r.get("end_date")));
            activity.setBudget(new BigDecimal(r.get("budget")));
            activity.setSpent(new BigDecimal(r.get("spent")));
            activity.setProgress(new BigDecimal(r.get("progress")));
            activity.setStatus(ActivityStatus.valueOf(r.get("status")));
            activities.add(activity);
        }
        activityRepository.saveAll(activities);

        log.info("corev2 seed: {} KPIs, {} programs ({} program KPIs), {} projects ({} project KPIs), {} activities",
                kpis.size(), programs.size(), programKpis.size(), projects.size(), projectKpis.size(),
                activities.size());
    }

    /**
     * One block of the project's survey. The survey also asks which KPI a submission reports on, as the
     * question "kpi" answered with the KPI code, which is how the pipeline links a submission to its KPI. The
     * data source is marked "synthetic" until a real Kobo asset replaces it: the pipeline's dump skips those.
     */
    private static ProjectKpi projectKpi(Project project, Program program, Kpi kpi, Map<String, String> r) {
        ProjectKpi pk = new ProjectKpi();
        pk.setProject(project);
        pk.setProgram(program);
        pk.setKpi(kpi);
        pk.setLocalIndicators(List.of(r.get("local_indicator")));
        pk.setLocalOutcomes(List.of());
        pk.setDataSourceConfig(Map.of("type", "synthetic", "kpiQuestion", "kpi", "periodLevel", "quarter"));
        pk.setAssetUid(r.get("asset_uid"));
        pk.setBlockKey(r.get("block_key"));
        pk.setValueQuestion(blankToNull(r.get("value_question")));
        Map<String, String> disaggregators = new LinkedHashMap<>();
        for (String pair : split(r.get("disaggregators"))) {
            String[] kv = pair.split("=", 2);
            disaggregators.put(kv[0], kv[1]);
        }
        pk.setDisaggregatorConfig(new DisaggregatorConfig(
                disaggregators,
                null,
                Map.of("admin0_en", "adm0", "region", "adm_region", "admin1_en", "adm1"),
                Map.of("consent", "yes")));
        return pk;
    }

    private static <T> T require(Map<String, T> byCode, String code, String what) {
        T found = byCode.get(code);
        if (found == null) {
            throw new IllegalStateException("Seed: unknown " + what + " '" + code + "'");
        }
        return found;
    }

    private static List<String> split(String s) {
        return s == null || s.isBlank() ? List.of()
                : Arrays.stream(s.split(";")).map(String::trim).filter(x -> !x.isEmpty()).toList();
    }

    private static Integer year(String text) {
        return text != null && text.matches("\\d{4}") ? Integer.valueOf(text) : null;
    }

    private static String blankToNull(String s) {
        return s == null || s.isBlank() ? null : s;
    }
}
