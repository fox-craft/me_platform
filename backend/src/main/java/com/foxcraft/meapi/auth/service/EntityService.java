package com.foxcraft.meapi.auth.service;

import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import com.foxcraft.meapi.auth.access.AccessService;
import com.foxcraft.meapi.auth.access.ScopeResolver;
import com.foxcraft.meapi.auth.domain.AppEntity;
import com.foxcraft.meapi.auth.domain.AppEntityType;
import com.foxcraft.meapi.auth.domain.Status;
import com.foxcraft.meapi.auth.dto.request.CreateEntityRequest;
import com.foxcraft.meapi.auth.dto.request.EntityFilter;
import com.foxcraft.meapi.auth.dto.response.EntityResponse;
import com.foxcraft.meapi.auth.dto.response.ProfileResponse;
import com.foxcraft.meapi.auth.mapper.EntityMapper;
import com.foxcraft.meapi.auth.repository.AppEntityRepository;
import com.foxcraft.meapi.auth.repository.EntitySpecification;
import com.foxcraft.meapi.auth.repository.UserRepository;

import static com.foxcraft.meapi.auth.domain.Status.ACTIVE;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

/**
 * Tenants (AppEntity). Callers see and manage their own tenant and its sub-tenants;
 * the root (Amilen, app.parent-entity) is created on startup and cannot be moved,
 * deactivated or deleted.
 */
@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class EntityService {
    private final AppEntityRepository entityRepository;
    private final UserRepository userRepository;
    private final EntityMapper entityMapper;
    private final AccessService access;
    private final ScopeResolver scopeResolver;

    @Transactional
    public EntityResponse<? extends ProfileResponse> createEntity(CreateEntityRequest request) {
        if (request.type() == AppEntityType.PARENT) {
            throw badRequest("There is only one parent (root) entity");
        }
        UUID parentId = request.parentId() != null ? request.parentId() : access.scope().entityId();
        if (parentId == null) {
            throw badRequest("parentId is required");
        }
        access.requireTenant(parentId);

        AppEntity entity = new AppEntity();
        entityMapper.update(request, entity);
        entity.setParent(getEntityById(parentId));
        entity.setStatus(ACTIVE);
        return entityMapper.toResponse(entityRepository.save(entity));
    }

    @Transactional
    public EntityResponse<? extends ProfileResponse> updateEntity(UUID id, CreateEntityRequest request) {
        access.requireTenant(id);
        AppEntity entity = getEntityById(id);
        boolean root = entity.getParent() == null;
        if (root && request.type() != AppEntityType.PARENT || !root && request.type() == AppEntityType.PARENT) {
            throw badRequest("Only the root entity has type PARENT");
        }
        entityMapper.update(request, entity);
        if (request.parentId() != null && !root
                && !request.parentId().equals(entity.getParent().getId())) {
            access.requireTenant(request.parentId());
            if (scopeResolver.subtree(id).contains(request.parentId())) {
                throw badRequest("An entity cannot be moved under itself or its sub-entities");
            }
            entity.setParent(getEntityById(request.parentId()));
        }
        return entityMapper.toResponse(entityRepository.save(entity));
    }

    @Transactional
    public EntityResponse<? extends ProfileResponse> setStatus(UUID id, Status status) {
        access.requireTenant(id);
        AppEntity entity = getEntityById(id);
        if (entity.getParent() == null && status != ACTIVE) {
            throw badRequest("The root entity cannot be deactivated");
        }
        entity.setStatus(status);
        return entityMapper.toResponse(entityRepository.save(entity));
    }

    /** Soft deletes an entity without users or sub-entities; deactivate it otherwise. */
    @Transactional
    public void deleteEntity(UUID id) {
        access.requireTenant(id);
        AppEntity entity = getEntityById(id);
        if (entity.getParent() == null) {
            throw badRequest("The root entity cannot be deleted");
        }
        if (userRepository.existsByEntityId(id) || entityRepository.existsByParentId(id)) {
            throw new ResponseStatusException(HttpStatus.CONFLICT,
                    "The entity has users or sub-entities; deactivate it instead");
        }
        entityRepository.delete(entity);
    }

    public List<? extends EntityResponse<?>> getAllEntities() {
        return getEntitiesByType(new EntityFilter(null));
    }

    /** The visible entities as a forest: roots are those whose parent the caller can't see. */
    public List<EntityResponse<ProfileResponse>> getTree() {
        List<AppEntity> entities = entityRepository.findAll(
                EntitySpecification.filter(new EntityFilter(null), access.scope().tenantIds()));
        Map<UUID, List<AppEntity>> byParent = new HashMap<>();
        Set<UUID> visible = new java.util.HashSet<>();
        entities.forEach(e -> visible.add(e.getId()));
        List<AppEntity> roots = new ArrayList<>();
        for (AppEntity e : entities) {
            UUID parentId = e.getParent() == null ? null : e.getParent().getId();
            if (parentId == null || !visible.contains(parentId)) {
                roots.add(e);
            } else {
                byParent.computeIfAbsent(parentId, k -> new ArrayList<>()).add(e);
            }
        }
        return roots.stream().sorted(Comparator.comparing(AppEntity::getName, Comparator.nullsLast(String::compareTo)))
                .map(e -> node(e, byParent)).toList();
    }

    private EntityResponse<ProfileResponse> node(AppEntity entity, Map<UUID, List<AppEntity>> byParent) {
        List<EntityResponse<ProfileResponse>> children = byParent.getOrDefault(entity.getId(), List.of()).stream()
                .sorted(Comparator.comparing(AppEntity::getName, Comparator.nullsLast(String::compareTo)))
                .map(child -> node(child, byParent)).toList();
        @SuppressWarnings("unchecked")
        EntityResponse<ProfileResponse> response = (EntityResponse<ProfileResponse>) entityMapper.toResponse(entity);
        return response.withChildren(children);
    }

    public EntityResponse<? extends ProfileResponse> getEntity(UUID id) {
        access.requireTenant(id);
        return entityMapper.toResponse(this.getEntityById(id));
    }

    public AppEntity getEntityById(UUID id) {
        return entityRepository.findById(id)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND,
                        String.format("Entity not found with id: %s", id)));
    }

    public AppEntity getEntityReference(UUID id) {
        return entityRepository.getReferenceById(id);
    }

    public List<? extends EntityResponse<?>> getEntitiesByType(EntityFilter entityFilter) {
        return entityRepository.findAll(EntitySpecification.filter(entityFilter, access.scope().tenantIds()))
                .stream()
                .map(entityMapper::toResponse)
                .toList();
    }

    private static ResponseStatusException badRequest(String message) {
        return new ResponseStatusException(HttpStatus.BAD_REQUEST, message);
    }
}
