package com.foxcraft.meapi.corev2.dto.request;

import com.foxcraft.meapi.corev2.model.AggregationMethod;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

/** donorRelevant / sensitive: left unchanged when null (false on create). */
public record KpiRequest(
        @NotBlank String code,
        @NotBlank String name,
        String details,
        String category,
        String unit,
        @NotNull AggregationMethod aggregationMethod,
        Boolean donorRelevant,
        Boolean sensitive) {
}
