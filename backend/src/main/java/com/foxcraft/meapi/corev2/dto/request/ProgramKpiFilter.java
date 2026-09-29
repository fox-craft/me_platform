package com.foxcraft.meapi.corev2.dto.request;

import java.util.UUID;

public record ProgramKpiFilter(UUID programId, UUID kpiId) {
}
