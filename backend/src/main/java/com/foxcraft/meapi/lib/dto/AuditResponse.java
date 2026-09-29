package com.foxcraft.meapi.lib.dto;

import java.time.LocalDateTime;

public record AuditResponse(
        String createdBy,
        LocalDateTime createdDate,
        String lastModifiedBy,
        LocalDateTime lastModifiedDate
) {
}
