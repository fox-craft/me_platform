package com.foxcraft.meapi.corev2.service;

import com.foxcraft.meapi.corev2.dto.request.TrendGranularity;
import com.foxcraft.meapi.corev2.dto.response.KpiBreakdownResponse;
import com.foxcraft.meapi.corev2.dto.response.KpiDetailResponse;
import com.foxcraft.meapi.corev2.dto.response.KpiTrendResponse;
import com.foxcraft.meapi.corev2.dto.response.TrendPointResponse;
import com.foxcraft.meapi.corev2.model.KpiStatus;
import com.foxcraft.meapi.corev2.model.AdminAreas;
import com.foxcraft.meapi.corev2.model.AdminLevel;
import com.foxcraft.meapi.corev2.model.Program;
import com.foxcraft.meapi.corev2.model.Project;
import com.foxcraft.meapi.corev2.model.AggregationMethod;
import com.foxcraft.meapi.corev2.model.KpiTargetBaseline;
import com.foxcraft.meapi.corev2.model.Period;
import com.foxcraft.meapi.corev2.repository.CoreV2Specifications;
import com.foxcraft.meapi.corev2.service.TrendService.DisaggregateSum;
import com.foxcraft.meapi.corev2.service.TrendService.PeriodSum;
import com.foxcraft.meapi.lib.Quarter;
import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.util.List;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;

class TrendServiceTest {

    private static PeriodSum q(int year, Quarter quarter, String sum, long count) {
        return new PeriodSum(year, quarter, null, new BigDecimal(sum), count);
    }

    @Test
    void yearlySumKpiAddsItsQuartersAndComputesProgressFromAggregates() {
        List<PeriodSum> actual = List.of(q(2024, Quarter.Q1, "100", 2), q(2024, Quarter.Q2, "150", 2),
                q(2025, Quarter.Q1, "200", 2));
        List<PeriodSum> targets = List.of(q(2024, Quarter.Q1, "120", 2), q(2024, Quarter.Q2, "130", 2),
                q(2025, Quarter.Q1, "250", 2));

        List<TrendPointResponse> points = TrendService.points(AggregationMethod.SUM, TrendGranularity.YEARS,
                new BigDecimal("50"), actual, targets);

        assertThat(points).extracting(TrendPointResponse::year).containsExactly(2024, 2025);
        TrendPointResponse y2024 = points.get(0);
        assertThat(y2024.quarter()).isNull();
        assertThat(y2024.value()).isEqualByComparingTo("250");
        assertThat(y2024.target()).isEqualByComparingTo("250");
        assertThat(y2024.progress()).isEqualTo(100.0); // (250-50)/(250-50)
        assertThat(y2024.variance()).isEqualTo(0.0);
        assertThat(y2024.onTrack()).isTrue();
        assertThat(y2024.outcomeCount()).isEqualTo(4);

        TrendPointResponse y2025 = points.get(1);
        assertThat(y2025.progress()).isEqualTo(75.0); // (200-50)/(250-50)
        assertThat(y2025.variance()).isEqualTo(-20.0); // (200-250)/250
        assertThat(y2025.onTrack()).isFalse();
    }

    @Test
    void quarterlyGranularityGivesOnePointPerQuarterAndPlacesMonthsInTheirQuarter() {
        List<PeriodSum> actual = List.of(q(2025, Quarter.Q1, "10", 1),
                new PeriodSum(2025, null, 5, new BigDecimal("7"), 1), // May -> Q2
                new PeriodSum(2025, null, 6, new BigDecimal("3"), 1), // June -> Q2
                new PeriodSum(2025, null, null, new BigDecimal("99"), 1)); // whole year: no quarter

        List<TrendPointResponse> points = TrendService.points(AggregationMethod.SUM, TrendGranularity.QUARTERS,
                null, actual, List.of());

        assertThat(points).extracting(TrendPointResponse::quarter).containsExactly(Quarter.Q1, Quarter.Q2);
        assertThat(points.get(1).value()).isEqualByComparingTo("10");
        assertThat(points.get(1).target()).isNull();
        assertThat(points.get(1).progress()).isNull();
    }

    @Test
    void targetOnlyPeriodsAreIncludedSoTheTargetLineExtends() {
        List<TrendPointResponse> points = TrendService.points(AggregationMethod.SUM, TrendGranularity.YEARS, null,
                List.of(q(2024, Quarter.Q4, "5", 1)), List.of(q(2026, Quarter.Q4, "9", 1)));

        assertThat(points).extracting(TrendPointResponse::year).containsExactly(2024, 2026);
        assertThat(points.get(1).value()).isNull();
        assertThat(points.get(1).outcomeCount()).isZero();
    }

