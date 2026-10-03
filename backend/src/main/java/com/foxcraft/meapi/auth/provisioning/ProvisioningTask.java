package com.foxcraft.meapi.auth.provisioning;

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
import java.util.List;
import java.util.UUID;

/**
 * One step of setting a user up in another system (Keycloak), written in the same transaction
 * as the user change it follows (transactional outbox), so a change is never lost when the
 * system is down and never pushed when the change rolled back. ProvisioningWorker runs it
 * after commit and retries it with backoff until the system acknowledges it.
 */
@Entity
@Table(name = "app_provisioning_task", indexes = {
        @Index(name = "ix_provisioning_task_due", columnList = "status, next_attempt_at"),
        @Index(name = "ix_provisioning_task_user", columnList = "user_id, target")
})
@NoArgsConstructor
@Getter
@Setter
public class ProvisioningTask extends AbstractEntity {
    /** Retry delays after attempt 1, 2, …; the last one repeats until MAX_ATTEMPTS (about a day). */
    static final List<Duration> BACKOFF = List.of(Duration.ofSeconds(30), Duration.ofMinutes(1),
            Duration.ofMinutes(5), Duration.ofMinutes(15), Duration.ofHours(1));
    static final int MAX_ATTEMPTS = 28;

    @Column(name = "user_id", nullable = false)
    private UUID userId;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private ProvisioningTarget target;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private ProvisioningAction action;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private ProvisioningStatus status = ProvisioningStatus.PENDING;

    private int attempts;

    @Column(columnDefinition = "text")
    private String lastError;

    @Column(name = "next_attempt_at")
    private LocalDateTime nextAttemptAt;

    private LocalDateTime completedAt;

    public ProvisioningTask(UUID userId, ProvisioningTarget target, ProvisioningAction action) {
        this.userId = userId;
        this.target = target;
        this.action = action;
        this.nextAttemptAt = LocalDateTime.now();
    }

    void markDone(LocalDateTime now) {
        attempts++;
        status = ProvisioningStatus.DONE;
        completedAt = now;
        nextAttemptAt = null;
        lastError = null;
    }

    /** Schedules the next retry, or gives up (FAILED) after the last attempt. */
    void markAttemptFailed(String error, LocalDateTime now) {
        attempts++;
        lastError = error == null ? "Unknown error" : error.length() > 2000 ? error.substring(0, 2000) : error;
        if (attempts >= MAX_ATTEMPTS) {
            status = ProvisioningStatus.FAILED;
            nextAttemptAt = null;
        } else {
            nextAttemptAt = now.plus(BACKOFF.get(Math.min(attempts, BACKOFF.size()) - 1));
        }
    }

    /** An admin asked to try again (a FAILED task, or one waiting for its next retry). */
    void retryNow(LocalDateTime now) {
        status = ProvisioningStatus.PENDING;
        nextAttemptAt = now;
    }
}
