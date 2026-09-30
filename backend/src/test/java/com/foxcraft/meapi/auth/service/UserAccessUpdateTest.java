package com.foxcraft.meapi.auth.service;

import com.foxcraft.meapi.auth.access.AccessPolicy;
import com.foxcraft.meapi.auth.access.AccessService;
import com.foxcraft.meapi.auth.access.EffectiveAccess;
import com.foxcraft.meapi.auth.access.ScopeResolver;
import com.foxcraft.meapi.auth.domain.DataScope;
import com.foxcraft.meapi.auth.domain.Permission;
import com.foxcraft.meapi.auth.domain.Role;
import com.foxcraft.meapi.auth.domain.User;
import com.foxcraft.meapi.auth.domain.UserPrincipal;
import com.foxcraft.meapi.auth.dto.request.UserAccessRequest;
import com.foxcraft.meapi.auth.mapper.UserMapper;
import com.foxcraft.meapi.auth.repository.PermissionRepository;
import com.foxcraft.meapi.auth.repository.RoleRepository;
import com.foxcraft.meapi.auth.repository.UserRepository;
import com.foxcraft.meapi.messaging.AccountEmails;
import com.foxcraft.meapi.messaging.outbox.EmailOutboxService;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;

import java.util.List;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class UserAccessUpdateTest {
    private final UserRepository repository = mock(UserRepository.class);
    private final PermissionRepository permissions = mock(PermissionRepository.class);
    private final CurrentUserService currentUser = mock(CurrentUserService.class);
    private final ScopeResolver resolver = mock(ScopeResolver.class);
    private final AccessService access = new AccessService(currentUser, resolver);
    private final UserService users = new UserService(repository, mock(BCryptPasswordEncoder.class),
            mock(RoleRepository.class), permissions, mock(UserMapper.class), mock(EntityService.class), access,
            mock(AccountEmails.class), mock(EmailOutboxService.class));

    @Test
    void omittingRolesCannotRestoreAPermissionTheCallerDoesNotHold() {
        Permission manageRoles = Permission.builder().code("roles:manage").build();
        User user = target(DataScope.TENANT);
        user.setRevokedPermissions(Set.of(manageRoles));
        caller(Set.of("users:manage"));

        assertThatThrownBy(() -> users.setAccess(user.getId(), request(Set.of(), null)))
                .isInstanceOf(AccessDeniedException.class);
        assertThat(user.getRevokedPermissions()).containsExactly(manageRoles);
        verify(repository, never()).save(any());
    }

    @Test
    void retainingRevocationsAllowsAnOtherwiseAuthorizedUpdate() {
        Permission manageRoles = Permission.builder().code("roles:manage").build();
        User user = target(DataScope.TENANT);
        user.setRevokedPermissions(Set.of(manageRoles));
        caller(Set.of("users:manage"));
        when(permissions.findByCodeIn(Set.of("roles:manage"))).thenReturn(List.of(manageRoles));

        users.setAccess(user.getId(), request(Set.of("roles:manage"), null));

        assertThat(EffectiveAccess.permissions(user)).containsExactly("users:manage");
        verify(repository).save(user);
    }

    @Test
    void clearingScopeOverrideCannotRestoreGlobalScope() {
        User user = target(DataScope.GLOBAL);
        user.setDataScope(DataScope.TENANT);
        caller(Set.of("users:manage", "roles:manage"));

        assertThatThrownBy(() -> users.setAccess(user.getId(), request(Set.of(), null)))
                .isInstanceOf(AccessDeniedException.class);
        assertThat(user.getDataScope()).isEqualTo(DataScope.TENANT);
        verify(repository, never()).save(any());
    }

    @Test
    void callerHoldingTheRestoredPermissionCanRemoveARevocation() {
        User user = target(DataScope.TENANT);
        user.setRevokedPermissions(Set.of(Permission.builder().code("roles:manage").build()));
        caller(Set.of("users:manage", "roles:manage"));

        users.setAccess(user.getId(), request(Set.of(), null));

        assertThat(EffectiveAccess.permissions(user)).contains("roles:manage");
        verify(repository).save(user);
    }

    @Test
    void clearingScopeOverrideCannotRestoreTenantScopeForAProjectScopedCaller() {
        User user = target(DataScope.TENANT);
        user.setDataScope(DataScope.PROJECT);
        caller(Set.of("users:manage", "roles:manage"), new AccessPolicy(DataScope.PROJECT, false, false, false));

        assertThatThrownBy(() -> users.setAccess(user.getId(), request(Set.of(), null)))
                .isInstanceOf(AccessDeniedException.class);
        assertThat(user.getDataScope()).isEqualTo(DataScope.PROJECT);
        verify(repository, never()).save(any());
    }

    @ParameterizedTest
    @ValueSource(strings = { "published", "donor", "aggregate" })
    void clearingPrivacyOverridesCannotExceedTheCallersPolicy(String restriction) {
        User user = target(DataScope.TENANT);
        user.setPublishedOnly(restriction.equals("published"));
        user.setDonorKpisOnly(restriction.equals("donor"));
        user.setAggregatesOnly(restriction.equals("aggregate"));
        caller(Set.of("users:manage", "roles:manage"), EffectiveAccess.policy(user));

        assertThatThrownBy(() -> users.setAccess(user.getId(), request(Set.of(), null)))
                .isInstanceOf(AccessDeniedException.class);
        verify(repository, never()).save(any());
    }

    private User target(DataScope roleScope) {
        Role role = Role.builder().name("ADMIN").dataScope(roleScope).permissions(Set.of(
                Permission.builder().code("users:manage").build(),
                Permission.builder().code("roles:manage").build())).build();
        User user = new User();
        user.setId(UUID.randomUUID());
        user.setRoles(Set.of(role));
        when(repository.findById(user.getId())).thenReturn(Optional.of(user));
        when(repository.save(user)).thenReturn(user);
        return user;
    }

    private void caller(Set<String> codes) {
        caller(codes, new AccessPolicy(DataScope.TENANT, false, false, false));
    }

    private void caller(Set<String> codes, AccessPolicy policy) {
        UUID root = UUID.randomUUID();
        when(resolver.isRoot(root)).thenReturn(true);
        when(currentUser.getUserPrincipal()).thenReturn(UserPrincipal.builder().email("admin@iita.org")
                .entityId(root).permissions(codes).policy(policy)
                .programIds(Set.of()).projectIds(Set.of()).build());
    }

    private static UserAccessRequest request(Set<String> revoked, DataScope scope) {
        return new UserAccessRequest(null, Set.of(), revoked, scope, null, null, null, Set.of(), Set.of());
    }
}
