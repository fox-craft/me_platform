package com.foxcraft.meapi.corev2.dto.response;

import java.math.BigDecimal;
import java.util.UUID;

/**
 * A project's progress from its (non-cancelled) activities.
 *
 * @param progress     budget-weighted % done; the plain average when no activity has a budget
 * @param earnedValue  Σ budget × % done: the expense the progress justifies
 * @param spent        Σ actual expenses
 * @param costVariance earnedValue − spent (negative: spending ahead of progress)
 * @param budgetUsed   spent / budget, %
 */
public record ActivitySummaryResponse(
        UUID projectId,
        long activities,
        long completed,
        BigDecimal budget,
        BigDecimal spent,
        BigDecimal earnedValue,
        BigDecimal costVariance,
        BigDecimal progress,
        BigDecimal budgetUsed) {
}
