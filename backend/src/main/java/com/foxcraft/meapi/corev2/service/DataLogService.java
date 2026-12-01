package com.foxcraft.meapi.corev2.service;

import com.foxcraft.meapi.corev2.model.OutcomeLineage;
import com.foxcraft.meapi.corev2.repository.OutcomeLineageRepository;
import com.foxcraft.meapi.auth.access.AccessScope;
import com.foxcraft.meapi.auth.access.AccessService;
import com.foxcraft.meapi.corev2.dto.request.DataLogRequest;
import com.foxcraft.meapi.corev2.dto.response.DataLogResponse;
import com.foxcraft.meapi.corev2.dto.response.DataLogSummaryResponse;
import com.foxcraft.meapi.corev2.mapper.CoreV2Mapper;
import com.foxcraft.meapi.corev2.model.DataLog;
import com.foxcraft.meapi.corev2.model.KpiOutcome;
import com.foxcraft.meapi.corev2.model.ProjectKpi;
import com.foxcraft.meapi.corev2.repository.CoreV2Specifications;
import com.foxcraft.meapi.corev2.repository.KpiOutcomeRepository;
import com.foxcraft.meapi.corev2.repository.ProjectKpiRepository;
import com.foxcraft.meapi.corev2.repository.DataLogRepository;
import com.foxcraft.meapi.corev2.repository.SubmissionGeoRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageImpl;
import org.springframework.data.domain.Pageable;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.UUID;

/** Raw data dumps are immutable: create, read and delete only. */
@Service("v2DataLogService")
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class DataLogService {
    private final DataLogRepository repository;
    private final SubmissionGeoRepository submissionRepository;
    private final ProjectService projectService;
    private final ProgramService programService;
    private final KpiOutcomeRepository outcomeRepository;
    private final ProjectKpiRepository projectKpiRepository;
    private final CoreV2Mapper mapper;
    private final AccessService access;
    private final OutcomeLineageRepository lineageRepository;

    /** Aggregate-only roles (partners, donors) never see raw data logs. */
    public Page<DataLogSummaryResponse> list(UUID projectId, UUID programId, String assetUid, Pageable pageable) {
        AccessScope scope = access.scope();
        if (scope.policy().aggregatesOnly()) {
            throw new AccessDeniedException("Raw data logs are not available to aggregate-only roles");
        }
        Set<UUID> visible = scope.projectIds();
        // the JPQL "in" needs a non-empty collection; a random id matches nothing
        Set<UUID> projects = visible == null || visible.isEmpty() ? Set.of(UUID.randomUUID()) : visible;
        return repository.findSummaries(projectId, programId, assetUid, visible == null, projects, pageable);
    }

    /**
     * One dump with its submissions. The submissions are individually identifiable
     * beneficiary records: without data:sensitive:view they are withheld (masked).
     */
    public DataLogResponse get(UUID id) {
        AccessScope scope = access.scope();
        if (scope.policy().aggregatesOnly()) {
            throw new AccessDeniedException("Raw data logs are not available to aggregate-only roles");
        }
        DataLog entity = find(id);
        requireRow(entity);
        DataLogResponse response = mapper.toResponse(entity);
        return scope.sensitiveAccess() ? response : response.withoutData();
    }

    /**
     * A page of a dump's submissions; with outcomeId only those the outcome was computed from.
     * Submissions are beneficiary records, so this needs data:sensitive:view like the dump itself.
     */
    public Page<Map<String, Object>> submissions(UUID id, UUID outcomeId, Pageable pageable) {
        AccessScope scope = access.scope();
        if (scope.policy().aggregatesOnly() || !scope.sensitiveAccess()) {
            throw new AccessDeniedException("Submissions need data:sensitive:view");
        }
        DataLog log = find(id);
        requireRow(log);
        List<Map<String, Object>> all = log.getData() == null ? List.of() : log.getData();
        if (outcomeId != null) {
            KpiOutcome outcome = outcomeRepository.findOne(CoreV2Specifications.visibleOutcomes(scope)
                    .and((root, query, cb) -> cb.equal(root.get("id"), outcomeId)))
                    .orElseThrow(() -> CoreV2Errors.notFound("KpiOutcome", outcomeId));
            List<OutcomeLineage> lineage = lineageRepository.findByOutcomeId(outcomeId);
            if (!lineage.isEmpty()) {
                // a mapped indicator: the pipeline recorded what it counted
                all = OutcomeSubmissions.counted(all, lineage.stream().flatMap(l -> l.getUnits().stream()).toList(), id);
            } else if (outcome.getProject() == null || outcome.getProgram() == null) {
                all = List.of();
            } else {
                List<Map<String, Object>> contributing = new ArrayList<>();
                for (ProjectKpi pk : projectKpiRepository.findByProjectIdAndProgramIdAndKpiId(
                        outcome.getProject().getId(), outcome.getProgram().getId(), outcome.getKpi().getId())) {
                    if (Objects.equals(pk.getAssetUid(), log.getAssetUid())) {
                        contributing.addAll(OutcomeSubmissions.contributing(all, pk, outcome));
                    }
                }
                all = contributing;
            }
        }
        int from = (int) Math.min(pageable.getOffset(), all.size());
        int to = Math.min(from + pageable.getPageSize(), all.size());
        return new PageImpl<>(all.subList(from, to), pageable, all.size());
    }

    @Transactional
    public DataLogResponse create(DataLogRequest request) {
        access.requireRow(request.programId(), request.projectId());
        DataLog entity = mapper.toEntity(request);
        entity.setProject(request.projectId() == null ? null : projectService.find(request.projectId()));
        entity.setProgram(request.programId() == null ? null : programService.find(request.programId()));
        entity.setSubmissionCount(request.data().size());
        return mapper.toResponse(repository.saveAndFlush(entity));
    }

    @Transactional
    public void delete(UUID id) {
        DataLog entity = find(id);
        requireRow(entity);
        submissionRepository.deleteByDataset(id); // the map must not keep points of a deleted dump
        repository.delete(entity);
    }

    private void requireRow(DataLog entity) {
        access.requireRow(entity.getProgram() == null ? null : entity.getProgram().getId(),
                entity.getProject() == null ? null : entity.getProject().getId());
    }

    private DataLog find(UUID id) {
        return repository.findById(id).orElseThrow(() -> CoreV2Errors.notFound("DataLog", id));
    }
}
