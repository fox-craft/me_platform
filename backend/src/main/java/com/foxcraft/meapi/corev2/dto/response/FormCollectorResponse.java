package com.foxcraft.meapi.corev2.dto.response;

import com.foxcraft.meapi.corev2.model.CollectorStatus;

import java.util.UUID;

/** A user assigned to a form as a data collector, and where their link stands. */
public record FormCollectorResponse(UUID id, MinimalUser user, String email, CollectorStatus status,
        String lastError) {
}
