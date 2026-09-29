package com.foxcraft.meapi.corev2.dto.response;

import com.foxcraft.meapi.corev2.dto.request.TrendGranularity;
import com.foxcraft.meapi.corev2.model.AggregationMethod;

import java.math.BigDecimal;
import java.util.List;
import java.util.UUID;

/**
 * A KPI's trend over the filtered outcomes: one point per year or quarter, oldest first,
 * covering every period that has outcomes or targets.
 *
 * @param baseline the latest baseline of each matching cell (area, disaggregate, program/project),
 *                 combined with the KPI's aggregation method; progress is measured from it
 */
public record KpiTrendResponse(
        UUID kpiId,
        String kpiCode,
        String kpiName,
        String unit,
        AggregationMethod aggregationMethod,
        TrendGranularity granularity,
        BigDecimal baseline,
        List<TrendPointResponse> points) {
}
