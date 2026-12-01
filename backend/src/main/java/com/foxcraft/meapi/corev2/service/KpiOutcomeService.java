package com.foxcraft.meapi.corev2.service;

import java.math.BigDecimal;
import com.foxcraft.meapi.auth.access.AccessScope;
import com.foxcraft.meapi.auth.access.AccessService;
import com.foxcraft.meapi.corev2.dto.request.KpiOutcomeRequest;
import com.foxcraft.meapi.corev2.dto.request.OutcomeFilter;
import com.foxcraft.meapi.corev2.dto.request.OutcomeStatusRequest;
import com.foxcraft.meapi.corev2.dto.response.KpiOutcomeResponse;
import com.foxcraft.meapi.corev2.mapper.CoreV2Mapper;
import com.foxcraft.meapi.corev2.model.KpiOutcome;
import com.foxcraft.meapi.corev2.model.OutcomeStatus;
import com.foxcraft.meapi.corev2.repository.CoreV2Specifications;
import com.foxcraft.meapi.corev2.repository.KpiOutcomeRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.AuditorAware;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;
import java.util.UUID;

/**
 * Outcomes are read within the caller's access scope (see CoreV2Specifications#visibleOutcomes)
 * and written only for programs/projects in it. Workflow: UNVERIFIED -> VERIFIED (approved for the
 * dashboards, and the only outcomes publishedOnly roles see) or FLAGGED; rejecting soft deletes.
 */
@Service("v2KpiOutcomeService")
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class KpiOutcomeService {
    private final KpiOutcomeRepository repository;
    private final KpiService kpiService;
    private final ProgramService programService;
    private final ProjectService projectService;
    private final TrendCalculator trendCalculator;
    private final AuditorAware<String> auditorAware;
    private final CoreV2Mapper mapper;
    private final AccessService access;

    public Page<KpiOutcomeResponse> list(OutcomeFilter filter, Pageable pageable) {
        AccessScope scope = access.scope();
        return repository.findAll(CoreV2Specifications.outcomes(filter)
                .and(CoreV2Specifications.visibleOutcomes(scope)), pageable)
                .map(o -> toResponse(o, scope));
    }

    public KpiOutcomeResponse get(UUID id) {
        AccessScope scope = access.scope();
        KpiOutcome outcome = repository.findOne(CoreV2Specifications.visibleOutcomes(scope)
                .and((root, query, cb) -> cb.equal(root.get("id"), id)))
                .orElseThrow(() -> CoreV2Errors.notFound("KpiOutcome", id));
        return toResponse(outcome, scope);
    }

    @Transactional
    public KpiOutcomeResponse create(KpiOutcomeRequest request) {
        return save(new KpiOutcome(), request);
    }

    /**
     * Verified outcomes are locked; delete and re-create to correct one.
     * Needs outcomes:edit, or outcomes:edit:own for an outcome the caller entered.
     */
    @Transactional
    public KpiOutcomeResponse update(UUID id, KpiOutcomeRequest request) {
        KpiOutcome entity = find(id);
        requireRow(entity);
        access.requireEditable(entity, "outcomes:edit");
        if (entity.getStatus() == OutcomeStatus.VERIFIED) {
            throw CoreV2Errors.conflict("Verified outcomes cannot be edited");
        }
        return save(entity, request);
    }

    /**
     * Review decision: VERIFIED (approved for use on the dashboards) or FLAGGED, with the matching
     * audit fields filled in and the other decision's cleared. Outcomes already in the status are
     * left as they are.
     */
    @Transactional
    public List<KpiOutcomeResponse> verify(OutcomeStatusRequest request) {
        OutcomeStatus status = request.status();
        if (status != OutcomeStatus.VERIFIED && status != OutcomeStatus.FLAGGED) {
            throw CoreV2Errors.badRequest("Outcomes can only be marked VERIFIED or FLAGGED, not " + status);
        }
        String reviewer = auditorAware.getCurrentAuditor().orElse("system");
        LocalDateTime now = LocalDateTime.now();
        List<KpiOutcome> outcomes = findAll(request.ids());
        outcomes.forEach(this::requireRow);
        outcomes.stream().filter(o -> o.getStatus() != status).forEach(o -> {
            o.setStatus(status);
            o.setPendingValue(null); // a new review decision is about the value as it stands
            boolean verified = status == OutcomeStatus.VERIFIED;
            o.setVerifiedBy(verified ? reviewer : null);
            o.setVerifiedDate(verified ? now : null);
            o.setFlaggedBy(verified ? null : reviewer);
            o.setFlaggedDate(verified ? null : now);
        });
        return repository.saveAllAndFlush(outcomes).stream().map(mapper::toResponse).toList();
    }

    /** Rejects outcomes: soft deleted, whatever their status. */
    @Transactional
    public void delete(List<UUID> ids) {
        List<KpiOutcome> outcomes = findAll(ids);
        outcomes.forEach(this::requireRow);
        repository.deleteAll(outcomes);
    }

    /** Re-derives trend/onTrack after targets or baselines change. Returns the number of outcomes updated. */
    @Transactional
    public int recomputeTrends(OutcomeFilter filter) {
        List<KpiOutcome> outcomes = repository.findAll(CoreV2Specifications.outcomes(filter)
                .and(CoreV2Specifications.visibleMeasurements(access.scope())));
        outcomes.forEach(trendCalculator::apply);
        repository.saveAll(outcomes);
        return outcomes.size();
    }

    private KpiOutcomeResponse save(KpiOutcome entity, KpiOutcomeRequest request) {
        access.requireRow(request.programId(), request.projectId());
        BigDecimal before = entity.getValue();
        mapper.update(request, entity);
        if (before == null || entity.getValue() == null || before.compareTo(entity.getValue()) != 0) {
            // a corrected value no longer has the parts it was computed from
            entity.setNumerator(null);
            entity.setDenominator(null);
        }
        entity.setKpi(kpiService.find(request.kpiId()));
        entity.setProgram(request.programId() == null ? null : programService.find(request.programId()));
        entity.setProject(request.projectId() == null ? null : projectService.find(request.projectId()));
        trendCalculator.apply(entity);
        return mapper.toResponse(repository.saveAndFlush(entity));
    }

    private KpiOutcomeResponse toResponse(KpiOutcome outcome, AccessScope scope) {
        KpiOutcomeResponse response = mapper.toResponse(outcome);
        return scope.policy().aggregatesOnly() ? response.aggregated() : response;
    }

    private void requireRow(KpiOutcome outcome) {
        access.requireRow(outcome.getProgram() == null ? null : outcome.getProgram().getId(),
                outcome.getProject() == null ? null : outcome.getProject().getId());
    }

    private List<KpiOutcome> findAll(List<UUID> ids) {
        List<KpiOutcome> outcomes = repository.findAllById(ids);
        if (outcomes.size() != ids.stream().distinct().count()) {
            List<UUID> found = outcomes.stream().map(KpiOutcome::getId).toList();
            UUID missing = ids.stream().filter(id -> !found.contains(id)).findFirst().orElse(null);
            throw CoreV2Errors.notFound("KpiOutcome", missing);
        }
        return outcomes;
    }

    private KpiOutcome find(UUID id) {
        return repository.findById(id).orElseThrow(() -> CoreV2Errors.notFound("KpiOutcome", id));
    }
}
