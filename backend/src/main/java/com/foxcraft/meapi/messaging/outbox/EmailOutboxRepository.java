package com.foxcraft.meapi.messaging.outbox;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

import java.time.LocalDateTime;
import java.util.Collection;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

public interface EmailOutboxRepository extends JpaRepository<EmailOutbox, UUID> {

    /**
     * Locks the next due email for this transaction. SKIP LOCKED lets the scheduled poll
     * and post-commit sends (or several instances) run at once without sending twice.
     */
    @Query(value = """
            SELECT * FROM app_email_outbox
            WHERE status = 'PENDING' AND next_attempt_at <= :now AND deleted_date IS NULL
            ORDER BY next_attempt_at, id
            LIMIT 1
            FOR UPDATE SKIP LOCKED""", nativeQuery = true)
    Optional<EmailOutbox> claimNextDue(LocalDateTime now);

    /** The latest email of a kind for each user (ids are UUIDv7, so the greatest is the newest). */
    @Query(value = """
            SELECT DISTINCT ON (user_id) * FROM app_email_outbox
            WHERE user_id IN (:userIds) AND kind = :kind AND deleted_date IS NULL
            ORDER BY user_id, id DESC""", nativeQuery = true)
    List<EmailOutbox> findLatestByUsers(Collection<UUID> userIds, String kind);
}
