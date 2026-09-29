package com.foxcraft.meapi.auth.dto.request;

import com.foxcraft.meapi.auth.domain.DataScope;

import java.util.List;
import java.util.Set;
import java.util.UUID;

/**
 * Replaces a user's access settings. roleNames null keeps the current roles; every other
 * field is replaced, and a null override (dataScope, publishedOnly, ...) means "inherit from
 * the roles" again. Null permission/assignment sets clear them.
 */
public record UserAccessRequest(
        List<String> roleNames,
        Set<String> grantedPermissions,
        Set<String> revokedPermissions,
        DataScope dataScope,
        Boolean publishedOnly,
        Boolean donorKpisOnly,
        Boolean aggregatesOnly,
        Set<UUID> programIds,
        Set<UUID> projectIds) {
}
