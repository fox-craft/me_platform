package com.foxcraft.meapi.corev2.dto.response;

import com.foxcraft.meapi.corev2.model.AdminAreas;
import com.foxcraft.meapi.corev2.model.ProjectStatus;
import com.foxcraft.meapi.lib.dto.AuditResponse;

import java.math.BigDecimal;
import java.util.Set;
import java.util.UUID;

public record ProjectResponse(
        UUID id,
        String code,
        String name,
        String summary,
        String currency,
        UUID ownerEntityId,
        Set<UUID> linkedEntityIds,
        Set<UUID> programIds,
        Integer startYear,
        Integer endYear,
        BigDecimal budget,
        ProjectStatus status,
        MinimalUser manager,
        AdminAreas areas,
        AuditResponse audit) {
}
