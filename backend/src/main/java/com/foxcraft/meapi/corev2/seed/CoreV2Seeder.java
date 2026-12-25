package com.foxcraft.meapi.corev2.seed;

import com.foxcraft.meapi.auth.domain.AppEntity;
import com.foxcraft.meapi.auth.domain.AppEntityType;
import com.foxcraft.meapi.auth.domain.Status;
import com.foxcraft.meapi.auth.repository.AppEntityRepository;
import com.foxcraft.meapi.auth.seed.SeedMarkers;
import com.foxcraft.meapi.config.AppConfig;
import com.foxcraft.meapi.corev2.model.AggregationMethod;
import com.foxcraft.meapi.corev2.model.Kpi;
import com.foxcraft.meapi.corev2.model.KpiTargetBaseline;
import com.foxcraft.meapi.corev2.model.Period;
import com.foxcraft.meapi.corev2.model.Program;
import com.foxcraft.meapi.corev2.model.ProjectStatus;
import com.foxcraft.meapi.corev2.model.TargetBaselineType;
import com.foxcraft.meapi.corev2.repository.KpiRepository;
import com.foxcraft.meapi.corev2.repository.KpiTargetBaselineRepository;
import com.foxcraft.meapi.corev2.repository.ProgramRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.CommandLineRunner;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionTemplate;

import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Seeds the organisation's production M&E framework from resources/seed/corev2, linked by code or name:
 * <ul>
 *   <li>units.csv: the Amilen units that supply the KPIs' data, as SERVICE_UNIT sub entities of the root
 *       tenant (an existing unit of the same name is reused);</li>
 *   <li>kpis.csv: the institutional KPIs, each with its source unit;</li>
 *   <li>kpi_targets.csv: their institution-level annual targets (no program or project), one per year of
 *       the range;</li>
 *   <li>programs.csv: the programs, with their science area as the summary.</li>
 * </ul>
 * It runs once per database, and only with app.seed.corev2=true (APP_SEED_COREV2): the COREV2_FRAMEWORK marker
 * is written with the seed (or when KPIs already exist, which are left untouched), so deleting the seeded data
 * later doesn't bring it back. Programs are owned by the root tenant (DataInitializer assigns it at startup).
 * <p>
 * It seeds no projects and no performance data (outcomes come from the Kobo pipeline); the root tenant, roles
 * and super admin come from DataInitializer, which runs first.
 */
@Component
@ConditionalOnProperty(prefix = "app.seed", name = "corev2", havingValue = "true")
@RequiredArgsConstructor
@Slf4j
public class CoreV2Seeder implements CommandLineRunner {

    private static final String DIR = "seed/corev2/";

    private final KpiRepository kpiRepository;
    private final ProgramRepository programRepository;
    private final KpiTargetBaselineRepository targetRepository;
    private final AppEntityRepository entityRepository;
    private final AppConfig appConfig;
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
        Map<String, AppEntity> units = seedUnits();

        Map<String, Kpi> kpis = new LinkedHashMap<>();
        for (Map<String, String> r : SeedCsv.read(DIR + "kpis.csv")) {
            Kpi kpi = new Kpi();
            kpi.setCode(r.get("code"));
            kpi.setName(r.get("name"));
            kpi.setCategory(blankToNull(r.get("category")));
            kpi.setUnit(blankToNull(r.get("unit")));
            kpi.setAggregationMethod(AggregationMethod.valueOf(r.get("aggregation_method")));
            kpi.setDetails(blankToNull(r.get("details")));
            kpi.setDonorRelevant(Boolean.parseBoolean(r.get("donor_relevant")));
            kpi.setSensitive(Boolean.parseBoolean(r.get("sensitive")));
            String source = r.get("source");
            kpi.setSource(source == null || source.isBlank() ? null : require(units, source, "unit"));
            kpis.put(kpi.getCode(), kpiRepository.save(kpi));
        }

        List<KpiTargetBaseline> targets = new ArrayList<>();
        for (Map<String, String> r : SeedCsv.read(DIR + "kpi_targets.csv")) {
            Kpi kpi = require(kpis, r.get("kpi"), "KPI");
            int from = Integer.parseInt(r.get("start_year"));
            int to = Integer.parseInt(r.get("end_year"));
            for (int year = from; year <= to; year++) {
                KpiTargetBaseline target = new KpiTargetBaseline();
                target.setType(TargetBaselineType.TARGET);
                target.setKpi(kpi);
                target.setPeriod(new Period(year, null, null));
                target.setValue(new BigDecimal(r.get("value")));
                targets.add(target);
            }
        }
        targetRepository.saveAll(targets);

        List<Program> programs = new ArrayList<>();
        for (Map<String, String> r : SeedCsv.read(DIR + "programs.csv")) {
            Program program = new Program();
            program.setCode(r.get("code"));
            program.setName(r.get("name"));
            program.setSummary(blankToNull(r.get("science_area")));
            program.setStatus(ProjectStatus.valueOf(r.get("status")));
            programs.add(program);
        }
        programRepository.saveAll(programs);

        log.info("corev2 seed: {} units, {} KPIs, {} institution targets, {} programs",
                units.size(), kpis.size(), targets.size(), programs.size());
    }

    /** The units as sub entities of the root tenant, by name; units that already exist are reused. */
    private Map<String, AppEntity> seedUnits() {
        AppEntity root = entityRepository
                .findByNameAndType(appConfig.getParentEntity().getName(), AppEntityType.PARENT)
                .orElseThrow(() -> new IllegalStateException("Seed: the root tenant '"
                        + appConfig.getParentEntity().getName() + "' does not exist (it is created by the bootstrap)"));
        Map<String, AppEntity> units = new LinkedHashMap<>();
        for (Map<String, String> r : SeedCsv.read(DIR + "units.csv")) {
            AppEntity unit = entityRepository.findByNameAndParentId(r.get("name"), root.getId()).orElseGet(() -> {
                AppEntity created = new AppEntity();
                created.setName(r.get("name"));
                created.setAbbrev(blankToNull(r.get("abbrev")));
                created.setDescription(blankToNull(r.get("description")));
                created.setType(AppEntityType.SERVICE_UNIT);
                created.setStatus(Status.ACTIVE);
                created.setParent(root);
                return entityRepository.save(created);
            });
            units.put(unit.getName(), unit);
        }
        return units;
    }

    private static <T> T require(Map<String, T> byCode, String code, String what) {
        T found = byCode.get(code);
        if (found == null) {
            throw new IllegalStateException("Seed: unknown " + what + " '" + code + "'");
        }
        return found;
    }

    private static String blankToNull(String s) {
        return s == null || s.isBlank() ? null : s;
    }
}
