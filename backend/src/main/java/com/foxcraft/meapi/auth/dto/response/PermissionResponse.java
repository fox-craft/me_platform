package com.foxcraft.meapi.auth.dto.response;

import com.foxcraft.meapi.auth.domain.Permission;

public record PermissionResponse(String id, String code, String category, String description) {

    public static PermissionResponse from(Permission permission) {
        return new PermissionResponse(permission.getId().toString(), permission.getCode(), permission.getCategory(),
                permission.getDescription());
    }
}
