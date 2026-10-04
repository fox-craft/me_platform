package com.foxcraft.meapi.corev2.dto.request;

import jakarta.validation.constraints.NotNull;

import java.util.List;
import java.util.UUID;

/** The users who collect data with a form: replaces the form's data collectors. */
public record FormCollectorsRequest(@NotNull List<UUID> userIds) {
}
