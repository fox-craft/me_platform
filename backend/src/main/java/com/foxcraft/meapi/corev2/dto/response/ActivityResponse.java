package com.foxcraft.meapi.corev2.dto.response;

import com.foxcraft.meapi.corev2.model.ActivityStatus;
import com.foxcraft.meapi.corev2.model.AdminAreas;
import com.foxcraft.meapi.lib.dto.AuditResponse;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.List;
import java.util.UUID;

/** earnedValue = budget × progress %, the expense the progress justifies; costVariance = earnedValue − spent. */
public record ActivityResponse(
        UUID id,
        UUID projectId,
        String code,
        String name,
        String description,
        String lead,
        LocalDate startDate,
        LocalDate endDate,
        BigDecimal budget,
        BigDecimal spent,
        BigDecimal progress,
        ActivityStatus status,
        BigDecimal earnedValue,
        BigDecimal costVariance,
        List<MinimalUser> assignedStaff,
        AdminAreas areas,
        AuditResponse audit) {
}
