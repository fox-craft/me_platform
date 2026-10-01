package com.foxcraft.meapi.corev2.dto.request;

import com.foxcraft.meapi.corev2.model.ActivityStatus;
import com.foxcraft.meapi.corev2.model.AdminAreas;
import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.NotBlank;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.Set;
import java.util.UUID;

/**
 * status defaults from progress when null: PLANNED at 0, IN_PROGRESS, COMPLETED at 100.
 * assignedStaffIds: the platform users working on the activity; null leaves them unchanged.
 */
public record ActivityRequest(
        String code,
        @NotBlank String name,
        String description,
        String lead,
        LocalDate startDate,
        LocalDate endDate,
        @DecimalMin("0") BigDecimal budget,
        @DecimalMin("0") BigDecimal spent,
        @DecimalMin("0") @DecimalMax("100") BigDecimal progress,
        ActivityStatus status,
        Set<UUID> assignedStaffIds,
        AdminAreas areas) {
}
