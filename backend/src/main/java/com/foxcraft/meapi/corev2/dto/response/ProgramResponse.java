package com.foxcraft.meapi.corev2.dto.response;

import com.foxcraft.meapi.lib.dto.AuditResponse;

import java.util.UUID;

public record ProgramResponse(UUID id, String code, String name, String summary, UUID ownerEntityId,
        AuditResponse audit) {
}