    @Test
    void latestIsTheSnapshotOfTheLastPeriodInTheYearNotASum() {
        List<PeriodSum> rows = List.of(q(2025, Quarter.Q1, "40", 2), q(2025, Quarter.Q4, "130", 2));
        // the Q4 rows only: added up for a count (two projects' collaborations), averaged for a % KPI
        assertThat(TrendService.aggregate(AggregationMethod.LATEST, rows)).isEqualByComparingTo("130");
        assertThat(TrendService.aggregate(AggregationMethod.LATEST, true, rows)).isEqualByComparingTo("65");
    }

    @Test
    void averagesAreWeightedByOutcomeCount() {
        List<PeriodSum> rows = List.of(q(2025, Quarter.Q1, "30", 3), q(2025, Quarter.Q2, "10", 1)); // 40 / 4
        assertThat(TrendService.aggregate(AggregationMethod.PERCENTAGE, rows)).isEqualByComparingTo("10");
    }

    @Test
    void emptyPeriodsHaveNoValue() {
        assertThat(TrendService.aggregate(AggregationMethod.SUM, List.of())).isNull();
        assertThat(TrendService.bucket(List.of(new PeriodSum(2025, null, null, BigDecimal.ONE, 1)),
                TrendGranularity.QUARTERS)).isEqualTo(Map.of());
    }

    @Test
    void baselineTakesTheLatestPerCellAndSumsForCountKpis() {
        KpiTargetBaseline kenyaOld = baseline("Kenya", 2020, "100");
        KpiTargetBaseline kenyaNew = baseline("Kenya", 2022, "120");
        KpiTargetBaseline nigeria = baseline("Nigeria", 2022, "80");

        assertThat(TrendService.baseline(AggregationMethod.SUM, List.of(kenyaOld, kenyaNew, nigeria)))
                .isEqualByComparingTo("200");
        assertThat(TrendService.baseline(AggregationMethod.AVERAGE, List.of(kenyaOld, kenyaNew, nigeria)))
                .isEqualByComparingTo("100");
        assertThat(TrendService.baseline(AggregationMethod.SUM, List.of())).isNull();
    }

    @Test
    void tallyJudgesEachKpiOnItsLatestYearWithDataAndTakesTheWorstStatus() {
        KpiTrendResponse onTrackIn2024 = trend(point(2024, KpiStatus.ON_TRACK, 5), point(2025, KpiStatus.AT_RISK, 5));
        KpiTrendResponse noData = trend(point(2026, KpiStatus.NO_TARGET, 0)); // target only

        TrendService.Tally latest = TrendService.tally(List.of(onTrackIn2024, noData));
        assertThat(latest.count(KpiStatus.AT_RISK)).isEqualTo(1);
        assertThat(latest.count(KpiStatus.NO_TARGET)).isEqualTo(1);
        assertThat(latest.worst()).isEqualTo(KpiStatus.AT_RISK);
        assertThat(latest.firstYear()).isEqualTo(2024);
        assertThat(latest.lastYear()).isEqualTo(2025);
        assertThat(latest.outcomes()).isEqualTo(10);

        assertThat(TrendService.tally(List.of(noData)).worst()).isEqualTo(KpiStatus.NO_TARGET);
    }

    private static TrendPointResponse point(int year, KpiStatus status, long outcomes) {
        return new TrendPointResponse(year, null, BigDecimal.ONE, BigDecimal.ONE, null, null, null, status, outcomes);
    }

    private static KpiTrendResponse trend(TrendPointResponse... points) {
        return new KpiTrendResponse(null, "K", "K", null, AggregationMethod.SUM, TrendGranularity.YEARS, null,
                List.of(points));
    }

    private static KpiTargetBaseline baseline(String country, int year, String value) {
        KpiTargetBaseline b = new KpiTargetBaseline();
        b.setAdmin(new AdminLevel(country, null, null));
        b.setPeriod(new Period(year, null, null));
        b.setValue(new BigDecimal(value));
        return b;
    }

    @Test
    void breakdownsRollUpPerDisaggregateValueAndYearAndSkipCrossedRows() {
        List<DisaggregateSum> rows = List.of(
                new DisaggregateSum(Map.of("sex", "female"), q(2024, Quarter.Q1, "30", 1)),
                new DisaggregateSum(Map.of("sex", "female"), q(2024, Quarter.Q2, "20", 1)),
                new DisaggregateSum(Map.of("sex", "male"), q(2024, Quarter.Q1, "40", 1)),
                new DisaggregateSum(Map.of("sex", "female"), q(2025, Quarter.Q1, "70", 1)),
                new DisaggregateSum(Map.of("age_group", "youth"), q(2024, Quarter.Q1, "25", 1)),
                new DisaggregateSum(Map.of("sex", "female", "age_group", "youth"), q(2024, Quarter.Q1, "15", 1)));

        List<KpiBreakdownResponse> breakdowns = TrendService.breakdowns(AggregationMethod.SUM, rows);

        assertThat(breakdowns).extracting(KpiBreakdownResponse::key).containsExactly("age_group", "sex");
        KpiBreakdownResponse sex = breakdowns.get(1);
        assertThat(sex.segments()).extracting(KpiBreakdownResponse.Segment::value).containsExactly("female", "male");
        assertThat(sex.segments().get(0).years().get(2024)).isEqualByComparingTo("50");
        assertThat(sex.segments().get(0).years().get(2025)).isEqualByComparingTo("70");
        assertThat(sex.segments().get(1).years()).containsOnlyKeys(2024);
        assertThat(breakdowns.get(0).segments().get(0).years().get(2024)).isEqualByComparingTo("25");
    }

