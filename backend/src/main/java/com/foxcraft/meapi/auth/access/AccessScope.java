package com.foxcraft.meapi.auth.access;

import java.util.Set;
import java.util.UUID;

/**
 * What the current caller may do and see, resolved once per request by AccessService.
 * A null id set means unrestricted.
 *
 * @param userEmail      the caller, matched against createdBy for ":own" permissions; null for the system
 * @param tenantIds      the caller's tenant subtree
 * @param projectIds     projects whose data the caller sees
 * @param programIds     programs the caller sees (metadata, mappings)
 * @param programRowIds  programs whose program-level rows (no project) the caller sees
 */
public record AccessScope(
        String userEmail,
        UUID entityId,
        Set<String> permissions,
        AccessPolicy policy,
        Set<UUID> tenantIds,
        Set<UUID> projectIds,
        Set<UUID> programIds,
        Set<UUID> programRowIds) {

    /** Internal callers (seeders, the startup runners): everything. */
    public static final AccessScope SYSTEM = new AccessScope(null, null, Set.of(PermissionMatcher.ALL),
            AccessPolicy.UNRESTRICTED, null, null, null, null);

    public boolean has(String permission) {
        return PermissionMatcher.has(permissions, permission);
    }

    public boolean hasAny(String... required) {
        for (String permission : required) {
            if (has(permission))
                return true;
        }
        return false;
    }

    public boolean isSystem() {
        return userEmail == null;
    }

    /** No row filtering by project/program. */
    public boolean unrestrictedRows() {
        return projectIds == null && programRowIds == null;
    }

    public boolean sensitiveAccess() {
        return has("data:sensitive:view");
    }

    public boolean canSeeTenant(UUID entityId) {
        return tenantIds == null || (entityId != null && tenantIds.contains(entityId));
    }

    public boolean canSeeProject(UUID projectId) {
        return projectIds == null || (projectId != null && projectIds.contains(projectId));
    }

    public boolean canSeeProgram(UUID programId) {
        return programIds == null || (programId != null && programIds.contains(programId));
    }

    /** A KPI measurement (outcome, target, baseline) or data log row: project rows by project, else by program. */
    public boolean canSeeRow(UUID programId, UUID projectId) {
        if (projectId != null)
            return canSeeProject(projectId);
        if (programId != null)
            return programRowIds == null || programRowIds.contains(programId);
        return unrestrictedRows();
    }
}
