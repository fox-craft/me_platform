package com.foxcraft.meapi.corev2.service;

import com.foxcraft.meapi.auth.access.AccessService;
import com.foxcraft.meapi.corev2.dto.request.ProjectRequest;
import com.foxcraft.meapi.corev2.dto.response.ProjectResponse;
import com.foxcraft.meapi.corev2.mapper.CoreV2Mapper;
import com.foxcraft.meapi.corev2.model.Project;
import com.foxcraft.meapi.corev2.repository.CoreV2Specifications;
import com.foxcraft.meapi.corev2.repository.ProgramRepository;
import com.foxcraft.meapi.corev2.repository.ProjectRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.HashSet;
import java.util.Set;
import java.util.UUID;

@Service("v2ProjectService")
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class ProjectService {
    private final ProjectRepository repository;
    private final CoreV2Mapper mapper;
    private final AccessService access;
    private final UserRefService users;
    private final ProgramRepository programs;

    public Page<ProjectResponse> list(String search, Pageable pageable) {
        Specification<Project> spec = CoreV2Specifications.<Project>codeOrNameContains(search).and(CoreV2Specifications.idIn(access.scope().projectIds()));
        return repository.findAll(spec, pageable).map(mapper::toResponse);
    }

    public ProjectResponse get(UUID id) {
        access.requireProject(id);
        return mapper.toResponse(find(id));
    }

    @Transactional
    public ProjectResponse create(ProjectRequest request) {
        if (repository.existsByCodeIgnoreCase(request.code())) {
            throw CoreV2Errors.conflict("Project code already exists: " + request.code());
        }
        requireYearsInOrder(request);
        Project entity = mapper.toEntity(request);
        entity.setManager(users.resolve(request.managerId(), null));
        entity.setOwnerEntityId(owner(request.ownerEntityId()));
        if (request.linkedEntityIds() != null) {
            entity.setLinkedEntityIds(checkedTenants(request.linkedEntityIds()));
        }
        if (request.programIds() != null) {
            entity.setProgramIds(checkedPrograms(request.programIds()));
        }
        return mapper.toResponse(repository.save(entity));
    }

    /** Needs projects:edit, or projects:edit:own for a project the caller created. */
    @Transactional
    public ProjectResponse update(UUID id, ProjectRequest request) {
        access.requireProject(id);
        Project entity = find(id);
        access.requireEditable(entity, "projects:edit");
        if (repository.existsByCodeIgnoreCaseAndIdNot(request.code(), id)) {
            throw CoreV2Errors.conflict("Project code already exists: " + request.code());
        }
        requireYearsInOrder(request);
        mapper.update(request, entity);
        entity.setManager(users.resolve(request.managerId(), entity.getManager()));
        if (request.ownerEntityId() != null) {
            entity.setOwnerEntityId(owner(request.ownerEntityId()));
        }
        if (request.linkedEntityIds() != null) {
            entity.setLinkedEntityIds(checkedTenants(request.linkedEntityIds()));
        }
        if (request.programIds() != null) {
            entity.setProgramIds(checkedPrograms(request.programIds()));
        }
        return mapper.toResponse(repository.saveAndFlush(entity));
    }

    /** Replaces the partner/donor tenants linked to the project. */
    @Transactional
    public ProjectResponse setLinkedEntities(UUID id, Set<UUID> entityIds) {
        access.requireProject(id);
        Project entity = find(id);
        access.requireEditable(entity, "projects:edit");
        entity.setLinkedEntityIds(checkedTenants(entityIds));
        return mapper.toResponse(repository.saveAndFlush(entity));
    }

    @Transactional
    public void delete(UUID id) {
        access.requireProject(id);
        repository.delete(find(id));
    }

    Project find(UUID id) {
        return repository.findById(id).orElseThrow(() -> CoreV2Errors.notFound("Project", id));
    }

    private static void requireYearsInOrder(ProjectRequest request) {
        if (request.startYear() != null && request.endYear() != null && request.endYear() < request.startYear()) {
            throw CoreV2Errors.badRequest("The end year is before the start year");
        }
    }

    private UUID owner(UUID requested) {
        if (requested == null) {
            return access.scope().entityId();
        }
        access.requireTenant(requested);
        return requested;
    }

    /** The programs must exist and be ones the caller can see. */
    private Set<UUID> checkedPrograms(Set<UUID> programIds) {
        Set<UUID> checked = new HashSet<>();
        for (UUID programId : programIds) {
            access.requireProgram(programId);
            programs.findById(programId).orElseThrow(() -> CoreV2Errors.notFound("Program", programId));
            checked.add(programId);
        }
        return checked;
    }

    private Set<UUID> checkedTenants(Set<UUID> entityIds) {
        Set<UUID> ids = new HashSet<>(entityIds == null ? Set.of() : entityIds);
        ids.forEach(access::requireTenant);
        return ids;
    }
}
