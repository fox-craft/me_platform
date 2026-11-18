package com.foxcraft.meapi.corev2.dto.request;

import com.foxcraft.meapi.corev2.model.AdminAreas;
import com.foxcraft.meapi.corev2.model.ProjectStatus;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;

import java.math.BigDecimal;
import java.util.Set;
import java.util.UUID;

/**
 * ownerEntityId: the owning tenant; defaults to the caller's tenant on create and is kept on update when null.
 * linkedEntityIds: partner/donor tenants that see the project's data; left unchanged when null.
 * programIds: the programs the project belongs to (the caller must see them); left unchanged when null.
 * managerId: the platform user managing the project; null for none.
 * budget: the total project budget, in `currency`.
 */
public record ProjectRequest(
        @NotBlank String code,
        @NotBlank String name,
        String summary,
        UUID ownerEntityId,
        Set<UUID> linkedEntityIds,
        Set<UUID> programIds,
        @Pattern(regexp = "[A-Z]{3}", message = "must be a 3-letter currency code") String currency,
        @Min(1900) @Max(2200) Integer startYear,
        @Min(1900) @Max(2200) Integer endYear,
        @DecimalMin("0") BigDecimal budget,
        ProjectStatus status,
        UUID managerId,
        AdminAreas areas) {
}