    @Test
    void disaggregateCombosTreatValuesOfAKeyAsAlternativesAndCombineKeys() {
        assertThat(CoreV2Specifications.disaggregateCombos(null)).containsExactly(Map.of());
        assertThat(CoreV2Specifications.disaggregateCombos(List.of("sex:female", "sex:male")))
                .containsExactly(Map.of("sex", "female"), Map.of("sex", "male"));
        assertThat(CoreV2Specifications.disaggregateCombos(List.of("sex:female", "sex:male", "age_group:youth")))
                .containsExactly(Map.of("sex", "female", "age_group", "youth"),
                        Map.of("sex", "male", "age_group", "youth"));
    }

    @Test
    void portfolioSpansTheProjectsYearsSumsBudgetsPerCurrencyAndUnitesTheirAreas() {
        Project a = project(2020, 2024, "USD", "100", List.of("West Africa"), List.of("Nigeria", "Ghana"));
        Project b = project(2022, 2027, "USD", "50", List.of("West Africa"), List.of("Nigeria"));
        Project c = project(null, null, "NGN", "7", null, List.of("Benin"));
        Project noBudget = project(2019, null, null, null, null, null);

        TrendService.Portfolio portfolio = TrendService.portfolio(List.of(a, b, c, noBudget));

        assertThat(portfolio.startYear()).isEqualTo(2019);
        assertThat(portfolio.endYear()).isEqualTo(2027);
        assertThat(portfolio.budgets()).containsOnlyKeys("NGN", "USD");
        assertThat(portfolio.budgets().get("USD")).isEqualByComparingTo("150");
        assertThat(portfolio.areas().getRegion()).containsExactly("West Africa");
        assertThat(portfolio.areas().getAdmin0()).containsExactly("Benin", "Ghana", "Nigeria");
        assertThat(TrendService.portfolio(List.of()).budgets()).isEmpty();
    }

    @Test
    void aProgramsOwnYearsGrantAndAreasReplaceTheRollUpOfItsProjects() {
        TrendService.Portfolio fromProjects = TrendService.portfolio(List.of(
                project(2020, 2024, "USD", "100", List.of("West Africa"), List.of("Nigeria"))));

        Program bare = new Program();
        assertThat(fromProjects.preferring(bare)).isEqualTo(fromProjects);

        Program own = new Program();
        own.setStartYear(2018);
        own.setBudget(new BigDecimal("900"));
        own.setCurrency("EUR");
        own.setAreas(new AdminAreas(List.of("East Africa"), List.of("Kenya"), null, null));
        TrendService.Portfolio preferred = fromProjects.preferring(own);
        assertThat(preferred.startYear()).isEqualTo(2018);
        assertThat(preferred.endYear()).isEqualTo(2024);
        assertThat(preferred.budgets()).containsOnlyKeys("EUR");
        assertThat(preferred.areas().getAdmin0()).containsExactly("Kenya");
    }

    @Test
    void performanceTakesTheLatestYearWithDataAndStatusCountsTallyTheLevels() {
        KpiDetailResponse.Performance withData = TrendService.performance(null, "P1", "One", null, null,
                trend(point(2024, KpiStatus.ON_TRACK, 5), point(2025, KpiStatus.AT_RISK, 5),
                        point(2026, KpiStatus.NO_TARGET, 0)));
        assertThat(withData.year()).isEqualTo(2025);
        assertThat(withData.status()).isEqualTo(KpiStatus.AT_RISK);
        assertThat(withData.outcomeCount()).isEqualTo(10);

        KpiDetailResponse.Performance hidden = TrendService.performance(null, "P2", "Two", null, null, null);
        assertThat(hidden.year()).isNull();
        assertThat(hidden.status()).isEqualTo(KpiStatus.NO_TARGET);

        KpiDetailResponse.StatusCounts counts = TrendService.statusCounts(List.of(withData, hidden));
        assertThat(counts.atRisk()).isEqualTo(1);
        assertThat(counts.noTarget()).isEqualTo(1);
        assertThat(counts.onTrack()).isZero();
    }

    private static Project project(Integer start, Integer end, String currency, String budget, List<String> regions,
            List<String> countries) {
        Project p = new Project();
        p.setStartYear(start);
        p.setEndYear(end);
        p.setCurrency(currency);
        p.setBudget(budget == null ? null : new BigDecimal(budget));
        p.setAreas(new AdminAreas(regions, countries, null, null));
        return p;
    }
}
