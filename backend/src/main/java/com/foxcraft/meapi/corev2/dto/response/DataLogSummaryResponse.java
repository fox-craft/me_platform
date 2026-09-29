package com.foxcraft.meapi.corev2.dto.response;

import java.time.LocalDateTime;
import java.util.UUID;

public record DataLogSummaryResponse(
        UUID id,
        UUID projectId,
        String projectCode,
        UUID programId,
        String programCode,
        String assetUid,
        Integer submissionCount,
        LocalDateTime createdDate) {
}
