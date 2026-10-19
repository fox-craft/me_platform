package com.foxcraft.meapi.auth.provisioning;

import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;
import org.springframework.transaction.event.TransactionPhase;
import org.springframework.transaction.event.TransactionalEventListener;

/**
 * Turns user account events into provisioning tasks. BEFORE_COMMIT: the tasks are written in
 * the transaction that published the event, so they exist exactly when the change commits.
 */
@Component
@RequiredArgsConstructor
public class ProvisioningEventListener {
    private final ProvisioningService provisioning;

    @TransactionalEventListener(phase = TransactionPhase.BEFORE_COMMIT, fallbackExecution = true)
    public void onInvited(UserInvitedEvent event) {
        provisioning.enqueue(event.userId(), ProvisioningAction.INVITE);
    }

    @TransactionalEventListener(phase = TransactionPhase.BEFORE_COMMIT, fallbackExecution = true)
    public void onChanged(UserAccountChangedEvent event) {
        provisioning.enqueue(event.userId(), ProvisioningAction.SYNC);
    }

    @TransactionalEventListener(phase = TransactionPhase.BEFORE_COMMIT, fallbackExecution = true)
    public void onPasswordReset(PasswordResetRequestedEvent event) {
        provisioning.enqueue(event.userId(), ProvisioningAction.RESET_PASSWORD);
    }
}
