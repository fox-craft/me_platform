package com.foxcraft.meapi.auth.dto.response;

import java.time.LocalDateTime;
import java.util.Set;
import java.util.UUID;

import com.foxcraft.meapi.auth.access.AccessPolicy;
import com.foxcraft.meapi.auth.domain.AuthProvider;
import com.foxcraft.meapi.auth.domain.Status;
import com.foxcraft.meapi.lib.dto.AuditResponse;

/**
 * permissions and policy are the user's effective access (roles + overrides), the
 * shape the frontend's permission checks (frontend/src/lib/permissions.tsx) consume.
 */
public record UserResponse(
                String id,
                Status status,
                String email,
                String firstName,
                String lastName,
                String imageUrl,
                Set<AuthProvider> authProviders,
                Set<String> roleNames,
                Set<String> permissions,
                AccessPolicy policy,
                Set<UUID> programIds,
                Set<UUID> projectIds,
                LocalDateTime dateActivated,
                LocalDateTime dateDeactivated,
                LocalDateTime lastLogin,
                boolean setPassword,
                MinimalEntityResponse entity,
                AuditResponse audit) {
}
