package com.foxcraft.meapi.corev2.dto.response;

import java.util.UUID;

/** A platform user as shown beside a project or activity: just who it is. */
public record MinimalUser(UUID id, String name) {
}
