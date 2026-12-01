package com.foxcraft.meapi.corev2.service;

import com.foxcraft.meapi.corev2.model.AggregationMethod;
import com.foxcraft.meapi.corev2.service.TrendService.PeriodSum;
import com.foxcraft.meapi.lib.Quarter;
import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;

/** How outcome rows with numerators and denominators combine, and the drill-down from their lineage. */
class RollupTest {

    private static PeriodSum ratio(Quarter quarter, String sum, long count, String numerator, String denominator,
            long ratios) {
        return new PeriodSum(2026, quarter, null, new BigDecimal(sum), count, new BigDecimal(numerator),
                new BigDecimal(denominator), ratios);
    }

    @Test
    void percentagesDivideTheSummedPartsInsteadOfAveragingTheRows() {
        // 1/1 (100%) and 1/10 (10%): 2 of 11, not 55%
        List<PeriodSum> rows = List.of(ratio(Quarter.Q1, "100", 1, "1", "1", 1), ratio(Quarter.Q2, "10", 1, "1", "10", 1));
        assertThat(TrendService.aggregate(AggregationMethod.PERCENTAGE, true, rows)).isEqualByComparingTo("18.1818");
    }

    @Test
    void ratiosAndAveragesDivideTheSummedPartsWithoutScaling() {
        List<PeriodSum> rows = List.of(ratio(Quarter.Q1, "10", 1, "10", "1", 1), ratio(Quarter.Q2, "2", 1, "20", "10", 1));
        assertThat(TrendService.aggregate(AggregationMethod.RATIO, rows)).isEqualByComparingTo("2.7273");
        assertThat(TrendService.aggregate(AggregationMethod.WEIGHTED_AVERAGE, rows)).isEqualByComparingTo("2.7273");
    }

    @Test
    void rowsWithoutPartsFallBackToTheMeanOfTheRows() {
        List<PeriodSum> mixed = List.of(ratio(Quarter.Q1, "110", 2, "1", "1", 1)); // one of two rows has no parts
        assertThat(TrendService.aggregate(AggregationMethod.PERCENTAGE, true, mixed)).isEqualByComparingTo("55");
    }

    @Test
    void latestCountsOfTwoProjectsAddUp() {
        List<PeriodSum> rows = List.of(new PeriodSum(2026, Quarter.Q2, null, new BigDecimal("8"), 2)); // 3 + 5
        assertThat(TrendService.aggregate(AggregationMethod.LATEST, rows)).isEqualByComparingTo("8");
    }

    @Test
    void drillDownReturnsTheSubmissionsOfThisDumpThatWereCounted() {
        UUID dump = UUID.randomUUID();
        List<Map<String, Object>> submissions = List.of(Map.of("_id", 1), Map.of("_id", 2), Map.of("_uuid", "u3"));
        List<Map<String, Object>> units = List.of(
                Map.of("d", dump.toString(), "s", "1", "i", "0"),
                Map.of("d", dump.toString(), "s", "1", "i", "1"),
                Map.of("d", dump.toString(), "s", "u3", "i", ""),
                Map.of("d", UUID.randomUUID().toString(), "s", "2", "i", "0")); // counted from another form's dump
        assertThat(OutcomeSubmissions.counted(submissions, units, dump))
                .containsExactly(submissions.get(0), submissions.get(2));
    }
}
