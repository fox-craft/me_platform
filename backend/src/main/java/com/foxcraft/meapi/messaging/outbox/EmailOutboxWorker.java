package com.foxcraft.meapi.messaging.outbox;

import com.foxcraft.meapi.messaging.MailService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Async;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionTemplate;

import java.time.LocalDateTime;

/**
 * Sends outbox emails: right after the enqueuing transaction commits ({@link #kick()}),
 * and on a schedule for retries and anything a restart interrupted. Each email is claimed,
 * sent and marked in its own short transaction, so a slow or failing SMTP server only
 * affects that one row.
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class EmailOutboxWorker {
    static final int BATCH = 20;

    private final EmailOutboxRepository repository;
    private final MailService mailService;
    private final TransactionTemplate transactionTemplate;

    /** Sends what is due now, off the request thread. */
    @Async
    public void kick() {
        processDue();
    }

    @Scheduled(fixedDelayString = "${app.email-config.outbox-poll-interval:PT30S}",
            initialDelayString = "${app.email-config.outbox-poll-interval:PT30S}")
    public void poll() {
        processDue();
    }

    /** Sends up to BATCH due emails; returns how many were attempted. */
    public int processDue() {
        int attempted = 0;
        while (attempted < BATCH && Boolean.TRUE.equals(transactionTemplate.execute(status -> sendNext()))) {
            attempted++;
        }
        return attempted;
    }

    private boolean sendNext() {
        EmailOutbox email = repository.claimNextDue(LocalDateTime.now()).orElse(null);
        if (email == null) {
            return false;
        }
        try {
            mailService.send(email.recipientArray(), email.getSubject(), email.getHtml());
            email.markSent(LocalDateTime.now());
            log.info("Sent {} email '{}' to {}", email.getKind(), email.getSubject(), email.getRecipients());
        } catch (RuntimeException e) {
            email.markAttemptFailed(rootMessage(e), LocalDateTime.now());
            if (email.getStatus() == EmailStatus.FAILED) {
                log.error("Gave up on {} email '{}' to {} after {} attempts: {}", email.getKind(),
                        email.getSubject(), email.getRecipients(), email.getAttempts(), email.getLastError());
            } else {
                log.warn("{} email '{}' to {} failed (attempt {}), retrying at {}: {}", email.getKind(),
                        email.getSubject(), email.getRecipients(), email.getAttempts(), email.getNextAttemptAt(),
                        email.getLastError());
            }
        }
        repository.save(email);
        return true;
    }

    private static String rootMessage(Throwable e) {
        Throwable root = e;
        while (root.getCause() != null && root.getCause() != root) {
            root = root.getCause();
        }
        String message = root.getMessage() != null ? root.getMessage() : root.getClass().getSimpleName();
        return root == e ? message : e.getClass().getSimpleName() + ": " + message;
    }
}
