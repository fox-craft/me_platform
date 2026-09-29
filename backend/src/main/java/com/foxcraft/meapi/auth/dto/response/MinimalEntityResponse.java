package com.foxcraft.meapi.auth.dto.response;

import com.foxcraft.meapi.auth.domain.AppEntityType;
import com.foxcraft.meapi.auth.domain.Status;

public record MinimalEntityResponse(
        String id, String name, AppEntityType type, Status status) {
}
