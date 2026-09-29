package com.foxcraft.meapi.corev2.service;

import com.foxcraft.meapi.auth.access.AccessService;
import com.foxcraft.meapi.corev2.dto.request.TargetBaselineFilter;
import com.foxcraft.meapi.corev2.dto.request.TargetBaselineRequest;
import com.foxcraft.meapi.corev2.dto.response.TargetBaselineResponse;
import com.foxcraft.meapi.corev2.mapper.CoreV2Mapper;
import com.foxcraft.meapi.corev2.model.KpiTargetBaseline;
import com.foxcraft.meapi.corev2.repository.CoreV2Specifications;
import com.foxcraft.meapi.corev2.repository.KpiTargetBaselineRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.Objects;
import java.util.UUID;

@Service("v2TargetBaselineService")
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class TargetBaselineService {
    private final KpiTargetBaselineRepository repository;
    private final KpiService kpiService;
    private final ProgramService programService;
    private final ProjectService projectService;
    private final CoreV2Mapper mapper;
    private final AccessService access;

    public Page<TargetBaselineResponse> list(TargetBaselineFilter filter, Pageable pageable) {
        return repository.findAll(CoreV2Specifications.targetBaselines(filter)
                .and(CoreV2Specifications.visibleMeasurements(access.scope())), pageable).map(mapper::toResponse);
    }

    public TargetBaselineResponse get(UUID id) {
        return mapper.toResponse(findVisible(id));
    }

    @Transactional
    public TargetBaselineResponse create(TargetBaselineRequest request) {
        return save(new KpiTargetBaseline(), request);
    }

    /** Needs targets:edit, or targets:edit:own for an entry the caller made. */
    @Transactional
    public TargetBaselineResponse update(UUID id, TargetBaselineRequest request) {
        KpiTargetBaseline entity = findVisible(id);
        access.requireEditable(entity, "targets:edit");
        return save(entity, request);
    }

    @Transactional
    public void delete(UUID id) {
        repository.delete(findVisible(id));
    }

    private KpiTargetBaseline findVisible(UUID id) {
        KpiTargetBaseline entity = find(id);
        access.requireRow(entity.getProgram() == null ? null : entity.getProgram().getId(),
                entity.getProject() == null ? null : entity.getProject().getId());
        return entity;
    }

    private TargetBaselineResponse save(KpiTargetBaseline entity, TargetBaselineRequest request) {
        access.requireRow(request.programId(), request.projectId());
        mapper.update(request, entity);
        entity.setKpi(kpiService.find(request.kpiId()));
        entity.setProgram(request.programId() == null ? null : programService.find(request.programId()));
        entity.setProject(request.projectId() == null ? null : projectService.find(request.projectId()));
        ensureUnique(entity);
        return mapper.toResponse(repository.saveAndFlush(entity));
    }

    /** Two targets (or baselines) for the same cell would make trend matching ambiguous. */
    private void ensureUnique(KpiTargetBaseline entity) {
        UUID programId = entity.getProgram() == null ? null : entity.getProgram().getId();
        UUID projectId = entity.getProject() == null ? null : entity.getProject().getId();
        boolean duplicate = repository.findCandidates(entity.getKpi().getId(), entity.getType(), programId, projectId,
                entity.getPeriod().getYear()).stream()
                .anyMatch(other -> !Objects.equals(other.getId(), entity.getId())
                        && Objects.equals(other.getPeriod(), entity.getPeriod())
                        && TrendCalculator.sameCell(other, entity));
        if (duplicate) {
            throw CoreV2Errors.conflict("A " + entity.getType() + " already exists for this KPI, period, admin area and disaggregate");
        }
    }

    private KpiTargetBaseline find(UUID id) {
        return repository.findById(id).orElseThrow(() -> CoreV2Errors.notFound("KpiTargetBaseline", id));
    }
}
