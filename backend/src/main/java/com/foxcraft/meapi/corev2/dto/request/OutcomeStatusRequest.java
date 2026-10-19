package com.foxcraft.meapi.corev2.dto.request;

import com.foxcraft.meapi.corev2.model.OutcomeStatus;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.NotNull;

import java.util.List;
import java.util.UUID;

/** Review decision for outcomes: status is VERIFIED (approved for use on the dashboards) or FLAGGED. */
public record OutcomeStatusRequest(@NotEmpty List<UUID> ids, @NotNull OutcomeStatus status) {
}
