package com.foxcraft.meapi.auth.sso;

import com.foxcraft.meapi.auth.domain.AppEntity;
import com.foxcraft.meapi.auth.domain.AuthProvider;
import com.foxcraft.meapi.auth.domain.Permission;
import com.foxcraft.meapi.auth.domain.Role;
import com.foxcraft.meapi.auth.domain.Status;
import com.foxcraft.meapi.auth.domain.User;
import com.foxcraft.meapi.auth.domain.UserPrincipal;
import com.foxcraft.meapi.auth.exception.AccountAccessException;
import com.foxcraft.meapi.auth.repository.AppEntityRepository;
import com.foxcraft.meapi.auth.repository.RoleRepository;
import com.foxcraft.meapi.auth.repository.UserRepository;
import com.foxcraft.meapi.messaging.AccountEmails;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.transaction.support.TransactionCallback;
import org.springframework.transaction.support.TransactionTemplate;

import java.time.Instant;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyList;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class SignInServiceTest {
    private static final String SUB = "0b7c2c9e-1111-4c1e-9a55-3f1f7f1a0001";

    private final UserRepository users = mock(UserRepository.class);
    private final RoleRepository roles = mock(RoleRepository.class);
    private final AppEntityRepository entities = mock(AppEntityRepository.class);
    private final AccountEmails emails = mock(AccountEmails.class);
    private final TransactionTemplate tx = mock(TransactionTemplate.class);
    private final SignInService signIn = new SignInService(users, roles, entities, emails, tx);

    @BeforeEach
    @SuppressWarnings("unchecked")
    void runTransactionsInline() {
        when(tx.execute(any())).thenAnswer(inv -> ((TransactionCallback<Object>) inv.getArgument(0)).doInTransaction(null));
        when(users.findByIdentity(any(), anyString())).thenReturn(Optional.empty());
        when(users.findUserByEmail(anyString())).thenReturn(Optional.empty());
        when(users.save(any())).thenAnswer(inv -> inv.getArgument(0));
        when(roles.findRolesByNames(anyList())).thenReturn(Set.of());
    }

    @Test
    void linkedUserGetsTheirStoredAccess() {
        User user = user(Status.ACTIVE, role("PROGRAM_LEADER", "dashboard:view"));
        when(users.findByIdentity(AuthProvider.KEYCLOAK, SUB)).thenReturn(Optional.of(user));

        UserPrincipal principal = signIn.principal(jwt(Map.of()));

        assertThat(principal.getId()).isEqualTo(user.getId());
        assertThat(principal.getRoleNames()).containsExactly("PROGRAM_LEADER");
        assertThat(principal.getPermissions()).contains("dashboard:view");
    }

    @Test
    void existingUserIsLinkedByVerifiedEmail() {
        User user = user(Status.ACTIVE);
        when(users.findUserByEmail("amaka@iita.org")).thenReturn(Optional.of(user));

        signIn.principal(jwt(Map.of("email_verified", true)));

        assertThat(user.identity(AuthProvider.KEYCLOAK)).hasValueSatisfying(i -> assertThat(i.getSubject()).isEqualTo(SUB));
    }

    @Test
    void unverifiedEmailIsNotLinked() {
        User user = user(Status.ACTIVE);
        when(users.findUserByEmail("amaka@iita.org")).thenReturn(Optional.of(user));

        assertThatThrownBy(() -> signIn.principal(jwt(Map.of("email_verified", false))))
                .isInstanceOf(SignInRefusedException.class);
        assertThat(user.hasProvider(AuthProvider.KEYCLOAK)).isFalse();
    }

    @Test
    void unknownUserBecomesAnAccessRequestAndIsRefused() {
        assertThatThrownBy(() -> signIn.principal(jwt(Map.of("email_verified", true))))
                .isInstanceOfSatisfying(SignInRefusedException.class,
                        e -> assertThat(e.getCode()).isEqualTo(AccountAccessException.NOT_PROVISIONED));

        ArgumentCaptor<User> saved = ArgumentCaptor.forClass(User.class);
        verify(users).save(saved.capture());
        assertThat(saved.getValue().getStatus()).isEqualTo(Status.ACCESS_REQUEST);
        assertThat(saved.getValue().identity(AuthProvider.KEYCLOAK)).isPresent();
        verify(emails).accessRequest(any(), any(), any());
    }

    @Test
    void unknownUserWithPlatformRolesAndTenantIsCreated() {
        AppEntity tenant = new AppEntity();
        tenant.setId(UUID.randomUUID());
        when(entities.findById(tenant.getId())).thenReturn(Optional.of(tenant));
        // the lookup ignores names that aren't platform roles (offline_access)
        when(roles.findRolesByNames(anyList())).thenReturn(Set.of(role("MEL_STAFF", "kpis:view")));

        UserPrincipal principal = signIn.principal(jwt(Map.of("email_verified", true,
                "roles", List.of("MEL_STAFF", "offline_access"), "tenant_id", tenant.getId().toString())));

        assertThat(principal.getEntityId()).isEqualTo(tenant.getId());
        assertThat(principal.getRoleNames()).containsExactly("MEL_STAFF");
        verify(emails, never()).accessRequest(any(), any(), any());
    }

    @Test
    void tokenRolesAddToStoredRoles() {
        User user = user(Status.ACTIVE, role("RESEARCHER", "dashboard:view"));
        when(users.findByIdentity(AuthProvider.KEYCLOAK, SUB)).thenReturn(Optional.of(user));
        when(roles.findRolesByNames(List.of("MEL_STAFF"))).thenReturn(Set.of(role("MEL_STAFF", "kpis:edit")));

        UserPrincipal principal = signIn.principal(jwt(Map.of("roles", List.of("MEL_STAFF"))));

        assertThat(principal.getRoleNames()).containsExactlyInAnyOrder("RESEARCHER", "MEL_STAFF");
        assertThat(principal.getPermissions()).contains("dashboard:view", "kpis:edit");
        assertThat(user.getRoles()).extracting(Role::getName).containsExactly("RESEARCHER"); // not stored
    }

    @Test
    void deactivatedUserIsRefused() {
        when(users.findByIdentity(AuthProvider.KEYCLOAK, SUB)).thenReturn(Optional.of(user(Status.DEACTIVATED)));

        assertThatThrownBy(() -> signIn.principal(jwt(Map.of())))
                .isInstanceOfSatisfying(SignInRefusedException.class,
                        e -> assertThat(e.getCode()).isEqualTo(AccountAccessException.DEACTIVATED));
    }

    @Test
    void invitedUserIsActivatedByTheirFirstSignIn() {
        User user = user(Status.PENDING_ACTIVATION);
        when(users.findByIdentity(AuthProvider.KEYCLOAK, SUB)).thenReturn(Optional.of(user));

        signIn.principal(jwt(Map.of("auth_time", Instant.parse("2026-10-01T08:00:00Z"))));

        assertThat(user.getStatus()).isEqualTo(Status.ACTIVE);
        assertThat(user.getLastLogin()).isNotNull();
    }

    private static Jwt jwt(Map<String, Object> claims) {
        Jwt.Builder builder = Jwt.withTokenValue("token").header("alg", "RS256").subject(SUB)
                .claim("email", "amaka@iita.org").claim("given_name", "Amaka").claim("family_name", "Obi");
        claims.forEach(builder::claim);
        return builder.build();
    }

    private static User user(Status status, Role... roles) {
        User user = User.builder().email("amaka@iita.org").firstName("Amaka").lastName("Obi").status(status)
                .roles(new HashSet<>(Set.of(roles))).build();
        user.setId(UUID.randomUUID());
        return user;
    }

    private static Role role(String name, String permission) {
        Role role = new Role();
        role.setId(UUID.randomUUID());
        role.setName(name);
        role.setPermissions(Set.of(Permission.builder().code(permission).build()));
        return role;
    }
}
