package com.foxcraft.meapi.auth.dto.response;

import com.foxcraft.meapi.auth.provisioning.ProvisioningAction;
import com.foxcraft.meapi.auth.provisioning.ProvisioningStatus;
import com.foxcraft.meapi.auth.provisioning.ProvisioningTarget;
import com.foxcraft.meapi.auth.provisioning.ProvisioningTask;

import java.time.LocalDateTime;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * A user's provisioning state: overall (FAILED if any target failed, else PENDING if any is
 * still waiting, else DONE) and per target, from each target's latest task.
 */
public record ProvisioningStatusResponse(ProvisioningStatus status, Map<ProvisioningTarget, Target> targets) {

    public record Target(ProvisioningStatus status, ProvisioningAction action, int attempts, String lastError,
            LocalDateTime nextAttemptAt, LocalDateTime completedAt) {
    }

    /** tasks: one user's, oldest first. */
    public static ProvisioningStatusResponse from(List<ProvisioningTask> tasks) {
        Map<ProvisioningTarget, Target> targets = new LinkedHashMap<>();
        for (ProvisioningTarget target : ProvisioningTarget.values()) {
            List<ProvisioningTask> ofTarget = tasks.stream().filter(t -> t.getTarget() == target).toList();
            // an unfinished task matters more than a later finished one
            ofTarget.stream().filter(t -> t.getStatus() != ProvisioningStatus.DONE)
                    .max(Comparator.comparing(ProvisioningTask::getId))
                    .or(() -> ofTarget.stream().max(Comparator.comparing(ProvisioningTask::getId)))
                    .ifPresent(t -> targets.put(target, new Target(t.getStatus(), t.getAction(), t.getAttempts(),
                            t.getLastError(), t.getNextAttemptAt(), t.getCompletedAt())));
        }
        ProvisioningStatus overall = targets.values().stream().anyMatch(t -> t.status() == ProvisioningStatus.FAILED)
                ? ProvisioningStatus.FAILED
                : targets.values().stream().anyMatch(t -> t.status() == ProvisioningStatus.PENDING)
                        ? ProvisioningStatus.PENDING
                        : ProvisioningStatus.DONE;
        return new ProvisioningStatusResponse(overall, targets);
    }
}
