package com.foxcraft.meapi.corev2.dto.response;

import com.foxcraft.meapi.corev2.dto.AdminLevelDto;
import com.foxcraft.meapi.corev2.dto.PeriodDto;
import com.foxcraft.meapi.corev2.model.TargetBaselineType;
import com.foxcraft.meapi.lib.dto.AuditResponse;

import java.math.BigDecimal;
import java.util.Map;
import java.util.UUID;

public record TargetBaselineResponse(
        UUID id,
        TargetBaselineType type,
        MinimalRef kpi,
        MinimalRef program,
        MinimalRef project,
        PeriodDto period,
        AdminLevelDto admin,
        Map<String, String> disaggregate,
        BigDecimal value,
        UUID datasetId,
        AuditResponse audit) {
}
