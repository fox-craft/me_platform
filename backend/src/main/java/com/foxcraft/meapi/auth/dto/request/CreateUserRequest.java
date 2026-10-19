package com.foxcraft.meapi.auth.dto.request;

import com.foxcraft.meapi.auth.domain.DataScope;

import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;

import java.util.List;
import java.util.Set;
import java.util.UUID;

/**
 * A new user. Roles give the default access; the optional fields override it:
 * grantedPermissions/revokedPermissions adjust the roles' permissions, dataScope and the
 * restriction flags replace the roles' policy, programIds/projectIds are the "own"
 * programs/projects for PROGRAM/PROJECT scoped roles. entityId defaults to the creator's tenant.
 * The user is created in Keycloak and emailed a link to set their password; a later sign-in
 * through an organisation's SSO with the same (verified) email reaches the same user.
 */
public record CreateUserRequest(
        @NotBlank @Email String email,
        @NotBlank String firstName,
        @NotBlank String lastName,
        List<String> roleNames,
        String redirectUrl,
        String entityId,
        Set<String> grantedPermissions,
        Set<String> revokedPermissions,
        DataScope dataScope,
        Boolean publishedOnly,
        Boolean donorKpisOnly,
        Boolean aggregatesOnly,
        Set<UUID> programIds,
        Set<UUID> projectIds) {
}
