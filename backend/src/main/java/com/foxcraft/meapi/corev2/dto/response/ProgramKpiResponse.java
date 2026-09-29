package com.foxcraft.meapi.corev2.dto.response;

import java.util.UUID;

public record ProgramKpiResponse(UUID id, MinimalRef program, MinimalRef kpi) {
}
