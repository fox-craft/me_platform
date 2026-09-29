package com.foxcraft.meapi.corev2.dto.request;

import jakarta.validation.constraints.NotNull;

import java.util.UUID;

public record ProgramKpiRequest(@NotNull UUID programId, @NotNull UUID kpiId) {
}
