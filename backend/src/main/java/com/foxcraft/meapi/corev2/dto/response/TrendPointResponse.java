package com.foxcraft.meapi.corev2.dto.response;

import com.foxcraft.meapi.corev2.model.KpiStatus;
import com.foxcraft.meapi.lib.Quarter;

import java.math.BigDecimal;

/**
 * One period of a KPI trend. quarter is null at YEARS granularity.
 *
 * @param value        the outcomes of the period, combined with the KPI's aggregation method
 * @param target       the targets of the period, combined the same way (null without targets)
 * @param progress     (value − baseline) / (target − baseline) × 100
 * @param variance     (value − target) / target × 100
 * @param onTrack      value ≥ target
 * @param status       ON_TRACK / AT_RISK (≥ 80% of target) / OFF_TRACK / NO_TARGET
 * @param outcomeCount outcomes the value is built from (0 for a target-only period)
 */
public record TrendPointResponse(
        int year,
        Quarter quarter,
        BigDecimal value,
        BigDecimal target,
        Double progress,
        Double variance,
        Boolean onTrack,
        KpiStatus status,
        long outcomeCount) {
}
