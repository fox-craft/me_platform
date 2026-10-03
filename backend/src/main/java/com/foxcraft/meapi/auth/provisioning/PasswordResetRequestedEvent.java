package com.foxcraft.meapi.auth.provisioning;

import java.util.UUID;

/**
 * An admin asked for the user to choose a new password.
 * Publish it inside the transaction making the change; ProvisioningEventListener turns it
 * into provisioning tasks in that same transaction.
 */
public record PasswordResetRequestedEvent(UUID userId) {
}
