package com.foxcraft.meapi.auth.dto.response;

import com.foxcraft.meapi.messaging.outbox.EmailKind;
import com.foxcraft.meapi.messaging.outbox.EmailOutbox;
import com.foxcraft.meapi.messaging.outbox.EmailStatus;

import java.time.LocalDateTime;

/** Delivery state of a queued email: PENDING (queued / retrying), SENT or FAILED. */
public record EmailStatusResponse(EmailKind kind, EmailStatus status, int attempts, String lastError,
        LocalDateTime queuedDate, LocalDateTime nextAttemptAt, LocalDateTime sentAt) {

    public static EmailStatusResponse from(EmailOutbox email) {
        return new EmailStatusResponse(email.getKind(), email.getStatus(), email.getAttempts(), email.getLastError(),
                email.getCreatedDate(), email.getNextAttemptAt(), email.getSentAt());
    }
}
