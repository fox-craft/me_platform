package com.foxcraft.meapi.corev2.dto.request;

import jakarta.validation.constraints.NotBlank;

import java.util.UUID;

/** ownerEntityId: the owning tenant; defaults to the caller's tenant on create and is kept on update when null. */
public record ProgramRequest(@NotBlank String code, @NotBlank String name, String summary, UUID ownerEntityId) {
}
