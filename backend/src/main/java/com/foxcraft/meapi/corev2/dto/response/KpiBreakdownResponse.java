package com.foxcraft.meapi.corev2.dto.response;

import java.math.BigDecimal;
import java.util.List;
import java.util.Map;

/**
 * A KPI's values along one disaggregate (e.g. sex): per value of it (female, male), the KPI's
 * value in each year with outcomes, aggregated with the KPI's method.
 *
 * @param key      the disaggregate, e.g. "sex"
 * @param segments one per value of the disaggregate, in alphabetical order
 */
public record KpiBreakdownResponse(String key, List<Segment> segments) {

    /** @param years value per year */
    public record Segment(String value, Map<Integer, BigDecimal> years) {
    }
}
