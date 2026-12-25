package com.foxcraft.meapi.auth.dto.request;

import com.foxcraft.meapi.auth.domain.AppEntityType;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

import java.util.UUID;

/** A tenant. parentId defaults to the caller's tenant (the root, Amilen, for Amilen admins). */
public record CreateEntityRequest(
        @NotBlank String name,
        String abbrev,
        @NotNull AppEntityType type,
        UUID parentId,
        String description,
        String contactEmail,
        String country) {
}
