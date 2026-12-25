package com.foxcraft.meapi.auth.access;

import com.foxcraft.meapi.auth.domain.DataScope;
import com.foxcraft.meapi.auth.domain.UserPrincipal;
import com.foxcraft.meapi.auth.service.CurrentUserService;
import com.foxcraft.meapi.lib.AuditableEntity;
import lombok.RequiredArgsConstructor;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.stereotype.Component;
import org.springframework.web.context.request.RequestAttributes;
import org.springframework.web.context.request.RequestContextHolder;

import java.util.Collection;
import java.util.HashSet;
import java.util.Set;
import java.util.UUID;

/**
 * Entry point for authorization checks. Controllers gate endpoints with
 * {@code @PreAuthorize("@access.has('outcomes:validate')")}; services call the
 * require* methods for row-level checks (tenant, program/project scope, ownership)
 * and filter queries with {@link #scope()}.
 *
 * Requests without an authenticated user only reach here from internal callers
 * (startup runners): the security chain rejects anonymous API calls, so they get
 * the SYSTEM scope.
 */
@Component("access")
@RequiredArgsConstructor
public class AccessService {
    private static final String SCOPE_ATTRIBUTE = AccessService.class.getName() + ".scope";

    private final CurrentUserService currentUserService;
    private final ScopeResolver resolver;

    /** The caller's scope, resolved once per request. */
    public AccessScope scope() {
        RequestAttributes request = RequestContextHolder.getRequestAttributes();
        if (request != null && request.getAttribute(SCOPE_ATTRIBUTE, RequestAttributes.SCOPE_REQUEST) instanceof AccessScope cached) {
            return cached;
        }
        AccessScope scope = resolve(currentUserService.getUserPrincipal());
        if (request != null) {
            request.setAttribute(SCOPE_ATTRIBUTE, scope, RequestAttributes.SCOPE_REQUEST);
        }
        return scope;
    }

    public boolean has(String permission) {
        return scope().has(permission);
    }

    public boolean hasAny(String... permissions) {
        return scope().hasAny(permissions);
    }

    public void require(String permission) {
        if (!has(permission)) {
            throw new AccessDeniedException("Missing permission " + permission);
        }
    }

    public void requireProject(UUID projectId) {
        if (!scope().canSeeProject(projectId)) {
            throw new AccessDeniedException("No access to project " + projectId);
        }
    }

    public void requireProgram(UUID programId) {
        if (!scope().canSeeProgram(programId)) {
            throw new AccessDeniedException("No access to program " + programId);
        }
    }

    public void requireRow(UUID programId, UUID projectId) {
        if (!scope().canSeeRow(programId, projectId)) {
            throw new AccessDeniedException("No access to data of program " + programId + " / project " + projectId);
        }
    }

    public void requireTenant(UUID entityId) {
        if (!scope().canSeeTenant(entityId)) {
            throw new AccessDeniedException("No access to tenant " + entityId);
        }
    }

    /**
     * Passes with {@code permission}, or with its ":own" variant when the caller created the record.
     */
    public void requireEditable(AuditableEntity entity, String permission) {
        if (!canEdit(entity, permission)) {
            throw new AccessDeniedException("Missing permission " + permission
                    + (has(permission + PermissionMatcher.OWN_SUFFIX) ? " (you can only edit your own entries)" : ""));
        }
    }

    public boolean canEdit(AuditableEntity entity, String permission) {
        AccessScope scope = scope();
        if (scope.has(permission))
            return true;
        return scope.has(permission + PermissionMatcher.OWN_SUFFIX) && scope.userEmail() != null
                && scope.userEmail().equalsIgnoreCase(entity.getCreatedBy());
    }

