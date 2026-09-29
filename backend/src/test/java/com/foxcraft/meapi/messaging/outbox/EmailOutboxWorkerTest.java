package com.foxcraft.meapi.messaging.outbox;

import com.foxcraft.meapi.messaging.MailService;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.mail.MailSendException;
import org.springframework.transaction.support.TransactionCallback;
import org.springframework.transaction.support.TransactionTemplate;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class EmailOutboxWorkerTest {
    private final EmailOutboxRepository repository = mock(EmailOutboxRepository.class);
    private final MailService mailService = mock(MailService.class);
    private final TransactionTemplate transactionTemplate = mock(TransactionTemplate.class);
    private final EmailOutboxWorker worker = new EmailOutboxWorker(repository, mailService, transactionTemplate);

    @BeforeEach
    @SuppressWarnings("unchecked")
    void setUp() {
        when(transactionTemplate.execute(any())).thenAnswer(
                inv -> ((TransactionCallback<Object>) inv.getArgument(0)).doInTransaction(null));
    }

    @Test
    void sentEmailIsMarkedSentAndItsBodyCleared() {
        EmailOutbox email = email();
        when(repository.claimNextDue(any())).thenReturn(Optional.of(email), Optional.empty());

        assertThat(worker.processDue()).isEqualTo(1);

        verify(mailService).send(new String[] { "a@iita.org", "b@iita.org" }, "Subject", "<p>temp password</p>");
        assertThat(email.getStatus()).isEqualTo(EmailStatus.SENT);
        assertThat(email.getSentAt()).isNotNull();
        assertThat(email.getHtml()).isNull();
        verify(repository).save(email);
    }

    @Test
    void failedSendIsRetriedLaterWithBackoff() {
        EmailOutbox email = email();
        when(repository.claimNextDue(any())).thenReturn(Optional.of(email), Optional.empty());
        doThrow(new MailSendException("smtp down", new RuntimeException("[EOF]")))
                .when(mailService).send(any(), any(), any());

        LocalDateTime before = LocalDateTime.now();
        worker.processDue();

        assertThat(email.getStatus()).isEqualTo(EmailStatus.PENDING);
        assertThat(email.getAttempts()).isEqualTo(1);
        assertThat(email.getLastError()).contains("[EOF]");
        assertThat(email.getNextAttemptAt()).isAfterOrEqualTo(before.plusMinutes(1));
        assertThat(email.getHtml()).isNotNull(); // kept for the retry
    }

    @Test
    void givesUpAfterTheLastAttempt() {
        EmailOutbox email = email();
        for (int i = 1; i < EmailOutbox.MAX_ATTEMPTS; i++) {
            email.markAttemptFailed("down", LocalDateTime.now());
        }
        assertThat(email.getStatus()).isEqualTo(EmailStatus.PENDING);

        email.markAttemptFailed("still down", LocalDateTime.now());

        assertThat(email.getStatus()).isEqualTo(EmailStatus.FAILED);
        assertThat(email.getNextAttemptAt()).isNull();
        assertThat(email.getHtml()).isNull();
    }

    @Test
    void stopsWhenNothingIsDue() {
        when(repository.claimNextDue(any())).thenReturn(Optional.empty());
        assertThat(worker.processDue()).isZero();
    }

    private static EmailOutbox email() {
        return new EmailOutbox(EmailKind.INVITATION, null, List.of("a@iita.org", "b@iita.org"), "Subject",
                "<p>temp password</p>");
    }
}
