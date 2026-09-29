package com.foxcraft.meapi.corev2.service;

import com.foxcraft.meapi.corev2.dto.response.ActivitySummaryResponse;
import com.foxcraft.meapi.corev2.model.Activity;
import com.foxcraft.meapi.corev2.model.ActivityStatus;
import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.util.List;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;

class ActivitySummaryTest {

    @Test
    void progressIsBudgetWeightedAndEarnedValueIsBudgetTimesProgress() {
        // 1000 at 50% + 3000 at 10% -> earned 500 + 300 = 800 of 4000 = 20%
        ActivitySummaryResponse s = ActivityService.summarize(UUID.randomUUID(), List.of(
                activity("1000", "50", "600", ActivityStatus.IN_PROGRESS),
                activity("3000", "10", "200", ActivityStatus.IN_PROGRESS)));

        assertThat(s.budget()).isEqualByComparingTo("4000");
        assertThat(s.earnedValue()).isEqualByComparingTo("800");
        assertThat(s.spent()).isEqualByComparingTo("800");
        assertThat(s.costVariance()).isEqualByComparingTo("0");
        assertThat(s.progress()).isEqualByComparingTo("20");
        assertThat(s.budgetUsed()).isEqualByComparingTo("20");
    }

    @Test
    void cancelledActivitiesDontCountAndCompletedAreCounted() {
        ActivitySummaryResponse s = ActivityService.summarize(UUID.randomUUID(), List.of(
                activity("1000", "100", "1200", ActivityStatus.COMPLETED),
                activity("5000", "40", "100", ActivityStatus.CANCELLED)));

        assertThat(s.activities()).isEqualTo(1);
        assertThat(s.completed()).isEqualTo(1);
        assertThat(s.progress()).isEqualByComparingTo("100");
        assertThat(s.costVariance()).isEqualByComparingTo("-200"); // overspent
    }

    @Test
    void withoutBudgetsProgressIsThePlainAverage() {
        ActivitySummaryResponse s = ActivityService.summarize(UUID.randomUUID(), List.of(
                activity(null, "20", null, ActivityStatus.IN_PROGRESS),
                activity(null, "60", null, ActivityStatus.IN_PROGRESS)));

        assertThat(s.progress()).isEqualByComparingTo("40");
        assertThat(s.budgetUsed()).isNull();
    }

    @Test
    void noActivitiesIsZero() {
        assertThat(ActivityService.summarize(UUID.randomUUID(), List.of()).progress()).isEqualByComparingTo("0");
    }

    private static Activity activity(String budget, String progress, String spent, ActivityStatus status) {
        Activity a = new Activity();
        a.setName("a");
        a.setBudget(budget == null ? null : new BigDecimal(budget));
        a.setProgress(new BigDecimal(progress));
        a.setSpent(spent == null ? null : new BigDecimal(spent));
        a.setStatus(status);
        return a;
    }
}
