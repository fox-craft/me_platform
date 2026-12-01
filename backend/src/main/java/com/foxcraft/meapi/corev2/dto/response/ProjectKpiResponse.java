package com.foxcraft.meapi.corev2.dto.response;

import com.foxcraft.meapi.corev2.model.DisaggregatorConfig;
import com.foxcraft.meapi.lib.dto.AuditResponse;

import java.util.List;
import java.util.Map;
import java.util.UUID;

public record ProjectKpiResponse(
        UUID id,
        MinimalRef project,
        MinimalRef program,
        MinimalRef kpi,
        List<String> localIndicators,
        List<String> localOutcomes,
        Map<String, Object> dataSourceConfig,
        String assetUid,
        String blockKey,
        String valueQuestion,
        DisaggregatorConfig disaggregatorConfig,
        boolean inheritDisaggregatorConfig,
        DisaggregatorConfig effectiveDisaggregatorConfig,
        Map<String, Object> mapping,
        AuditResponse audit) {
}
