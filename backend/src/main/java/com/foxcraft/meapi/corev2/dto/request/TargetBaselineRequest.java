package com.foxcraft.meapi.corev2.dto.request;

import com.foxcraft.meapi.corev2.dto.AdminLevelDto;
import com.foxcraft.meapi.corev2.dto.PeriodDto;
import com.foxcraft.meapi.corev2.model.TargetBaselineType;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotNull;

import java.math.BigDecimal;
import java.util.Map;
import java.util.UUID;

public record TargetBaselineRequest(
        @NotNull TargetBaselineType type,
        @NotNull UUID kpiId,
        UUID programId,
        UUID projectId,
        @NotNull @Valid PeriodDto period,
        AdminLevelDto admin,
        Map<String, String> disaggregate,
        @NotNull BigDecimal value,
        UUID datasetId) {
}
