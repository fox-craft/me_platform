package com.foxcraft.meapi.auth.provisioning;

import com.foxcraft.meapi.auth.domain.AuthProvider;
import com.foxcraft.meapi.auth.domain.Role;
import com.foxcraft.meapi.auth.domain.Status;
import com.foxcraft.meapi.auth.domain.User;
import com.foxcraft.meapi.auth.repository.RoleRepository;
import com.foxcraft.meapi.auth.sso.KeycloakAdminClient;
import com.foxcraft.meapi.auth.sso.KeycloakAdminClient.IdentityProvider;
import com.foxcraft.meapi.config.AppConfig;
import com.foxcraft.meapi.messaging.AccountEmails;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.HashSet;
import java.util.List;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyCollection;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class KeycloakProvisionerTest {
    private final KeycloakAdminClient keycloak = mock(KeycloakAdminClient.class);
    private final RoleRepository roles = mock(RoleRepository.class);
    private final AccountEmails emails = mock(AccountEmails.class);
    private final AppConfig appConfig = new AppConfig();
    private final KeycloakProvisioner provisioner = new KeycloakProvisioner(keycloak, roles, appConfig, emails);

    private static final IdentityProvider ENTRA = new IdentityProvider("iita-entra", "Amilen Microsoft account",
            Set.of("iita.org"), Set.of("MEL_STAFF"));

    @BeforeEach
    void setUp() {
        appConfig.setFrontendUrl("http://app.me.test");
        when(keycloak.findUserByUsername(anyString())).thenReturn(Optional.empty());
        when(keycloak.createUser(any())).thenReturn("kc-1");
        when(roles.findAll()).thenReturn(List.of(role("MEL_STAFF"), role("RESEARCHER"), role("ADMIN")));
        when(keycloak.identityProviders()).thenReturn(List.of(ENTRA));
    }

    @Test
    void institutionUserIsInvitedToSignInWithTheirOrganisation() {
        User user = user("amaka@iita.org");

        provisioner.handle(ProvisioningAction.INVITE, user);

        verify(emails).ssoInvitation(user, "Amilen Microsoft account");
        verify(keycloak, never()).sendActionsEmail(anyString(), anyCollection(), anyString());
    }

    @Test
    void otherUserIsAskedToSetAPassword() {
        User user = user("partner@example.org");

        provisioner.handle(ProvisioningAction.INVITE, user);

        verify(keycloak).sendActionsEmail(eq("kc-1"), eq(List.of("UPDATE_PASSWORD")), eq("http://app.me.test/login"));
        verify(emails, never()).ssoInvitation(any(), anyString());
    }

    @Test
    void rolesTheInstitutionGrantsAreLeftToIt() {
        User user = user("amaka@iita.org");
        user.setRoles(new HashSet<>(Set.of(role("RESEARCHER"))));
        user.addIdentity(AuthProvider.KEYCLOAK, "kc-1", user.getEmail());
        when(keycloak.findUser("kc-1")).thenReturn(Optional.of(
                new KeycloakAdminClient.KeycloakUser("kc-1", user.getEmail(), user.getEmail(), "A", "O", true, null)));
        when(keycloak.linkedProviders("kc-1")).thenReturn(Set.of("iita-entra"));

        provisioner.handle(ProvisioningAction.SYNC, user);

        // MEL_STAFF comes from Entra: the platform neither adds nor removes it
        verify(keycloak).syncRealmRoles("kc-1", Set.of("RESEARCHER"), Set.of("RESEARCHER", "ADMIN"));
    }

    private static User user(String email) {
        User user = User.builder().email(email).firstName("Amaka").lastName("Obi").status(Status.PENDING_ACTIVATION)
                .roles(new HashSet<>()).build();
        user.setId(UUID.randomUUID());
        return user;
    }

    private static Role role(String name) {
        Role role = new Role();
        role.setName(name);
        return role;
    }
}
