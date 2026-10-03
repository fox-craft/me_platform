package com.foxcraft.meapi.auth.provisioning;

import java.util.UUID;

/**
 * The user's profile, roles, tenant or status changed: bring their accounts in each system up to date.
 * Publish it inside the transaction making the change; ProvisioningEventListener turns it
 * into provisioning tasks in that same transaction.
 */
public record UserAccountChangedEvent(UUID userId) {
}
