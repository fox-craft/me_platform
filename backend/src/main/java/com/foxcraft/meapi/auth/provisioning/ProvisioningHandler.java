package com.foxcraft.meapi.auth.provisioning;

import com.foxcraft.meapi.auth.domain.User;

/**
 * Carries out provisioning tasks in one target system. Implementations must be idempotent
 * (a task is retried after a timeout even if the system did act) and throw on failure.
 */
public interface ProvisioningHandler {
    ProvisioningTarget target();

    /** Runs in the worker's transaction; changes to user (e.g. a linked identity) are saved with it. */
    void handle(ProvisioningAction action, User user);
}
