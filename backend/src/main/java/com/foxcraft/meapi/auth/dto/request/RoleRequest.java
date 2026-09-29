package com.foxcraft.meapi.auth.dto.request;

import com.foxcraft.meapi.auth.domain.DataScope;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;

import java.util.Set;

/**
 * A role and its default access. name is an upper-case code (e.g. "FIELD_SUPERVISOR"),
 * permissions are catalog codes (GET /permissions).
 */
public record RoleRequest(
        @NotBlank @Pattern(regexp = "[A-Za-z][A-Za-z0-9_]*", message = "letters, digits and underscores only") String name,
        String displayName,
        String description,
        @NotNull DataScope dataScope,
        boolean publishedOnly,
        boolean donorKpisOnly,
        boolean aggregatesOnly,
        Set<String> permissions) {
}
