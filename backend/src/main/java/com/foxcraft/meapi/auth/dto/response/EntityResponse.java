package com.foxcraft.meapi.auth.dto.response;

import com.foxcraft.meapi.auth.domain.AppEntityType;
import com.foxcraft.meapi.auth.domain.Status;
import com.foxcraft.meapi.lib.dto.AuditResponse;

import java.util.List;

/** A tenant. children is only filled by GET /entities/tree. */
public record EntityResponse<T>(
        String id, String name, String abbrev, AppEntityType type, Status status, String parentId,
        String description, String contactEmail, String country, List<EntityResponse<T>> children,
        AuditResponse audit) {

    public EntityResponse<T> withChildren(List<EntityResponse<T>> children) {
        return new EntityResponse<>(id, name, abbrev, type, status, parentId, description, contactEmail, country,
                children, audit);
    }
}
