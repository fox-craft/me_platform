package com.foxcraft.meapi.kobo;

import com.foxcraft.meapi.auth.domain.Status;
import com.foxcraft.meapi.auth.domain.User;
import com.foxcraft.meapi.auth.provisioning.ProvisioningAction;
import com.foxcraft.meapi.corev2.model.CollectorStatus;
import com.foxcraft.meapi.corev2.model.FormCollector;
import com.foxcraft.meapi.corev2.model.ProjectForm;
import com.foxcraft.meapi.corev2.repository.FormCollectorRepository;
import com.foxcraft.meapi.messaging.AccountEmails;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

class KoboCollectorProvisionerTest {
    private final KoboClient kobo = mock(KoboClient.class);
    private final FormCollectorRepository repository = mock(FormCollectorRepository.class);
    private final KoboAccessSync accessSync = mock(KoboAccessSync.class);
    private final AccountEmails emails = mock(AccountEmails.class);
    private final KoboCollectorProvisioner provisioner = new KoboCollectorProvisioner(kobo, repository, accessSync, emails);

    @Test
    void userWithoutCollectorsCostsNoCallToKpi() {
        User user = user(Status.ACTIVE);
        when(repository.findByUserId(user.getId())).thenReturn(List.of());

        provisioner.handle(ProvisioningAction.INVITE, user);

        verifyNoInteractions(kobo);
    }

    @Test
    void usersFormBuilderAccessIsSyncedEvenWithoutCollectors() {
        User user = user(Status.ACTIVE);
        when(repository.findByUserId(user.getId())).thenReturn(List.of());

        provisioner.handle(ProvisioningAction.SYNC, user);

        verify(accessSync).sync(user);
    }

    @Test
    void newAssignmentGetsACollectorAndItsLinks() {
        User user = user(Status.ACTIVE);
        FormCollector collector = collector(user, CollectorStatus.PENDING, null);
        when(repository.findByUserId(user.getId())).thenReturn(List.of(collector));
        when(kobo.createCollector(anyString(), anyString())).thenReturn(new KoboForms.Collector("dc1",
                "Amaka", "aAsset", "http://kc.me.test/collector/tok", "http://ee.me.test/x/abc"));

        provisioner.handle(ProvisioningAction.SYNC, user);

        assertThat(collector.getStatus()).isEqualTo(CollectorStatus.ACTIVE);
        assertThat(collector.getKpiCollectorUid()).isEqualTo("dc1");
        assertThat(collector.getEnketoUrl()).isEqualTo("http://ee.me.test/x/abc");
        assertThat(collector.getCollectUrl()).isEqualTo("http://kc.me.test/collector/tok");
    }

    @Test
    void newAssignmentEmailsTheLinkToTheCollector() {
        User user = user(Status.ACTIVE);
        FormCollector collector = collector(user, CollectorStatus.PENDING, null);
        when(repository.findByUserId(user.getId())).thenReturn(List.of(collector));
        when(kobo.createCollector(anyString(), anyString())).thenReturn(new KoboForms.Collector("dc1",
                "Amaka", "aAsset", "http://kc.me.test/collector/tok", "http://ee.me.test/x/abc"));

        provisioner.handle(ProvisioningAction.SYNC, user);

        verify(emails).collectorLink(collector);
    }

    @Test
    void collectorsActiveBeforeEmailsExistedAreNotMailedOnResync() {
        User user = user(Status.ACTIVE);
        FormCollector collector = collector(user, CollectorStatus.ACTIVE, "dc1");
        collector.setEnketoUrl("http://ee.me.test/x/abc");
        when(repository.findByUserId(user.getId())).thenReturn(List.of(collector));
        when(kobo.collector("dc1")).thenReturn(new KoboForms.Collector("dc1", "Amaka", "aAsset",
                "http://kc.me.test/collector/tok", "http://ee.me.test/x/abc"));

        provisioner.handle(ProvisioningAction.SYNC, user);

        verify(emails, never()).collectorLink(collector);
    }

