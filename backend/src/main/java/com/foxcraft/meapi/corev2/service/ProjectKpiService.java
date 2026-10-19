package com.foxcraft.meapi.corev2.service;

import com.foxcraft.meapi.auth.access.AccessService;
import com.foxcraft.meapi.corev2.dto.request.ProjectKpiFilter;
import com.foxcraft.meapi.corev2.dto.request.ProjectKpiRequest;
import com.foxcraft.meapi.corev2.dto.response.ProjectKpiResponse;
import com.foxcraft.meapi.corev2.mapper.CoreV2Mapper;
import com.foxcraft.meapi.corev2.model.AggregationMethod;
import com.foxcraft.meapi.corev2.model.ProjectKpi;
import com.foxcraft.meapi.corev2.repository.CoreV2Specifications;
import com.foxcraft.meapi.corev2.repository.ProjectFormRepository;
import com.foxcraft.meapi.corev2.repository.ProjectKpiRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.UUID;

@Service("v2ProjectKpiService")
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class ProjectKpiService {
    private final ProjectKpiRepository repository;
    private final ProjectService projectService;
    private final ProgramService programService;
    private final KpiService kpiService;
    private final ProgramKpiService programKpiService;
    private final CoreV2Mapper mapper;
    private final AccessService access;
    private final ProjectFormRepository projectForms;

    public Page<ProjectKpiResponse> list(ProjectKpiFilter filter, Pageable pageable) {
        return repository.findAll(CoreV2Specifications.projectKpis(filter)
                .and(CoreV2Specifications.visibleProjectKpis(access.scope())), pageable).map(mapper::toResponse);
    }

    public ProjectKpiResponse get(UUID id) {
        ProjectKpi entity = find(id);
        access.requireProject(entity.getProject().getId());
        return mapper.toResponse(entity);
    }

    @Transactional
    public ProjectKpiResponse create(ProjectKpiRequest request) {
        return save(new ProjectKpi(), request);
    }

    @Transactional
    public ProjectKpiResponse update(UUID id, ProjectKpiRequest request) {
        ProjectKpi entity = find(id);
        access.requireProject(entity.getProject().getId());
        return save(entity, request);
    }

    @Transactional
    public void delete(UUID id) {
        ProjectKpi entity = find(id);
        access.requireProject(entity.getProject().getId());
        repository.delete(entity);
    }

    private ProjectKpiResponse save(ProjectKpi entity, ProjectKpiRequest request) {
        access.requireProject(request.projectId());
        if (!programKpiService.isLinked(request.programId(), request.kpiId())) {
            throw CoreV2Errors.badRequest("KPI is not linked to the program; add it as a ProgramKpi first");
        }
        mapper.update(request, entity);
        entity.setProject(projectService.find(request.projectId()));
        entity.setProgram(programService.find(request.programId()));
        entity.setKpi(kpiService.find(request.kpiId()));
        validateDataSource(entity);
        return mapper.toResponse(repository.saveAndFlush(entity));
    }

    /**
     * A block maps to exactly one ProjectKpi, and once a block is chosen the
     * value question must match the aggregation method: none for count based
     * methods, required otherwise.
     */
    private void validateDataSource(ProjectKpi entity) {
        String asset = entity.getAssetUid();
        String block = entity.getBlockKey();
        // once a project links its forms, its indicators read from those forms only
        if (asset != null && !projectForms.findByProjectId(entity.getProject().getId()).isEmpty()
                && !projectForms.existsByProjectIdAndAssetUid(entity.getProject().getId(), asset)) {
            throw CoreV2Errors.badRequest("Form " + asset + " is not linked to this project; link it under Forms first");
        }
        if (asset != null && block != null) {
            boolean taken = entity.getId() == null
                    ? repository.existsByAssetUidAndBlockKey(asset, block)
                    : repository.existsByAssetUidAndBlockKeyAndIdNot(asset, block, entity.getId());
            if (taken) {
                throw CoreV2Errors.conflict("Block " + block + " of asset " + asset + " is already mapped to a ProjectKpi");
            }
        }
        if (block == null) {
            return;
        }
        AggregationMethod method = entity.effectiveAggregationMethod();
        boolean hasValueQuestion = entity.getValueQuestion() != null && !entity.getValueQuestion().isBlank();
        if (method.isCountBased() && hasValueQuestion) {
            throw CoreV2Errors.badRequest("valueQuestion must be empty for count based method " + method);
        }
        if (!method.isCountBased() && !hasValueQuestion) {
            throw CoreV2Errors.badRequest("valueQuestion is required for method " + method);
        }
    }

    private ProjectKpi find(UUID id) {
        return repository.findById(id).orElseThrow(() -> CoreV2Errors.notFound("ProjectKpi", id));
    }
}
