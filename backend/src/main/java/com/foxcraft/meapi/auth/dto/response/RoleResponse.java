package com.foxcraft.meapi.auth.dto.response;

import com.foxcraft.meapi.auth.domain.DataScope;
import com.foxcraft.meapi.auth.domain.Permission;
import com.foxcraft.meapi.auth.domain.Role;

import lombok.Builder;
import lombok.Data;

import java.util.Set;
import java.util.TreeSet;
import java.util.stream.Collectors;

@Builder
@Data
public class RoleResponse {
    private String id;
    private String name;
    private String displayName;
    private String description;
    private boolean system;
    private DataScope dataScope;
    private boolean publishedOnly;
    private boolean donorKpisOnly;
    private boolean aggregatesOnly;
    private Set<String> permissions;
    private Long userCount;

    public static RoleResponse fromRole(final Role role) {
        return fromRole(role, null);
    }

    public static RoleResponse fromRole(final Role role, Long userCount) {
        return RoleResponse.builder()
                .id(role.getId().toString())
                .name(role.getName())
                .displayName(role.getDisplayName())
                .description(role.getDescription())
                .system(role.isSystem())
                .dataScope(role.getDataScope())
                .publishedOnly(role.isPublishedOnly())
                .donorKpisOnly(role.isDonorKpisOnly())
                .aggregatesOnly(role.isAggregatesOnly())
                .permissions(role.getPermissions().stream().map(Permission::getCode)
                        .collect(Collectors.toCollection(TreeSet::new)))
                .userCount(userCount)
                .build();
    }
}
