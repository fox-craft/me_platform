package com.foxcraft.meapi.corev2.dto.request;

import com.foxcraft.meapi.corev2.model.AggregationMethod;
import com.foxcraft.meapi.corev2.model.DisaggregatorConfig;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

import java.util.UUID;

/**
 * donorRelevant / sensitive: left unchanged when null (false on create). sourceEntityId: the tenant the data
 * comes from (a unit of the organisation); null clears it.
 */
public record KpiRequest(
        @NotBlank String code,
        @NotBlank String name,
        String details,
        String category,
        UUID sourceEntityId,
        DisaggregatorConfig disaggregatorConfig,
        String unit,
        @NotNull AggregationMethod aggregationMethod,
        Boolean donorRelevant,
        Boolean sensitive) {
}
