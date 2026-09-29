package com.foxcraft.meapi.auth.mapper;

import org.mapstruct.Mapper;
import org.mapstruct.Mapping;

import com.foxcraft.meapi.auth.domain.AppEntity;
import com.foxcraft.meapi.auth.domain.Role;
import com.foxcraft.meapi.auth.domain.User;
import com.foxcraft.meapi.auth.dto.response.MinimalEntityResponse;
import com.foxcraft.meapi.auth.dto.response.UserResponse;
import com.foxcraft.meapi.config.MapstructConfig;

@Mapper(config = MapstructConfig.class)
public interface UserMapper {
    @Mapping(source = "roles", target = "roleNames")
    @Mapping(target = "permissions", expression = "java(com.foxcraft.meapi.auth.access.EffectiveAccess.permissions(user))")
    @Mapping(target = "policy", expression = "java(com.foxcraft.meapi.auth.access.EffectiveAccess.policy(user))")
    @Mapping(source = "entity", target = "entity")
    @Mapping(target = "audit.createdDate", source = "createdDate")
    @Mapping(target = "audit.lastModifiedDate", source = "lastModifiedDate")
    @Mapping(target = "audit.createdBy", source = "createdBy")
    @Mapping(target = "audit.lastModifiedBy", source = "lastModifiedBy")
    @Mapping(target = "id", expression = "java(user.getId() == null ? null : user.getId().toString())")
    UserResponse toResponse(User user);

    default String mapRoleToString(Role role) {
        if (role == null) {
            return null;
        }
        return role.getName();
    }

    @Mapping(target = "name", source = "name")
    @Mapping(target = "type", source = "type")
    @Mapping(target = "status", source = "status")
    @Mapping(target = "id", expression = "java(entity.getId() == null ? null : entity.getId().toString())")
    MinimalEntityResponse toMinimalResponse(AppEntity entity);
}
