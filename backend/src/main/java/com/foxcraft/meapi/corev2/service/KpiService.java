package com.foxcraft.meapi.corev2.service;

import com.foxcraft.meapi.auth.access.AccessService;
import com.foxcraft.meapi.auth.domain.AppEntity;
import com.foxcraft.meapi.auth.repository.AppEntityRepository;
import com.foxcraft.meapi.corev2.dto.request.KpiRequest;
import com.foxcraft.meapi.corev2.dto.response.KpiResponse;
import com.foxcraft.meapi.corev2.mapper.CoreV2Mapper;
import com.foxcraft.meapi.corev2.model.Kpi;
import com.foxcraft.meapi.corev2.repository.CoreV2Specifications;
import com.foxcraft.meapi.corev2.repository.KpiRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.UUID;

@Service("v2KpiService")
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class KpiService {
    private final KpiRepository repository;
    private final CoreV2Mapper mapper;
    private final AccessService access;
    private final AppEntityRepository entities;

    public Page<KpiResponse> list(String search, Pageable pageable) {
        boolean donorOnly = access.scope().policy().donorKpisOnly();
        Specification<Kpi> spec = CoreV2Specifications.<Kpi>codeOrNameContains(search)
                .and((root, query, cb) -> donorOnly ? cb.isTrue(root.<Boolean>get("donorRelevant")) : cb.conjunction());
        return repository.findAll(spec, pageable).map(mapper::toResponse);
    }

    public KpiResponse get(UUID id) {
        Kpi kpi = find(id);
        if (access.scope().policy().donorKpisOnly() && !kpi.isDonorRelevant()) {
            throw new AccessDeniedException("No access to KPI " + id);
        }
        return mapper.toResponse(kpi);
    }

    @Transactional
    public KpiResponse create(KpiRequest request) {
        if (repository.existsByCodeIgnoreCase(request.code())) {
            throw CoreV2Errors.conflict("KPI code already exists: " + request.code());
        }
        Kpi entity = mapper.toEntity(request);
        entity.setSource(source(request));
        return mapper.toResponse(repository.save(entity));
    }

    @Transactional
    public KpiResponse update(UUID id, KpiRequest request) {
        Kpi entity = find(id);
        if (repository.existsByCodeIgnoreCaseAndIdNot(request.code(), id)) {
            throw CoreV2Errors.conflict("KPI code already exists: " + request.code());
        }
        mapper.update(request, entity);
        entity.setSource(source(request));
        return mapper.toResponse(repository.saveAndFlush(entity));
    }

    @Transactional
    public void delete(UUID id) {
        repository.delete(find(id));
    }

    /** The unit (tenant) the KPI's data comes from; none when not given. */
    private AppEntity source(KpiRequest request) {
        return request.sourceEntityId() == null ? null
                : entities.findById(request.sourceEntityId())
                        .orElseThrow(() -> CoreV2Errors.notFound("Source unit", request.sourceEntityId()));
    }

    Kpi find(UUID id) {
        return repository.findById(id).orElseThrow(() -> CoreV2Errors.notFound("KPI", id));
    }
}
