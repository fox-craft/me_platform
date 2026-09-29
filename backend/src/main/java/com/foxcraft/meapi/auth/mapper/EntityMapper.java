package com.foxcraft.meapi.auth.mapper;

import org.mapstruct.Mapper;

import com.foxcraft.meapi.auth.domain.AppEntity;
import com.foxcraft.meapi.auth.dto.request.CreateEntityRequest;
import com.foxcraft.meapi.auth.dto.response.EntityResponse;
import com.foxcraft.meapi.auth.dto.response.ProfileResponse;
import com.foxcraft.meapi.config.MapstructConfig;
import com.foxcraft.meapi.lib.dto.AuditResponse;

@Mapper(config = MapstructConfig.class)
public abstract class EntityMapper {

    public EntityResponse<? extends ProfileResponse> toResponse(AppEntity entity) {
        if (entity == null)
            return null;

        return new EntityResponse<>(
                entity.getId().toString(),
                entity.getName(),
                entity.getAbbrev(),
                entity.getType(),
                entity.getStatus(),
                entity.getParent() == null ? null : entity.getParent().getId().toString(),
                entity.getDescription(),
                entity.getContactEmail(),
                entity.getCountry(),
                null,
                new AuditResponse(entity.getCreatedBy(), entity.getCreatedDate(), entity.getLastModifiedBy(),
                        entity.getLastModifiedDate()));
    }

    /** Copies the editable fields; parent and status are set by EntityService. */
    public void update(CreateEntityRequest request, AppEntity entity) {
        entity.setName(request.name());
        entity.setAbbrev(request.abbrev());
        entity.setType(request.type());
        entity.setDescription(request.description());
        entity.setContactEmail(request.contactEmail());
        entity.setCountry(request.country());
    }
}
