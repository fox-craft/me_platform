package com.foxcraft.meapi.auth.web;

import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.security.SecurityRequirement;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import com.foxcraft.meapi.auth.domain.AppEntityType;
import com.foxcraft.meapi.auth.domain.Status;
import com.foxcraft.meapi.auth.dto.request.CreateEntityRequest;
import com.foxcraft.meapi.auth.dto.request.EntityFilter;
import com.foxcraft.meapi.auth.dto.response.EntityResponse;
import com.foxcraft.meapi.auth.dto.response.GenericResponse;
import com.foxcraft.meapi.auth.dto.response.ProfileResponse;
import com.foxcraft.meapi.auth.dto.response.UserResponse;
import com.foxcraft.meapi.auth.service.EntityService;
import com.foxcraft.meapi.auth.service.UserService;

import java.util.List;
import java.util.UUID;

/** Tenants, limited to the caller's tenant and its sub-tenants. */
@RestController
@RequestMapping(value = "entities")
@RequiredArgsConstructor
public class EntityController {
    private final EntityService entityService;
    private final UserService userService;

    @PostMapping
    @Operation(summary = "Create a tenant (partner, donor, member) under the caller's tenant or parentId", security = @SecurityRequirement(name = "bearerAuth"))
    @PreAuthorize("@access.has('tenants:manage')")
    public GenericResponse<?> createEntity(@Valid @RequestBody CreateEntityRequest createEntityRequest) {
        return GenericResponse.builder()
                .data(entityService.createEntity(createEntityRequest))
                .message("Entity created successfully.")
                .build();
    }

    @PutMapping("/{id}")
    @Operation(summary = "Update a tenant (a new parentId moves it)", security = @SecurityRequirement(name = "bearerAuth"))
    @PreAuthorize("@access.has('tenants:manage')")
    public EntityResponse<? extends ProfileResponse> updateEntity(@PathVariable UUID id,
            @Valid @RequestBody CreateEntityRequest request) {
        return entityService.updateEntity(id, request);
    }

    @GetMapping
    @Operation(summary = "Get all entities", security = @SecurityRequirement(name = "bearerAuth"))
    @PreAuthorize("@access.hasAny('tenants:view', 'users:manage')")
    public List<? extends EntityResponse<?>> getAllEntities() {
        return entityService.getAllEntities();
    }

    @GetMapping("/tree")
    @Operation(summary = "The caller's tenants as a tree", security = @SecurityRequirement(name = "bearerAuth"))
    @PreAuthorize("@access.hasAny('tenants:view', 'users:manage')")
    public List<EntityResponse<ProfileResponse>> getTree() {
        return entityService.getTree();
    }

    @GetMapping("/types")
    @Operation(summary = "The tenant types")
    public AppEntityType[] getTypes() {
        return AppEntityType.values();
    }

    @GetMapping("/{id}")
    @Operation(summary = "Get entity by ID", security = @SecurityRequirement(name = "bearerAuth"))
    @PreAuthorize("@access.hasAny('tenants:view', 'users:manage')")
    public EntityResponse<? extends ProfileResponse> getEntityById(@PathVariable UUID id) {
        return entityService.getEntity(id);
    }

    @GetMapping("/{id}/users")
    @Operation(summary = "Users of a tenant", security = @SecurityRequirement(name = "bearerAuth"))
    @PreAuthorize("@access.has('users:view')")
    public List<UserResponse> getEntityUsers(@PathVariable UUID id) {
        return userService.getUsersOfEntity(id);
    }

    @PutMapping("/{id}/activate")
    @PreAuthorize("@access.has('tenants:manage')")
    public EntityResponse<? extends ProfileResponse> activate(@PathVariable UUID id) {
        return entityService.setStatus(id, Status.ACTIVE);
    }

    @PutMapping("/{id}/deactivate")
    @PreAuthorize("@access.has('tenants:manage')")
    public EntityResponse<? extends ProfileResponse> deactivate(@PathVariable UUID id) {
        return entityService.setStatus(id, Status.DEACTIVATED);
    }

    @DeleteMapping("/{id}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    @Operation(summary = "Delete a tenant without users or sub-tenants", security = @SecurityRequirement(name = "bearerAuth"))
    @PreAuthorize("@access.has('tenants:manage')")
    public void deleteEntity(@PathVariable UUID id) {
        entityService.deleteEntity(id);
    }

    @GetMapping("/filter")
    @Operation(summary = "Get entities by type", security = @SecurityRequirement(name = "bearerAuth"))
    @PreAuthorize("@access.hasAny('tenants:view', 'users:manage')")
    public List<? extends EntityResponse<?>> getEntitiesByType(EntityFilter entityFilter) {
        return entityService.getEntitiesByType(entityFilter);
    }

}
