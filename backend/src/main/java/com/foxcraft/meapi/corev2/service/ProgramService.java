package com.foxcraft.meapi.corev2.service;

import com.foxcraft.meapi.auth.access.AccessService;
import com.foxcraft.meapi.corev2.dto.request.ProgramRequest;
import com.foxcraft.meapi.corev2.dto.response.ProgramResponse;
import com.foxcraft.meapi.corev2.mapper.CoreV2Mapper;
import com.foxcraft.meapi.corev2.model.Program;
import com.foxcraft.meapi.corev2.repository.CoreV2Specifications;
import com.foxcraft.meapi.corev2.repository.ProgramRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.UUID;

@Service("v2ProgramService")
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class ProgramService {
    private final ProgramRepository repository;
    private final CoreV2Mapper mapper;
    private final AccessService access;
    private final UserRefService users;

    public Page<ProgramResponse> list(String search, Pageable pageable) {
        Specification<Program> spec = CoreV2Specifications.<Program>codeOrNameContains(search).and(CoreV2Specifications.idIn(access.scope().programIds()));
        return repository.findAll(spec, pageable).map(mapper::toResponse);
    }

    public ProgramResponse get(UUID id) {
        access.requireProgram(id);
        return mapper.toResponse(find(id));
    }

    @Transactional
    public ProgramResponse create(ProgramRequest request) {
        if (repository.existsByCodeIgnoreCase(request.code())) {
            throw CoreV2Errors.conflict("Program code already exists: " + request.code());
        }
        requireYearsInOrder(request);
        Program entity = mapper.toEntity(request);
        entity.setManager(users.resolve(request.managerId(), null));
        entity.setOwnerEntityId(owner(request.ownerEntityId()));
        return mapper.toResponse(repository.save(entity));
    }

    @Transactional
    public ProgramResponse update(UUID id, ProgramRequest request) {
        access.requireProgram(id);
        Program entity = find(id);
        if (repository.existsByCodeIgnoreCaseAndIdNot(request.code(), id)) {
            throw CoreV2Errors.conflict("Program code already exists: " + request.code());
        }
        requireYearsInOrder(request);
        mapper.update(request, entity);
        entity.setManager(users.resolve(request.managerId(), entity.getManager()));
        if (request.ownerEntityId() != null) {
            entity.setOwnerEntityId(owner(request.ownerEntityId()));
        }
        return mapper.toResponse(repository.saveAndFlush(entity));
    }

    @Transactional
    public void delete(UUID id) {
        access.requireProgram(id);
        repository.delete(find(id));
    }

    Program find(UUID id) {
        return repository.findById(id).orElseThrow(() -> CoreV2Errors.notFound("Program", id));
    }

    private static void requireYearsInOrder(ProgramRequest request) {
        if (request.startYear() != null && request.endYear() != null && request.endYear() < request.startYear()) {
            throw CoreV2Errors.badRequest("The end year is before the start year");
        }
    }

    /** The requested owner tenant (must be within the caller's tenants), else the caller's own tenant. */
    UUID owner(UUID requested) {
        if (requested == null) {
            return access.scope().entityId();
        }
        access.requireTenant(requested);
        return requested;
    }
}