    /**
     * Guards against privilege escalation: the caller must hold every permission they hand
     * out (in a role, a user grant or an override), and only GLOBAL callers hand out GLOBAL scope.
     */
    public void requireGrantable(Collection<String> permissionCodes, DataScope scope, String what) {
        AccessScope caller = scope();
        if (caller.isSystem())
            return;
        for (String code : permissionCodes) {
            boolean held = code.equals(PermissionMatcher.ALL)
                    ? caller.permissions().contains(PermissionMatcher.ALL)
                    : caller.has(code);
            if (!held) {
                throw new AccessDeniedException("You cannot grant " + what + ": it includes " + code
                        + ", which you don't have");
            }
        }
        if (scope == DataScope.GLOBAL && caller.policy().scope() != DataScope.GLOBAL) {
            throw new AccessDeniedException("You cannot grant " + what + ": global scope");
        }
    }

    public boolean isSuperAdmin() {
        return scope().permissions().contains(PermissionMatcher.ALL);
    }

    /** Checks the effective policy too, including access restored by clearing overrides. */
    public void requireGrantableAccess(Collection<String> permissions, AccessPolicy policy, String what) {
        requireGrantable(permissions, policy.scope(), what);
        AccessScope caller = scope();
        // a super admin (holds every permission) can always restore access, even their own: otherwise
        // restricting a super admin could never be undone from the app
        if (caller.isSystem() || caller.permissions().contains(PermissionMatcher.ALL))
            return;
        AccessPolicy held = caller.policy();
        if (policy.scope().widerThan(held.scope())
                || held.publishedOnly() && !policy.publishedOnly()
                || held.donorKpisOnly() && !policy.donorKpisOnly()
                || held.aggregatesOnly() && !policy.aggregatesOnly()) {
            throw new AccessDeniedException("You cannot grant " + what + ": it exceeds your data policy");
        }
    }

    /** Another user's scope (what they would see), e.g. to mirror it in a connected system. */
    public AccessScope scopeOf(com.foxcraft.meapi.auth.domain.User user) {
        return resolve(UserPrincipal.create(user));
    }

    AccessScope resolve(UserPrincipal principal) {
        if (principal == null) {
            return AccessScope.SYSTEM;
        }
        AccessPolicy policy = principal.getPolicy();
        Set<String> permissions = principal.getPermissions();
        if (policy.scope() == DataScope.GLOBAL) {
            return new AccessScope(principal.getEmail(), principal.getEntityId(), permissions, policy,
                    null, null, null, null);
        }

        UUID entityId = principal.getEntityId();
        boolean root = resolver.isRoot(entityId);
        // The root tenant (Amilen) owns or parents everything: its tenant view is unrestricted.
        Set<UUID> tenants = root ? null : resolver.subtree(entityId);
        Set<UUID> tenantProjects = root ? null : resolver.tenantProjects(tenants, false);
        Set<UUID> tenantPrograms = root ? null : resolver.tenantPrograms(tenants, false);

        Set<UUID> projects;
        Set<UUID> programs;
        Set<UUID> programRows;
        switch (policy.scope()) {
            case TENANT -> {
                projects = tenantProjects;
                programRows = tenantPrograms;
                programs = root ? null : union(tenantPrograms, resolver.programsOfProjects(tenantProjects));
            }
            case PROGRAM -> {
                Set<UUID> reachable = root ? null
                        : union(tenantPrograms, resolver.programsOfProjects(tenantProjects));
                programRows = intersect(principal.getProgramIds(), reachable);
                projects = intersect(resolver.projectsOfPrograms(programRows), tenantProjects);
                programs = programRows;
            }
            default -> { // PROJECT
                projects = intersect(principal.getProjectIds(), tenantProjects);
                programRows = Set.of();
                programs = resolver.programsOfProjects(projects);
            }
        }
        return new AccessScope(principal.getEmail(), entityId, permissions, policy,
                tenants, projects, programs, programRows);
    }

    private static Set<UUID> union(Set<UUID> a, Set<UUID> b) {
        Set<UUID> result = new HashSet<>(a);
        result.addAll(b);
        return result;
    }

    /** a ∩ b, where a null b means "everything" (and a null a nothing). */
    private static Set<UUID> intersect(Set<UUID> a, Set<UUID> b) {
        Set<UUID> result = new HashSet<>(a == null ? Set.of() : a);
        if (b != null) {
            result.retainAll(b);
        }
        return result;
    }
}