    @Test
    void collectorThatDoesNotReachItsFormIsReplaced() {
        User user = user(Status.ACTIVE);
        FormCollector collector = collector(user, CollectorStatus.ACTIVE, "dcStray");
        when(repository.findByUserId(user.getId())).thenReturn(List.of(collector));
        when(kobo.collector("dcStray")).thenReturn(new KoboForms.Collector("dcStray", "Amaka", null,
                "http://kc.me.test/collector/old", null));
        when(kobo.createCollector(anyString(), anyString())).thenReturn(new KoboForms.Collector("dc2",
                "Amaka", "aAsset", "http://kc.me.test/collector/new", "http://ee.me.test/x/new"));

        provisioner.handle(ProvisioningAction.SYNC, user);

        verify(kobo).deleteCollector("dcStray");
        assertThat(collector.getKpiCollectorUid()).isEqualTo("dc2");
        assertThat(collector.getEnketoUrl()).isEqualTo("http://ee.me.test/x/new");
    }

    @Test
    void revokedAssignmentIsRemovedFromKpiAndDeleted() {
        User user = user(Status.ACTIVE);
        FormCollector collector = collector(user, CollectorStatus.REVOKING, "dc1");
        when(repository.findByUserId(user.getId())).thenReturn(List.of(collector));

        provisioner.handle(ProvisioningAction.SYNC, user);

        verify(kobo).deleteCollector("dc1");
        verify(repository).delete(collector);
    }

    @Test
    void deactivatedUserLosesTheLinksButKeepsTheAssignment() {
        User user = user(Status.DEACTIVATED);
        FormCollector collector = collector(user, CollectorStatus.ACTIVE, "dc1");
        collector.setEnketoUrl("http://ee.me.test/x/abc");
        when(repository.findByUserId(user.getId())).thenReturn(List.of(collector));

        provisioner.handle(ProvisioningAction.SYNC, user);

        verify(kobo).deleteCollector("dc1");
        verify(repository, never()).delete(collector);
        assertThat(collector.getStatus()).isEqualTo(CollectorStatus.PENDING);
        assertThat(collector.getKpiCollectorUid()).isNull();
        assertThat(collector.getEnketoUrl()).isNull();
    }

    @Test
    void kpiFailureMarksTheAssignmentAndIsRetried() {
        User user = user(Status.ACTIVE);
        FormCollector collector = collector(user, CollectorStatus.PENDING, null);
        when(repository.findByUserId(user.getId())).thenReturn(List.of(collector));
        when(kobo.createCollector(anyString(), anyString()))
                .thenThrow(new KoboException(0, "The FormBuilder can't be reached", null));

        assertThatThrownBy(() -> provisioner.handle(ProvisioningAction.SYNC, user))
                .isInstanceOf(KoboException.class);
        assertThat(collector.getStatus()).isEqualTo(CollectorStatus.FAILED);
        assertThat(collector.getLastError()).contains("can't be reached");
    }

    @Test
    void collectorIsNamedAfterThePlatformUser() {
        User user = user(Status.ACTIVE);
        assertThat(KoboCollectorProvisioner.collectorName(user))
                .isEqualTo("Amaka Obi <amaka@example.org> · " + user.getId());
    }

    private static User user(Status status) {
        User user = User.builder().email("amaka@example.org").firstName("Amaka").lastName("Obi").status(status).build();
        user.setId(UUID.randomUUID());
        return user;
    }

    private static FormCollector collector(User user, CollectorStatus status, String kpiUid) {
        ProjectForm form = new ProjectForm();
        form.setAssetUid("aAsset");
        FormCollector collector = new FormCollector();
        collector.setForm(form);
        collector.setUser(user);
        collector.setStatus(status);
        collector.setKpiCollectorUid(kpiUid);
        return collector;
    }
}
