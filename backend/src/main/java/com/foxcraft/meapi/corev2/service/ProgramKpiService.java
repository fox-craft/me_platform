package com.foxcraft.meapi.corev2.service;

import com.foxcraft.meapi.auth.access.AccessService;
import com.foxcraft.meapi.corev2.dto.request.ProgramKpiFilter;
import com.foxcraft.meapi.corev2.dto.request.ProgramKpiRequest;
import com.foxcraft.meapi.corev2.dto.response.ProgramKpiResponse;
import com.foxcraft.meapi.corev2.mapper.CoreV2Mapper;
import com.foxcraft.meapi.corev2.model.ProgramKpi;
import com.foxcraft.meapi.corev2.repository.CoreV2Specifications;
import com.foxcraft.meapi.corev2.repository.ProgramKpiRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.Objects;
import java.util.UUID;

@Service("v2ProgramKpiService")
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class ProgramKpiService {
    private final ProgramKpiRepository repository;
    private final ProgramService programService;
    private final KpiService kpiService;
    private final CoreV2Mapper mapper;
    private final AccessService access;

    public Page<ProgramKpiResponse> list(ProgramKpiFilter filter, Pageable pageable) {
        return repository.findAll(CoreV2Specifications.programKpis(filter)
                .and(CoreV2Specifications.visibleProgramKpis(access.scope())), pageable).map(mapper::toResponse);
    }

    public ProgramKpiResponse get(UUID id) {
        ProgramKpi entity = find(id);
        access.requireProgram(entity.getProgram().getId());
        return mapper.toResponse(entity);
    }

    @Transactional
    public ProgramKpiResponse create(ProgramKpiRequest request) {
        access.requireProgram(request.programId());
        ensureNotLinked(request);
        ProgramKpi entity = new ProgramKpi();
        entity.setProgram(programService.find(request.programId()));
        entity.setKpi(kpiService.find(request.kpiId()));
        return mapper.toResponse(repository.save(entity));
    }

    @Transactional
    public ProgramKpiResponse update(UUID id, ProgramKpiRequest request) {
        ProgramKpi entity = find(id);
        access.requireProgram(entity.getProgram().getId());
        access.requireProgram(request.programId());
        boolean changed = !Objects.equals(entity.getProgram().getId(), request.programId())
                || !Objects.equals(entity.getKpi().getId(), request.kpiId());
        if (changed) {
            ensureNotLinked(request);
            entity.setProgram(programService.find(request.programId()));
            entity.setKpi(kpiService.find(request.kpiId()));
        }
        return mapper.toResponse(repository.saveAndFlush(entity));
    }

    @Transactional
    public void delete(UUID id) {
        ProgramKpi entity = find(id);
        access.requireProgram(entity.getProgram().getId());
        repository.delete(entity);
    }

    boolean isLinked(UUID programId, UUID kpiId) {
        return repository.existsByProgramIdAndKpiId(programId, kpiId);
    }

    private void ensureNotLinked(ProgramKpiRequest request) {
        if (isLinked(request.programId(), request.kpiId())) {
            throw CoreV2Errors.conflict("KPI is already linked to this program");
        }
    }

    private ProgramKpi find(UUID id) {
        return repository.findById(id).orElseThrow(() -> CoreV2Errors.notFound("ProgramKpi", id));
    }
}
