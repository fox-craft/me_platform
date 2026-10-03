package com.foxcraft.meapi.auth.provisioning;

import com.foxcraft.meapi.auth.domain.Status;
import com.foxcraft.meapi.auth.domain.User;
import com.foxcraft.meapi.auth.repository.UserRepository;
import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Async;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionTemplate;

import java.time.LocalDateTime;
import java.util.EnumMap;
import java.util.List;
import java.util.Map;

/**
 * Runs provisioning tasks: right after the enqueuing transaction commits ({@link #kick()}) and
 * on a schedule for retries and anything a restart interrupted. Each task is claimed, run and
 * marked in its own short transaction, so a slow or failing system only holds up that task.
 * A PENDING_ACTIVATION user becomes ACTIVE once all their tasks are done.
 */
@Slf4j
@Component
public class ProvisioningWorker {
    static final int BATCH = 20;

    private final ProvisioningTaskRepository repository;
    private final UserRepository userRepository;
    private final TransactionTemplate transactionTemplate;
    private final Map<ProvisioningTarget, ProvisioningHandler> handlers = new EnumMap<>(ProvisioningTarget.class);

    public ProvisioningWorker(ProvisioningTaskRepository repository, UserRepository userRepository,
            TransactionTemplate transactionTemplate, List<ProvisioningHandler> handlers) {
        this.repository = repository;
        this.userRepository = userRepository;
        this.transactionTemplate = transactionTemplate;
        handlers.forEach(h -> this.handlers.put(h.target(), h));
    }

    /** Runs what is due now, off the request thread. */
    @Async
    public void kick() {
        processDue();
    }

    @Scheduled(fixedDelayString = "${app.provisioning.poll-interval:PT30S}",
            initialDelayString = "${app.provisioning.poll-interval:PT30S}")
    public void poll() {
        processDue();
    }

    /** Runs up to BATCH due tasks; returns how many were attempted. */
    public int processDue() {
        int attempted = 0;
        while (attempted < BATCH && Boolean.TRUE.equals(transactionTemplate.execute(status -> runNext()))) {
            attempted++;
        }
        return attempted;
    }

    private boolean runNext() {
        LocalDateTime now = LocalDateTime.now();
        ProvisioningTask task = repository.claimNextDue(now).orElse(null);
        if (task == null) {
            return false;
        }
        User user = userRepository.findById(task.getUserId()).orElse(null);
        if (user == null) {
            task.markAttemptFailed("The user no longer exists", now);
            task.setStatus(ProvisioningStatus.FAILED);
            repository.save(task);
            return true;
        }
        ProvisioningHandler handler = handlers.get(task.getTarget());
        try {
            if (handler == null) {
                throw new IllegalStateException("No provisioning handler for " + task.getTarget());
            }
            handler.handle(task.getAction(), user);
            task.markDone(now);
            log.info("Provisioned {} in {} ({})", user.getEmail(), task.getTarget(), task.getAction());
        } catch (RuntimeException e) {
            task.markAttemptFailed(rootMessage(e), now);
            if (task.getStatus() == ProvisioningStatus.FAILED) {
                log.error("Gave up provisioning {} in {} ({}) after {} attempts: {}", user.getEmail(),
                        task.getTarget(), task.getAction(), task.getAttempts(), task.getLastError());
            } else {
                log.warn("Provisioning {} in {} ({}) failed (attempt {}), retrying at {}: {}", user.getEmail(),
                        task.getTarget(), task.getAction(), task.getAttempts(), task.getNextAttemptAt(),
                        task.getLastError());
            }
        }
        repository.saveAndFlush(task);
        if (user.getStatus() == Status.PENDING_ACTIVATION
                && !repository.existsByUserIdAndStatusIn(user.getId(), ProvisioningService.OPEN)) {
            user.activate();
            log.info("All systems acknowledged {}; account is active", user.getEmail());
        }
        userRepository.save(user);
        return true;
    }

    private static String rootMessage(Throwable e) {
        Throwable root = e;
        while (root.getCause() != null && root.getCause() != root) {
            root = root.getCause();
        }
        String message = root.getMessage() != null ? root.getMessage() : root.getClass().getSimpleName();
        return root == e ? message : e.getMessage() + " (" + root.getClass().getSimpleName() + ": " + message + ")";
    }
}
