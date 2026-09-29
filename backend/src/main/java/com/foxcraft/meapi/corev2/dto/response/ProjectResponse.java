package com.foxcraft.meapi.corev2.dto.response;

import com.foxcraft.meapi.lib.dto.AuditResponse;

import java.util.Set;
import java.util.UUID;

public record ProjectResponse(UUID id, String code, String name, String summary, String currency, UUID ownerEntityId,
        Set<UUID> linkedEntityIds, AuditResponse audit) {
}
