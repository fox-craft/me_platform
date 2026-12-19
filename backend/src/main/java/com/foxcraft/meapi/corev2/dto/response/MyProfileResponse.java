package com.foxcraft.meapi.corev2.dto.response;

import com.foxcraft.meapi.auth.access.AccessPolicy;

import java.time.LocalDateTime;
import java.util.List;
import java.util.UUID;

/**
 * The signed-in user's own profile, with names where the session only has ids: who they are, where
 * they sit in the organisation, their roles, what they may do, and what data they reach.
 *
 * @param tenant         the organisation the user belongs to (the first entity at or above theirs that is not a unit)
 * @param department     the unit within it, when the user's entity is a service unit; otherwise null
 * @param hierarchy      names from the root organisation down to the user's entity
 * @param allPermissions the user holds every permission ("*"); {@code permissions} then lists the whole catalogue
 * @param reach          how many programs and projects the policy's scope lets them see; null counts mean all
 * @param programs       programs the user is assigned to (used by the PROGRAM scope)
 * @param projects       projects the user is assigned to (used by the PROJECT scope)
 */
public record MyProfileResponse(
        UUID id,
        String email,
        String firstName,
        String lastName,
        String status,
        List<String> signInMethods,
        LocalDateTime lastLogin,
        LocalDateTime dateActivated,
        Place tenant,
        Place department,
        List<String> hierarchy,
        List<RoleInfo> roles,
        boolean allPermissions,
        List<PermissionInfo> permissions,
        AccessPolicy policy,
        Reach reach,
        List<MinimalRef> programs,
        List<MinimalRef> projects) {

    public record Place(UUID id, String name, String abbrev, String type, String country) {
    }

    public record RoleInfo(String name, String displayName, String description, String dataScope) {
    }

    public record PermissionInfo(String code, String category, String description) {
    }

    public record Reach(Integer programs, Integer projects) {
    }
}
