package com.foxcraft.meapi.corev2.dto.response;

import com.foxcraft.meapi.corev2.model.AggregationMethod;

import java.math.BigDecimal;
import java.util.UUID;

/** One dashboard value per KPI, aggregated over the filtered outcomes. */
public record KpiMetricResponse(
        UUID kpiId,
        String kpiCode,
        String kpiName,
        String unit,
        AggregationMethod aggregationMethod,
        BigDecimal value,
        Double progress,
        Double variance,
        long outcomeCount) {
}
