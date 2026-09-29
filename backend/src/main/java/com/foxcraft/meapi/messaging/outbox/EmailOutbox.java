package com.foxcraft.meapi.messaging.outbox;

import com.foxcraft.meapi.lib.AbstractEntity;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Index;
import jakarta.persistence.Table;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.time.Duration;
import java.time.LocalDateTime;
import java.util.Arrays;
import java.util.List;
import java.util.UUID;

/**
 * An email waiting to be sent, written in the same transaction as the change it reports
 * (transactional outbox), so an email is never lost when SMTP is down and never sent for
 * a change that rolled back. EmailOutboxWorker sends it with retries.
 * The body can hold a temporary password, so it is cleared once the email is done with.
 */
@Entity
@Table(name = "app_email_outbox", indexes = {
        @Index(name = "ix_email_outbox_due", columnList = "status, next_attempt_at"),
        @Index(name = "ix_email_outbox_user", columnList = "user_id, kind")
})
@NoArgsConstructor
@Getter
@Setter
public class EmailOutbox extends AbstractEntity {
    /** Retry delays after attempt 1, 2, 3, 4; the attempt after the last delay is the final one. */
    static final List<Duration> BACKOFF = List.of(Duration.ofMinutes(1), Duration.ofMinutes(5),
            Duration.ofMinutes(15), Duration.ofHours(1));
    static final int MAX_ATTEMPTS = BACKOFF.size() + 1;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private EmailKind kind;

    /** The user the email is about (invitee, password owner); null for admin notifications. */
    @Column(name = "user_id")
    private UUID userId;

    /** Comma separated. */
    @Column(nullable = false, columnDefinition = "text")
    private String recipients;

    @Column(nullable = false)
    private String subject;

    @Column(columnDefinition = "text")
    private String html;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private EmailStatus status = EmailStatus.PENDING;

    private int attempts;

    @Column(columnDefinition = "text")
    private String lastError;

    @Column(name = "next_attempt_at")
    private LocalDateTime nextAttemptAt;

    private LocalDateTime sentAt;

    public EmailOutbox(EmailKind kind, UUID userId, List<String> recipients, String subject, String html) {
        this.kind = kind;
        this.userId = userId;
        this.recipients = String.join(",", recipients);
        this.subject = subject;
        this.html = html;
        this.nextAttemptAt = LocalDateTime.now();
    }

    public String[] recipientArray() {
        return Arrays.stream(recipients.split(",")).map(String::trim).filter(s -> !s.isEmpty()).toArray(String[]::new);
    }

    void markSent(LocalDateTime now) {
        attempts++;
        status = EmailStatus.SENT;
        sentAt = now;
        lastError = null;
        html = null;
    }

    /** Schedules the next retry, or gives up (FAILED) after the last attempt. */
    void markAttemptFailed(String error, LocalDateTime now) {
        attempts++;
        lastError = error == null ? "Unknown error" : error.length() > 2000 ? error.substring(0, 2000) : error;
        if (attempts >= MAX_ATTEMPTS) {
            status = EmailStatus.FAILED;
            nextAttemptAt = null;
            html = null;
        } else {
            nextAttemptAt = now.plus(BACKOFF.get(attempts - 1));
        }
    }
}
