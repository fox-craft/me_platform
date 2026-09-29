package com.foxcraft.meapi.auth.access;

import com.foxcraft.meapi.auth.domain.DataScope;
import com.foxcraft.meapi.auth.domain.Permission;
import com.foxcraft.meapi.auth.domain.Role;
import com.foxcraft.meapi.auth.domain.User;

import java.util.Collection;
import java.util.Set;
import java.util.TreeSet;
import java.util.function.Predicate;
import java.util.stream.Collectors;

/**
 * A user's effective access: their roles' defaults with the user's own overrides applied.
 * - permissions = union of the roles' permissions + granted - revoked ("*" can't be revoked
 *   by a single revoke; remove the SUPER_ADMIN role instead).
 * - scope = the user's override, else the widest scope among their roles (PROJECT with no roles).
 * - a restriction (publishedOnly, ...) = the user's override, else applies only if every
 *   role has it, so an extra internal role lifts an external role's restriction.
 */
public final class EffectiveAccess {

    private EffectiveAccess() {
    }

    public static Set<String> permissions(User user) {
        Set<String> result = new TreeSet<>();
        safe(user.getRoles()).forEach(role -> safe(role.getPermissions()).stream()
                .map(Permission::getCode).forEach(result::add));
        safe(user.getGrantedPermissions()).stream().map(Permission::getCode).forEach(result::add);
        safe(user.getRevokedPermissions()).stream().map(Permission::getCode)
                .filter(code -> !code.equals(PermissionMatcher.ALL))
                .forEach(result::remove);
        return result;
    }

    public static AccessPolicy policy(User user) {
        Set<Role> roles = safe(user.getRoles()).stream().collect(Collectors.toSet());
        DataScope scope = user.getDataScope();
        if (scope == null) {
            scope = roles.stream().map(Role::getDataScope).filter(s -> s != null)
                    .reduce(DataScope.PROJECT, (a, b) -> b.widerThan(a) ? b : a);
        }
        return new AccessPolicy(scope,
                restriction(user.getPublishedOnly(), roles, Role::isPublishedOnly),
                restriction(user.getDonorKpisOnly(), roles, Role::isDonorKpisOnly),
                restriction(user.getAggregatesOnly(), roles, Role::isAggregatesOnly));
    }

    private static boolean restriction(Boolean override, Set<Role> roles, Predicate<Role> flag) {
        if (override != null)
            return override;
        return !roles.isEmpty() && roles.stream().allMatch(flag);
    }

    private static <T> Collection<T> safe(Collection<T> c) {
        return c == null ? Set.of() : c;
    }
}
