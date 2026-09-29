package com.foxcraft.meapi.auth.dto.response;

import com.foxcraft.meapi.auth.access.AccessPolicy;
import com.foxcraft.meapi.auth.domain.DataScope;

import java.util.Map;
import java.util.Set;
import java.util.UUID;

/**
 * A user's access, for the admin UI: what the roles give (rolePermissions, by role),
 * the user's overrides, and the effective result.
 */
public record UserAccessResponse(
        String userId,
        MinimalEntityResponse entity,
        Set<String> roleNames,
        Map<String, Set<String>> rolePermissions,
        Set<String> grantedPermissions,
        Set<String> revokedPermissions,
        DataScope dataScopeOverride,
        Boolean publishedOnlyOverride,
        Boolean donorKpisOnlyOverride,
        Boolean aggregatesOnlyOverride,
        Set<UUID> programIds,
        Set<UUID> projectIds,
        Set<String> effectivePermissions,
        AccessPolicy effectivePolicy) {
}
