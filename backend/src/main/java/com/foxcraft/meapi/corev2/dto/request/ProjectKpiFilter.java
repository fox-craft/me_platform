package com.foxcraft.meapi.corev2.dto.request;

import java.util.UUID;

public record ProjectKpiFilter(UUID projectId, UUID programId, UUID kpiId, String assetUid) {
}
