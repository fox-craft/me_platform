package com.foxcraft.meapi.messaging.outbox;

import com.foxcraft.meapi.messaging.EmailTemplates;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;

import java.util.Collection;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.function.Function;
import java.util.stream.Collectors;

/**
 * Queues emails in the outbox. Call it inside the transaction making the change the email
 * reports: the email is stored atomically with the change and sent only after it commits.
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class EmailOutboxService {
    private final EmailOutboxRepository repository;
    private final EmailOutboxWorker worker;

    @Transactional
    public EmailOutbox enqueue(EmailKind kind, UUID userId, List<String> recipients, EmailTemplates.Email email) {
        List<String> to = recipients.stream().filter(r -> r != null && !r.isBlank()).map(String::trim).toList();
        if (to.isEmpty()) {
            log.warn("No recipients for {} email '{}'; not queued", kind, email.subject());
            return null;
        }
        EmailOutbox saved = repository.save(new EmailOutbox(kind, userId, to, email.subject(), email.html()));
        sendAfterCommit();
        return saved;
    }

    /** The latest email of a kind per user, e.g. to show admins which invitations failed. */
    @Transactional(readOnly = true)
    public Map<UUID, EmailOutbox> latestByUser(Collection<UUID> userIds, EmailKind kind) {
        if (userIds.isEmpty()) {
            return Map.of();
        }
        return repository.findLatestByUsers(userIds, kind.name()).stream()
                .collect(Collectors.toMap(EmailOutbox::getUserId, Function.identity()));
    }

    private void sendAfterCommit() {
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
