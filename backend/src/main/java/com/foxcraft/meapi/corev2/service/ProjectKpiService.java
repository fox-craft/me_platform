package com.foxcraft.meapi.corev2.service;

import com.foxcraft.meapi.corev2.mapping.MappingValidator;
import java.util.List;
import java.util.Objects;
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
     * A form can feed any number of indicators, and an indicator can have several sources (its
     * ProjectKpis under one project and program), which the pipeline combines. So one source may
     * not repeat another of the same indicator, and sources with a mapping must count alike. Without
     * a mapping, once a block is chosen the value question must match the aggregation method: none
     * for count based methods, required otherwise.
     */
    private void validateDataSource(ProjectKpi entity) {
        String asset = entity.getAssetUid();
        String block = entity.getBlockKey();
        // once a project links its forms, its indicators read from those forms only
        if (asset != null && !projectForms.findByProjectId(entity.getProject().getId()).isEmpty()
                && !projectForms.existsByProjectIdAndAssetUid(entity.getProject().getId(), asset)) {
            throw CoreV2Errors.badRequest("Form " + asset + " is not linked to this project; link it under Forms first");
        }
        if (entity.getMapping() != null && entity.getMapping().isEmpty()) {
            entity.setMapping(null);
        }
        if (entity.getMapping() != null) {
            try {
                MappingValidator.validate(entity.getMapping());
                if (entity.getKpi().getAggregationMethod() == AggregationMethod.LATEST) {
                    MappingValidator.validateForLatest(entity.getMapping());
                }
            } catch (MappingValidator.InvalidMappingException e) {
                throw CoreV2Errors.badRequest("Mapping: " + e.getMessage());
            }
            if (asset == null) {
                throw CoreV2Errors.badRequest("A mapping needs the form (assetUid) it reads from");
            }
            // the mapping says everything the block fields did
            entity.setBlockKey(null);
            entity.setValueQuestion(null);
        }
        requireCompatibleSources(entity);
        if (entity.getMapping() != null || entity.getBlockKey() == null) {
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

    private void requireCompatibleSources(ProjectKpi entity) {
        List<ProjectKpi> others = repository.findByProjectIdAndProgramIdAndKpiId(entity.getProject().getId(),
                entity.getProgram().getId(), entity.getKpi().getId()).stream()
                .filter(other -> !other.getId().equals(entity.getId()))
                .toList();
        for (ProjectKpi other : others) {
            if (entity.getAssetUid() == null || other.getAssetUid() == null) {
                continue;
            }
            if ((entity.getMapping() == null) != (other.getMapping() == null)) {
                throw CoreV2Errors.conflict("This indicator has another source; give both a mapping so they can be combined");
            }
            if (entity.getMapping() == null) {
                if (entity.getAssetUid().equals(other.getAssetUid())
                        && Objects.equals(entity.getBlockKey(), other.getBlockKey())) {
                    throw CoreV2Errors.conflict("This indicator already reads that block of the form");
                }
                continue;
            }
            if (entity.getAssetUid().equals(other.getAssetUid())
                    && Objects.equals(entity.getMapping().get("unit"), other.getMapping().get("unit"))) {
                throw CoreV2Errors.conflict("This indicator already counts that unit of the form; "
                        + "edit that source instead, or its records would be counted twice");
            }
            if (!MappingValidator.signature(entity.getMapping())
                    .equals(MappingValidator.signature(other.getMapping()))) {
                throw CoreV2Errors.conflict("Sources of one indicator must share the measure, identity rules, scope, "
                        + "reporting period, disaggregations and location levels to be combined");
            }
        }
    }

    private ProjectKpi find(UUID id) {
        return repository.findById(id).orElseThrow(() -> CoreV2Errors.notFound("ProjectKpi", id));
    }
}
