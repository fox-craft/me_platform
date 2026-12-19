package com.foxcraft.meapi.corev2.dto.response;

import java.util.UUID;

/** How many map submissions a program has under the map's filters; no program id: submissions with no program. */
public record SubmissionProgramCount(UUID programId, String programCode, long count) {
}
