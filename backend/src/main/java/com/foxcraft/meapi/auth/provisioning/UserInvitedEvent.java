package com.foxcraft.meapi.auth.provisioning;

import java.util.UUID;

/**
 * An admin invited the user (or asked to send the invitation again): create the account in each system and send the set-password email.
 * Publish it inside the transaction making the change; ProvisioningEventListener turns it
 * into provisioning tasks in that same transaction.
 */
public record UserInvitedEvent(UUID userId) {
}
