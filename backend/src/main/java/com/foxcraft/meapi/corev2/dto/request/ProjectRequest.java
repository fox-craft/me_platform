package com.foxcraft.meapi.corev2.dto.request;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;

import java.util.Set;
import java.util.UUID;

/**
 * ownerEntityId: the owning tenant; defaults to the caller's tenant on create and is kept on update when null.
 * linkedEntityIds: partner/donor tenants that see the project's data; left unchanged when null.
 */
public record ProjectRequest(@NotBlank String code, @NotBlank String name, String summary, UUID ownerEntityId,
        Set<UUID> linkedEntityIds, @Pattern(regexp = "[A-Z]{3}", message = "must be a 3-letter currency code") String currency) {
}
