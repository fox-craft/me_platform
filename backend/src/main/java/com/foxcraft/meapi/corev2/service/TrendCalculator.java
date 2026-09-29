package com.foxcraft.meapi.corev2.service;

import com.foxcraft.meapi.corev2.model.AdminLevel;
import com.foxcraft.meapi.corev2.model.KpiMeasurement;
import com.foxcraft.meapi.corev2.model.KpiOutcome;
import com.foxcraft.meapi.corev2.model.KpiTargetBaseline;
import com.foxcraft.meapi.corev2.model.Period;
import com.foxcraft.meapi.corev2.model.TargetBaselineType;
import com.foxcraft.meapi.corev2.model.Trend;
import com.foxcraft.meapi.corev2.repository.KpiTargetBaselineRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.Comparator;
import java.util.List;
import java.util.Objects;
import java.util.Optional;
import java.util.UUID;

/**
 * Sets an outcome's trend and onTrack from its matching target and baseline
 * (same KPI, program, project, admin area and disaggregate):
 * - target: the one for exactly the outcome's period
 * - baseline: the latest one at or before the outcome's year
 * Trend is only set when both exist; otherwise trend and onTrack are null.
 */
@Component("v2TrendCalculator")
@RequiredArgsConstructor
public class TrendCalculator {

    private static final BigDecimal HUNDRED = BigDecimal.valueOf(100);

    private final KpiTargetBaselineRepository targetBaselineRepository;

    public void apply(KpiOutcome outcome) {
        UUID kpiId = outcome.getKpi().getId();
        UUID programId = outcome.getProgram() == null ? null : outcome.getProgram().getId();
        UUID projectId = outcome.getProject() == null ? null : outcome.getProject().getId();
        Integer year = outcome.getPeriod().getYear();

        Optional<KpiTargetBaseline> target = targetBaselineRepository
                .findCandidates(kpiId, TargetBaselineType.TARGET, programId, projectId, year).stream()
                .filter(t -> sameCell(t, outcome) && Objects.equals(t.getPeriod(), outcome.getPeriod()))
                .findFirst();
        Optional<KpiTargetBaseline> baseline = latest(targetBaselineRepository
                .findCandidates(kpiId, TargetBaselineType.BASELINE, programId, projectId, year).stream()
                .filter(b -> sameCell(b, outcome)).toList());

        apply(outcome, target.orElse(null), baseline.orElse(null));
    }

    /** Pure calculation, also used by the seeder with in-memory targets/baselines. */
    public static void apply(KpiOutcome outcome, KpiTargetBaseline target, KpiTargetBaseline baseline) {
        if (target == null || baseline == null || outcome.getValue() == null
                || target.getValue() == null || baseline.getValue() == null) {
            outcome.setTrend(null);
            outcome.setOnTrack(null);
            return;
        }
        BigDecimal actual = outcome.getValue();
        BigDecimal targetValue = target.getValue();
        BigDecimal baselineValue = baseline.getValue();

        Double progress = progress(actual, targetValue, baselineValue);
        Double variance = variance(actual, targetValue);

        outcome.setTrend(new Trend(progress, variance));
        // Assumes higher is better, which holds for the current KPI catalogue.
        outcome.setOnTrack(actual.compareTo(targetValue) >= 0);
    }

    /** (actual − baseline) / (target − baseline) × 100; null when it can't be computed. */
    public static Double progress(BigDecimal actual, BigDecimal target, BigDecimal baseline) {
        if (actual == null || target == null || baseline == null || target.compareTo(baseline) == 0)
            return null;
        return percent(actual.subtract(baseline), target.subtract(baseline));
    }

    /** (actual − target) / target × 100; null when it can't be computed. */
    public static Double variance(BigDecimal actual, BigDecimal target) {
        if (actual == null || target == null || target.signum() == 0)
            return null;
        return percent(actual.subtract(target), target);
    }

    private static Double percent(BigDecimal numerator, BigDecimal denominator) {
        return numerator.divide(denominator, 6, RoundingMode.HALF_UP).multiply(HUNDRED)
                .setScale(2, RoundingMode.HALF_UP).doubleValue();
    }

    static boolean sameCell(KpiMeasurement a, KpiMeasurement b) {
        return Objects.equals(admin(a), admin(b)) && Objects.equals(a.getDisaggregate(), b.getDisaggregate());
    }

    private static AdminLevel admin(KpiMeasurement m) {
        return m.getAdmin() == null ? new AdminLevel() : m.getAdmin();
    }

    private static Optional<KpiTargetBaseline> latest(List<KpiTargetBaseline> baselines) {
        return baselines.stream().max(Comparator.comparing(KpiTargetBaseline::getPeriod, PERIOD_ORDER));
    }

    static final Comparator<Period> PERIOD_ORDER = Comparator
            .comparing(Period::getYear)
            .thenComparing(p -> p.getQuarter() == null ? 0 : p.getQuarter().ordinal() + 1)
            .thenComparing(p -> p.getMonth() == null ? 0 : p.getMonth());
}
