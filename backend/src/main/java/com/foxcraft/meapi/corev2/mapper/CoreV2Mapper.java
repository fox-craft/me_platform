package com.foxcraft.meapi.corev2.mapper;

import com.foxcraft.meapi.auth.domain.User;
import com.foxcraft.meapi.corev2.dto.request.ActivityRequest;
import com.foxcraft.meapi.corev2.dto.request.DataLogRequest;
import com.foxcraft.meapi.corev2.dto.request.KpiOutcomeRequest;
import com.foxcraft.meapi.corev2.dto.request.KpiRequest;
import com.foxcraft.meapi.corev2.dto.request.ProgramRequest;
import com.foxcraft.meapi.corev2.dto.request.ProjectKpiRequest;
import com.foxcraft.meapi.corev2.dto.request.ProjectRequest;
import com.foxcraft.meapi.corev2.dto.request.TargetBaselineRequest;
import com.foxcraft.meapi.corev2.dto.response.ActivityResponse;
import com.foxcraft.meapi.corev2.dto.response.DataLogResponse;
import com.foxcraft.meapi.corev2.dto.response.KpiOutcomeResponse;
import com.foxcraft.meapi.corev2.dto.response.KpiResponse;
import com.foxcraft.meapi.corev2.dto.response.MinimalRef;
import com.foxcraft.meapi.corev2.dto.response.MinimalUser;
import com.foxcraft.meapi.corev2.dto.response.ProgramKpiResponse;
import com.foxcraft.meapi.corev2.dto.response.ProgramResponse;
import com.foxcraft.meapi.corev2.dto.response.ProjectKpiResponse;
import com.foxcraft.meapi.corev2.dto.response.ProjectResponse;
import com.foxcraft.meapi.corev2.dto.response.TargetBaselineResponse;
import com.foxcraft.meapi.corev2.model.Activity;
import com.foxcraft.meapi.corev2.model.DataLog;
import com.foxcraft.meapi.corev2.model.Kpi;
import com.foxcraft.meapi.corev2.model.KpiOutcome;
import com.foxcraft.meapi.corev2.model.KpiTargetBaseline;
import com.foxcraft.meapi.corev2.model.Program;
import com.foxcraft.meapi.corev2.model.ProgramKpi;
import com.foxcraft.meapi.corev2.model.Project;
import com.foxcraft.meapi.corev2.model.ProjectKpi;
import com.foxcraft.meapi.corev2.service.UserRefService;
import com.foxcraft.meapi.lib.AuditableEntity;
import com.foxcraft.meapi.lib.dto.AuditResponse;
import org.mapstruct.Mapper;
import org.mapstruct.Mapping;
import org.mapstruct.MappingTarget;

import java.util.Comparator;
import java.util.List;
import java.util.Set;

@Mapper(config = CoreV2MapperConfig.class)
public interface CoreV2Mapper {

    // ---- references & audit ----

    MinimalRef toRef(Kpi kpi);

    MinimalRef toRef(Program program);

    MinimalRef toRef(Project project);

    default MinimalUser toUser(User user) {
        return user == null ? null
                : new MinimalUser(user.getId(),
                        UserRefService.name(user.getFirstName(), user.getLastName(), user.getEmail()));
    }

    /** By name, so the staff of an activity always list in the same order. */
    default List<MinimalUser> toUsers(Set<User> users) {
        return users == null ? List.of()
                : users.stream().map(this::toUser)
                        .sorted(Comparator.comparing(MinimalUser::name, String.CASE_INSENSITIVE_ORDER)).toList();
    }

    default AuditResponse toAudit(AuditableEntity entity) {
        return new AuditResponse(entity.getCreatedBy(), entity.getCreatedDate(),
                entity.getLastModifiedBy(), entity.getLastModifiedDate());
    }

    // ---- Kpi / Program / Project ----

    @Mapping(target = "audit", source = "entity")
    @Mapping(target = "sourceEntityId", source = "source.id")
    @Mapping(target = "sourceEntityName", source = "source.name")
    KpiResponse toResponse(Kpi entity);

    // the source tenant is resolved (and checked) by KpiService
    @Mapping(target = "source", ignore = true)
    Kpi toEntity(KpiRequest request);

    @Mapping(target = "source", ignore = true)
    void update(KpiRequest request, @MappingTarget Kpi entity);

