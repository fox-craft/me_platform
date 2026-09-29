package com.foxcraft.meapi.corev2.model;

import java.util.Map;

/**
 * How the Kobo pipeline turns a ProjectKpi's survey block into KpiOutcomes.
 * Stored as jsonb on ProjectKpi. Mapping values are question keys from the
 * standard Kobo data dictionary.
 *
 * @param disaggregatorMappings disaggregate name → question key, e.g. {"sex": "rsp_sex"}
 * @param aggregateMethod       overrides the KPI's aggregation method for this project when set
 * @param adminMappings         admin level → question key, keys: admin0_en, region, admin1_en
 * @param filterMappings        question key → required value; submissions not matching are skipped
 */
public record DisaggregatorConfig(
        Map<String, String> disaggregatorMappings,
        AggregationMethod aggregateMethod,
        Map<String, String> adminMappings,
        Map<String, String> filterMappings) {
}
