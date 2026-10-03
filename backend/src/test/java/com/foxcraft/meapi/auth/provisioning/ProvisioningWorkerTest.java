package com.foxcraft.meapi.auth.provisioning;

import com.foxcraft.meapi.auth.domain.Status;
import com.foxcraft.meapi.auth.domain.User;
import com.foxcraft.meapi.auth.repository.UserRepository;
import com.foxcraft.meapi.auth.sso.KeycloakAdminException;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.transaction.support.TransactionCallback;
import org.springframework.transaction.support.TransactionTemplate;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class ProvisioningWorkerTest {
    private final ProvisioningTaskRepository repository = mock(ProvisioningTaskRepository.class);
    private final UserRepository users = mock(UserRepository.class);
    private final TransactionTemplate transactionTemplate = mock(TransactionTemplate.class);
    private final ProvisioningHandler keycloak = mock(ProvisioningHandler.class);
    private ProvisioningWorker worker;

    @BeforeEach
    @SuppressWarnings("unchecked")
    void setUp() {
        when(transactionTemplate.execute(any())).thenAnswer(
                inv -> ((TransactionCallback<Object>) inv.getArgument(0)).doInTransaction(null));
        when(keycloak.target()).thenReturn(ProvisioningTarget.KEYCLOAK);
        worker = new ProvisioningWorker(repository, users, transactionTemplate, List.of(keycloak));
    }

    @Test
    void invitedUserIsActivatedOnceEverySystemAcknowledged() {
        User user = user(Status.PENDING_ACTIVATION);
        ProvisioningTask task = task(user, ProvisioningAction.INVITE);
        when(repository.claimNextDue(any())).thenReturn(Optional.of(task), Optional.empty());
        when(repository.existsByUserIdAndStatusIn(eq(user.getId()), any())).thenReturn(false);

        assertThat(worker.processDue()).isEqualTo(1);

        verify(keycloak).handle(ProvisioningAction.INVITE, user);
        assertThat(task.getStatus()).isEqualTo(ProvisioningStatus.DONE);
        assertThat(user.getStatus()).isEqualTo(Status.ACTIVE);
    }

    @Test
    void userStaysPendingWhileAnotherTaskIsOpen() {
        User user = user(Status.PENDING_ACTIVATION);
        ProvisioningTask task = task(user, ProvisioningAction.INVITE);
        when(repository.claimNextDue(any())).thenReturn(Optional.of(task), Optional.empty());
        when(repository.existsByUserIdAndStatusIn(eq(user.getId()), any())).thenReturn(true);

        worker.processDue();

        assertThat(user.getStatus()).isEqualTo(Status.PENDING_ACTIVATION);
    }

    @Test
    void failureIsRetriedWithBackoffThenGivesUp() {
        User user = user(Status.PENDING_ACTIVATION);
        ProvisioningTask task = task(user, ProvisioningAction.INVITE);
        doThrow(new KeycloakAdminException(0, "Keycloak unreachable", null)).when(keycloak).handle(any(), any());
        when(repository.claimNextDue(any())).thenReturn(Optional.of(task), Optional.empty());
        when(repository.existsByUserIdAndStatusIn(eq(user.getId()), any())).thenReturn(true);

        worker.processDue();

        assertThat(task.getStatus()).isEqualTo(ProvisioningStatus.PENDING);
        assertThat(task.getAttempts()).isEqualTo(1);
        assertThat(task.getLastError()).contains("Keycloak unreachable");
        assertThat(task.getNextAttemptAt()).isAfter(LocalDateTime.now());
        assertThat(user.getStatus()).isEqualTo(Status.PENDING_ACTIVATION);

        for (int i = 1; i < ProvisioningTask.MAX_ATTEMPTS; i++) {
            task.markAttemptFailed("still down", LocalDateTime.now());
        }
        assertThat(task.getStatus()).isEqualTo(ProvisioningStatus.FAILED);
        assertThat(task.getNextAttemptAt()).isNull();

        task.retryNow(LocalDateTime.now());
        assertThat(task.getStatus()).isEqualTo(ProvisioningStatus.PENDING);
    }

    private static User user(Status status) {
        User user = User.builder().email("amaka@iita.org").firstName("Amaka").lastName("Obi").status(status).build();
        user.setId(UUID.randomUUID());
        return user;
    }

    private ProvisioningTask task(User user, ProvisioningAction action) {
        when(users.findById(user.getId())).thenReturn(Optional.of(user));
        return new ProvisioningTask(user.getId(), ProvisioningTarget.KEYCLOAK, action);
    }
}
