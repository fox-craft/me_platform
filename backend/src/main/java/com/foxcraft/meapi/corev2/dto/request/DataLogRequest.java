package com.foxcraft.meapi.corev2.dto.request;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

import java.util.List;
import java.util.Map;
import java.util.UUID;

public record DataLogRequest(UUID projectId, UUID programId, @NotBlank String assetUid, @NotNull List<Map<String, Object>> data) {
}