    @Mapping(target = "audit", source = "entity")
    ProgramResponse toResponse(Program entity);

    // tenant ownership, links and users are set by the services, which check them against the caller's access

    @Mapping(target = "ownerEntityId", ignore = true)
    @Mapping(target = "manager", ignore = true)
    Program toEntity(ProgramRequest request);

    @Mapping(target = "ownerEntityId", ignore = true)
    @Mapping(target = "manager", ignore = true)
    void update(ProgramRequest request, @MappingTarget Program entity);

    @Mapping(target = "audit", source = "entity")
    ProjectResponse toResponse(Project entity);

    @Mapping(target = "ownerEntityId", ignore = true)
    @Mapping(target = "linkedEntityIds", ignore = true)
    @Mapping(target = "programIds", ignore = true)
    @Mapping(target = "manager", ignore = true)
    Project toEntity(ProjectRequest request);

    @Mapping(target = "ownerEntityId", ignore = true)
    @Mapping(target = "linkedEntityIds", ignore = true)
    @Mapping(target = "programIds", ignore = true)
    @Mapping(target = "manager", ignore = true)
    void update(ProjectRequest request, @MappingTarget Project entity);

    // ---- ProgramKpi / ProjectKpi ----

    ProgramKpiResponse toResponse(ProgramKpi entity);

    @Mapping(target = "audit", source = "entity")
    @Mapping(target = "effectiveDisaggregatorConfig", expression = "java(entity.effectiveDisaggregatorConfig())")
    ProjectKpiResponse toResponse(ProjectKpi entity);

    @Mapping(target = "project", ignore = true)
    @Mapping(target = "program", ignore = true)
    @Mapping(target = "kpi", ignore = true)
    void update(ProjectKpiRequest request, @MappingTarget ProjectKpi entity);

    // ---- KpiOutcome / KpiTargetBaseline ----

    @Mapping(target = "audit", source = "entity")
    KpiOutcomeResponse toResponse(KpiOutcome entity);

    @Mapping(target = "kpi", ignore = true)
    @Mapping(target = "program", ignore = true)
    @Mapping(target = "project", ignore = true)
    @Mapping(target = "trend", ignore = true)
    @Mapping(target = "onTrack", ignore = true)
    @Mapping(target = "status", ignore = true)
    @Mapping(target = "verifiedBy", ignore = true)
    @Mapping(target = "verifiedDate", ignore = true)
    @Mapping(target = "flaggedBy", ignore = true)
    @Mapping(target = "flaggedDate", ignore = true)
    @Mapping(target = "approvedBy", ignore = true)
    @Mapping(target = "approvedDate", ignore = true)
    @Mapping(target = "numerator", ignore = true)
    @Mapping(target = "denominator", ignore = true)
    @Mapping(target = "pendingValue", ignore = true)
    void update(KpiOutcomeRequest request, @MappingTarget KpiOutcome entity);

    @Mapping(target = "audit", source = "entity")
    TargetBaselineResponse toResponse(KpiTargetBaseline entity);

    @Mapping(target = "kpi", ignore = true)
    @Mapping(target = "program", ignore = true)
    @Mapping(target = "project", ignore = true)
    void update(TargetBaselineRequest request, @MappingTarget KpiTargetBaseline entity);

    // ---- Activity ----

    @Mapping(target = "audit", source = "entity")
    @Mapping(target = "projectId", source = "project.id")
    @Mapping(target = "earnedValue", expression = "java(entity.earnedValue())")
    @Mapping(target = "costVariance", expression = "java(entity.costVariance())")
    ActivityResponse toResponse(Activity entity);

    @Mapping(target = "project", ignore = true)
    @Mapping(target = "progress", ignore = true)
    @Mapping(target = "status", ignore = true)
    @Mapping(target = "assignedStaff", ignore = true)
    void update(ActivityRequest request, @MappingTarget Activity entity);

    // ---- DataLog ----

    @Mapping(target = "audit", source = "entity")
    @Mapping(target = "masked", constant = "false")
    DataLogResponse toResponse(DataLog entity);

    @Mapping(target = "project", ignore = true)
    @Mapping(target = "program", ignore = true)
    @Mapping(target = "submissionCount", ignore = true)
    DataLog toEntity(DataLogRequest request);
}
