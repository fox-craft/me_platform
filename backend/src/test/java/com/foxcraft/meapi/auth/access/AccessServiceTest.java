package com.foxcraft.meapi.auth.access;

import com.foxcraft.meapi.auth.domain.DataScope;
import com.foxcraft.meapi.auth.domain.UserPrincipal;
import com.foxcraft.meapi.auth.service.CurrentUserService;
import com.foxcraft.meapi.lib.AuditableEntity;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.security.access.AccessDeniedException;

import java.util.List;
import java.util.Set;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.anyBoolean;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class AccessServiceTest {
    private static final UUID IITA = UUID.randomUUID();
    private static final UUID PARTNER = UUID.randomUUID();
    private static final UUID PROGRAM_A = UUID.randomUUID();
    private static final UUID PROGRAM_B = UUID.randomUUID();
    private static final UUID PROJECT_A1 = UUID.randomUUID();
    private static final UUID PROJECT_A2 = UUID.randomUUID();
    private static final UUID PROJECT_B1 = UUID.randomUUID();

    private final CurrentUserService currentUser = mock(CurrentUserService.class);
    private final ScopeResolver resolver = mock(ScopeResolver.class);
    private final AccessService access = new AccessService(currentUser, resolver);

    @BeforeEach
    void tenants() {
        when(resolver.isRoot(IITA)).thenReturn(true);
        when(resolver.isRoot(PARTNER)).thenReturn(false);
        when(resolver.subtree(PARTNER)).thenReturn(Set.of(PARTNER));
        // the partner is linked to project A1 only and owns no programs
        when(resolver.tenantProjects(eq(Set.of(PARTNER)), anyBoolean())).thenReturn(Set.of(PROJECT_A1));
        when(resolver.tenantPrograms(eq(Set.of(PARTNER)), anyBoolean())).thenReturn(Set.of());
        when(resolver.programsOfProjects(Set.of(PROJECT_A1))).thenReturn(Set.of(PROGRAM_A));
        when(resolver.projectsOfPrograms(Set.of(PROGRAM_A))).thenReturn(Set.of(PROJECT_A1, PROJECT_A2));
        when(resolver.programsOfProjects(Set.of(PROJECT_B1))).thenReturn(Set.of(PROGRAM_B));
        when(resolver.programsOfProjects(Set.of())).thenReturn(Set.of());
    }

    @Test
    void noUserIsTheUnrestrictedSystem() {
        AccessScope scope = access.resolve(null);
        assertThat(scope.isSystem()).isTrue();
        assertThat(scope.unrestrictedRows()).isTrue();
        assertThat(scope.has("anything")).isTrue();
    }

    @Test
    void rootTenantUserSeesEverything() {
        AccessScope scope = access.resolve(principal(IITA, DataScope.TENANT, Set.of(), Set.of(), "outcomes:view"));
        assertThat(scope.unrestrictedRows()).isTrue();
        assertThat(scope.canSeeProject(PROJECT_B1)).isTrue();
        assertThat(scope.canSeeTenant(PARTNER)).isTrue();
    }

    @Test
    void partnerSeesOnlyLinkedProjectsAndNoProgramRows() {
        AccessScope scope = access.resolve(principal(PARTNER, DataScope.TENANT, Set.of(), Set.of(), "outcomes:view"));
        assertThat(scope.canSeeProject(PROJECT_A1)).isTrue();
        assertThat(scope.canSeeProject(PROJECT_A2)).isFalse();
        assertThat(scope.canSeeRow(PROGRAM_A, null)).isFalse();
        assertThat(scope.canSeeProgram(PROGRAM_A)).isTrue(); // metadata of the linked project's program
        assertThat(scope.canSeeTenant(IITA)).isFalse();
    }

    @Test
    void programLeaderSeesTheirProgramsProjects() {
        AccessScope scope = access.resolve(principal(IITA, DataScope.PROGRAM, Set.of(PROGRAM_A), Set.of(),
                "outcomes:validate"));
        assertThat(scope.canSeeRow(PROGRAM_A, PROJECT_A2)).isTrue();
        assertThat(scope.canSeeRow(PROGRAM_A, null)).isTrue();
        assertThat(scope.canSeeRow(PROGRAM_B, PROJECT_B1)).isFalse();
        assertThat(scope.canSeeRow(PROGRAM_B, null)).isFalse();
    }

    @Test
    void projectScopeIsTheAssignedProjectsWithinTheTenant() {
        AccessScope own = access.resolve(principal(IITA, DataScope.PROJECT, Set.of(), Set.of(PROJECT_B1),
                "outcomes:enter"));
        assertThat(own.canSeeProject(PROJECT_B1)).isTrue();
        assertThat(own.canSeeProject(PROJECT_A1)).isFalse();
        assertThat(own.canSeeRow(PROGRAM_B, null)).isFalse();

        // a partner user assigned a project outside their tenant still can't see it
        AccessScope partner = access.resolve(principal(PARTNER, DataScope.PROJECT, Set.of(), Set.of(PROJECT_B1),
                "outcomes:enter"));
        assertThat(partner.canSeeProject(PROJECT_B1)).isFalse();
    }

    @Test
    void ownPermissionOnlyCoversRecordsTheUserCreated() {
        UserPrincipal officer = principal(IITA, DataScope.PROJECT, Set.of(), Set.of(PROJECT_A1), "outcomes:edit:own");
        when(currentUser.getUserPrincipal()).thenReturn(officer);

        assertThat(access.canEdit(record("officer@iita.org"), "outcomes:edit")).isTrue();
        assertThat(access.canEdit(record("someone.else@iita.org"), "outcomes:edit")).isFalse();
        assertThatThrownBy(() -> access.requireEditable(record("someone.else@iita.org"), "outcomes:edit"))
                .isInstanceOf(AccessDeniedException.class);
    }

    @Test
    void cannotGrantWhatYouDoNotHold() {
        when(currentUser.getUserPrincipal())
                .thenReturn(principal(IITA, DataScope.TENANT, Set.of(), Set.of(), "users:manage", "outcomes:*"));

        access.requireGrantable(List.of("outcomes:approve"), DataScope.TENANT, "role X");
        assertThatThrownBy(() -> access.requireGrantable(List.of("*"), DataScope.TENANT, "role SUPER_ADMIN"))
                .isInstanceOf(AccessDeniedException.class);
        assertThatThrownBy(() -> access.requireGrantable(List.of("data:admin"), DataScope.TENANT, "role X"))
                .isInstanceOf(AccessDeniedException.class);
        assertThatThrownBy(() -> access.requireGrantable(List.of(), DataScope.GLOBAL, "role X"))
                .isInstanceOf(AccessDeniedException.class);
    }

    private static UserPrincipal principal(UUID entityId, DataScope scope, Set<UUID> programs, Set<UUID> projects,
            String... permissions) {
        return UserPrincipal.builder()
                .id(UUID.randomUUID())
                .email("officer@iita.org")
                .entityId(entityId)
                .permissions(Set.of(permissions))
                .policy(new AccessPolicy(scope, false, false, false))
                .programIds(programs)
                .projectIds(projects)
                .build();
    }

    private static AuditableEntity record(String createdBy) {
        AuditableEntity entity = new AuditableEntity() {
        };
        entity.setCreatedBy(createdBy);
        return entity;
    }
}
