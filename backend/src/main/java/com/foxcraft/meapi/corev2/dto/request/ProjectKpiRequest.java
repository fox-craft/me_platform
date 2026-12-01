package com.foxcraft.meapi.corev2.dto.request;

import com.foxcraft.meapi.corev2.model.DisaggregatorConfig;
import jakarta.validation.constraints.NotNull;

import java.util.List;
import java.util.Map;
import java.util.UUID;

public record ProjectKpiRequest(
        @NotNull UUID projectId,
        @NotNull UUID programId,
        @NotNull UUID kpiId,
        List<String> localIndicators,
        List<String> localOutcomes,
        Map<String, Object> dataSourceConfig,
        String assetUid,
        String blockKey,
        String valueQuestion,
        DisaggregatorConfig disaggregatorConfig,
        Boolean inheritDisaggregatorConfig,
        Map<String, Object> mapping) {
}
