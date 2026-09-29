package com.foxcraft.meapi.auth.access;

import com.foxcraft.meapi.auth.domain.DataScope;
import com.foxcraft.meapi.auth.domain.Permission;
import com.foxcraft.meapi.auth.domain.Role;
import com.foxcraft.meapi.auth.domain.User;
import org.junit.jupiter.api.Test;

import java.util.HashSet;
import java.util.Set;
import java.util.stream.Collectors;

import static org.assertj.core.api.Assertions.assertThat;

class EffectiveAccessTest {

    @Test
    void grantsAndRevokesAdjustRolePermissions() {
        User user = user(Set.of(role("PROJECT_LEADER", DataScope.PROJECT, false, "outcomes:view", "outcomes:edit")));
        user.setGrantedPermissions(perms("export:data"));
        user.setRevokedPermissions(perms("outcomes:edit"));

        assertThat(EffectiveAccess.permissions(user)).containsExactlyInAnyOrder("outcomes:view", "export:data");
    }

    @Test
    void starCannotBeRevoked() {
        User user = user(Set.of(role("SUPER_ADMIN", DataScope.GLOBAL, false, "*")));
        user.setRevokedPermissions(perms("*"));

        assertThat(EffectiveAccess.permissions(user)).containsExactly("*");
    }

    @Test
    void widestRoleScopeWinsUnlessOverridden() {
        User user = user(Set.of(role("PROJECT_LEADER", DataScope.PROJECT, false),
                role("PROGRAM_LEADER", DataScope.PROGRAM, false)));
        assertThat(EffectiveAccess.policy(user).scope()).isEqualTo(DataScope.PROGRAM);

        user.setDataScope(DataScope.PROJECT);
        assertThat(EffectiveAccess.policy(user).scope()).isEqualTo(DataScope.PROJECT);
    }

    @Test
    void restrictionAppliesOnlyWhenEveryRoleHasIt() {
        Role donor = role("DONOR", DataScope.TENANT, true);
        assertThat(EffectiveAccess.policy(user(Set.of(donor))).publishedOnly()).isTrue();

        User both = user(Set.of(donor, role("MEL_STAFF", DataScope.TENANT, false)));
        assertThat(EffectiveAccess.policy(both).publishedOnly()).isFalse();

        both.setPublishedOnly(true);
        assertThat(EffectiveAccess.policy(both).publishedOnly()).isTrue();
    }

    @Test
    void noRolesMeansNarrowestScope() {
        User user = user(Set.of());
        assertThat(EffectiveAccess.permissions(user)).isEmpty();
        assertThat(EffectiveAccess.policy(user).scope()).isEqualTo(DataScope.PROJECT);
    }

    private static User user(Set<Role> roles) {
        User user = new User();
        user.setRoles(new HashSet<>(roles));
        user.setGrantedPermissions(new HashSet<>());
        user.setRevokedPermissions(new HashSet<>());
        return user;
    }

    private static Role role(String name, DataScope scope, boolean publishedOnly, String... codes) {
        return Role.builder().name(name).dataScope(scope).publishedOnly(publishedOnly).permissions(perms(codes))
                .build();
    }

    private static Set<Permission> perms(String... codes) {
        return Set.of(codes).stream().map(c -> Permission.builder().code(c).build())
                .collect(Collectors.toCollection(HashSet::new));
    }
}
