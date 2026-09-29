package com.foxcraft.meapi.corev2.model;

import java.math.BigDecimal;
import java.math.RoundingMode;

/**
 * How a KPI value stands against its target (assumes higher is better, as TrendCalculator does):
 * ON_TRACK at or above target, AT_RISK from 80% of target, OFF_TRACK below that; NO_TARGET
 * when there is no value or no (positive) target to compare with.
 */
public enum KpiStatus {
    ON_TRACK, AT_RISK, OFF_TRACK, NO_TARGET;

    static final BigDecimal AT_RISK_FROM = BigDecimal.valueOf(80);

    public static KpiStatus of(BigDecimal value, BigDecimal target) {
        if (value == null || target == null || target.signum() <= 0)
            return NO_TARGET;
        if (value.compareTo(target) >= 0)
            return ON_TRACK;
        BigDecimal achieved = value.multiply(BigDecimal.valueOf(100)).divide(target, 2, RoundingMode.HALF_UP);
        return achieved.compareTo(AT_RISK_FROM) >= 0 ? AT_RISK : OFF_TRACK;
    }
}
