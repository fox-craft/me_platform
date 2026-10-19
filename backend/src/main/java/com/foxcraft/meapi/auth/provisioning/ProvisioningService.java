package com.foxcraft.meapi.auth.provisioning;

import com.foxcraft.meapi.auth.dto.response.ProvisioningStatusResponse;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;

import java.time.LocalDateTime;
import java.util.Collection;
import java.util.EnumSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

/**
 * Queues provisioning tasks (in the caller's transaction) and reports their state per user.
 * Every connected target is provisioned; a target's tasks run in the order they were queued.
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class ProvisioningService {
    private final ProvisioningTaskRepository repository;
    private final ProvisioningWorker worker;
    private final List<ProvisioningHandler> handlers;

    /** Queues the action for every connected system. */
    @Transactional
    public void enqueue(UUID userId, ProvisioningAction action) {
        handlers.stream().filter(ProvisioningHandler::enabled)
                .forEach(handler -> queue(userId, action, handler.target()));
        runAfterCommit();
    }

    /** Queues the action for one system (e.g. a user's data collectors changed: KOBO only). */
    @Transactional
    public void enqueue(UUID userId, ProvisioningAction action, ProvisioningTarget target) {
        if (handlers.stream().anyMatch(h -> h.target() == target && h.enabled())) {
            queue(userId, action, target);
            runAfterCommit();
        }
    }

    private void queue(UUID userId, ProvisioningAction action, ProvisioningTarget target) {
        // a SYNC reads the user when it runs, so one waiting SYNC covers any number of changes
        if (action == ProvisioningAction.SYNC && repository.existsByUserIdAndTargetAndActionAndStatus(
                userId, target, action, ProvisioningStatus.PENDING)) {
            return;
        }
        repository.save(new ProvisioningTask(userId, target, action));
    }

    /** Whether the user still has provisioning work that isn't done (waiting, retrying or failed). */
    @Transactional(readOnly = true)
    public boolean hasOpenTasks(UUID userId) {
        return repository.existsByUserIdAndStatusIn(userId, EnumSet.of(ProvisioningStatus.PENDING,
                ProvisioningStatus.FAILED));
    }

    /** Each user's provisioning state per target, for the users list. */
    @Transactional(readOnly = true)
    public Map<UUID, ProvisioningStatusResponse> statusByUser(Collection<UUID> userIds) {
        if (userIds.isEmpty()) {
            return Map.of();
        }
        Map<UUID, List<ProvisioningTask>> byUser = new LinkedHashMap<>();
        repository.findByUserIdInOrderByIdAsc(userIds)
                .forEach(task -> byUser.computeIfAbsent(task.getUserId(), id -> new java.util.ArrayList<>()).add(task));
        Map<UUID, ProvisioningStatusResponse> result = new LinkedHashMap<>();
        byUser.forEach((userId, tasks) -> result.put(userId, ProvisioningStatusResponse.from(tasks)));
        return result;
    }

    /** Runs the user's unfinished tasks again now (after an admin fixed the cause, say). */
    @Transactional
    public int retry(UUID userId) {
        LocalDateTime now = LocalDateTime.now();
        List<ProvisioningTask> open = repository.findByUserIdAndStatusNot(userId, ProvisioningStatus.DONE);
        open.forEach(task -> task.retryNow(now));
        repository.saveAll(open);
        if (!open.isEmpty()) {
            runAfterCommit();
        }
        return open.size();
    }

    static final Set<ProvisioningStatus> OPEN = EnumSet.of(ProvisioningStatus.PENDING, ProvisioningStatus.FAILED);

    private void runAfterCommit() {
        if (TransactionSynchronizationManager.isSynchronizationActive()) {
            TransactionSynchronizationManager.registerSynchronization(new TransactionSynchronization() {
                @Override
                public void afterCommit() {
                    worker.kick();
                }
            });
        } else {
            worker.kick();
        }
    }
}
