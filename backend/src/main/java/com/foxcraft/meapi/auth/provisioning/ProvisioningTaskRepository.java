package com.foxcraft.meapi.auth.provisioning;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

import java.time.LocalDateTime;
import java.util.Collection;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

public interface ProvisioningTaskRepository extends JpaRepository<ProvisioningTask, UUID> {

    /**
     * Locks the next due task for this transaction. SKIP LOCKED lets the scheduled poll and
     * post-commit runs (or several API instances) work at once without running a task twice.
     */
    @Query(value = """
            SELECT * FROM app_provisioning_task
            WHERE status = 'PENDING' AND next_attempt_at <= :now AND deleted_date IS NULL
            ORDER BY next_attempt_at, id
            LIMIT 1
            FOR UPDATE SKIP LOCKED""", nativeQuery = true)
    Optional<ProvisioningTask> claimNextDue(LocalDateTime now);

    boolean existsByUserIdAndTargetAndActionAndStatus(UUID userId, ProvisioningTarget target,
            ProvisioningAction action, ProvisioningStatus status);

    boolean existsByUserIdAndStatusIn(UUID userId, Collection<ProvisioningStatus> statuses);

    List<ProvisioningTask> findByUserIdInOrderByIdAsc(Collection<UUID> userIds);

    List<ProvisioningTask> findByUserIdAndStatusNot(UUID userId, ProvisioningStatus status);
}
