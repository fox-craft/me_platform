package com.foxcraft.meapi.corev2.dto.response;

import com.foxcraft.meapi.corev2.model.AggregationMethod;
import com.foxcraft.meapi.corev2.model.DisaggregatorConfig;
import com.foxcraft.meapi.lib.dto.AuditResponse;

import java.util.UUID;

public record KpiResponse(
        UUID id,
        String code,
        String name,
        String details,
        String category,
        UUID sourceEntityId,
        String sourceEntityName,
        DisaggregatorConfig disaggregatorConfig,
        String unit,
        AggregationMethod aggregationMethod,
        boolean donorRelevant,
        boolean sensitive,
        AuditResponse audit) {
}
