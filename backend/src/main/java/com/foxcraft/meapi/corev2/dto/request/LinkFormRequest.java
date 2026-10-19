package com.foxcraft.meapi.corev2.dto.request;

import jakarta.validation.constraints.NotBlank;

/** Links a FormBuilder form (KPI asset uid) to a project. */
public record LinkFormRequest(@NotBlank String assetUid) {
}
