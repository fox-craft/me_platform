package com.foxcraft.meapi.corev2.service;

import com.foxcraft.meapi.auth.access.AccessService;
import com.foxcraft.meapi.corev2.dto.request.ActivityRequest;
import com.foxcraft.meapi.corev2.dto.response.ActivityResponse;
import com.foxcraft.meapi.corev2.dto.response.ActivitySummaryResponse;
import com.foxcraft.meapi.corev2.mapper.CoreV2Mapper;
import com.foxcraft.meapi.corev2.model.Activity;
import com.foxcraft.meapi.corev2.model.ActivityStatus;
import com.foxcraft.meapi.corev2.repository.ActivityRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.Collection;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.UUID;
import java.util.stream.Collectors;

/**
 * Project activities and the project progress derived from them. Reading needs access to
 * the project; writing needs projects:edit (projects:edit:own: activities the caller created,
 * or new ones on a project they can see).
 */
@Service("v2ActivityService")
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class ActivityService {
    private static final BigDecimal HUNDRED = BigDecimal.valueOf(100);

    private final ActivityRepository repository;
    private final ProjectService projectService;
    private final CoreV2Mapper mapper;
    private final AccessService access;
    private final UserRefService users;

    public List<ActivityResponse> list(UUID projectId) {
        access.requireProject(projectId);
        return repository.findByProject(projectId).stream().map(mapper::toResponse).toList();
    }

    public ActivitySummaryResponse summary(UUID projectId) {
        access.requireProject(projectId);
        return summarize(projectId, repository.findByProject(projectId));
    }

    /** Summaries for several projects at once (e.g. a projects list); projects the caller can't see are left out. */
    public Map<UUID, ActivitySummaryResponse> summaries(Collection<UUID> projectIds) {
        List<UUID> visible = projectIds.stream().distinct().filter(id -> access.scope().canSeeProject(id)).toList();
        if (visible.isEmpty()) {
            return Map.of();
        }
        Map<UUID, List<Activity>> byProject = repository.findByProjects(visible).stream()
                .collect(Collectors.groupingBy(a -> a.getProject().getId()));
        Map<UUID, ActivitySummaryResponse> result = new LinkedHashMap<>();
        visible.forEach(id -> result.put(id, summarize(id, byProject.getOrDefault(id, List.of()))));
        return result;
    }

    @Transactional
    public ActivityResponse create(UUID projectId, ActivityRequest request) {
        access.requireProject(projectId);
        Activity activity = new Activity();
        activity.setProject(projectService.find(projectId));
        return save(activity, request);
    }

    @Transactional
    public ActivityResponse update(UUID id, ActivityRequest request) {
        Activity activity = find(id);
        access.requireProject(activity.getProject().getId());
        access.requireEditable(activity, "projects:edit");
        return save(activity, request);
    }

    @Transactional
    public void delete(UUID id) {
        Activity activity = find(id);
        access.requireProject(activity.getProject().getId());
        access.requireEditable(activity, "projects:edit");
        repository.delete(activity);
    }

    private ActivityResponse save(Activity activity, ActivityRequest request) {
        if (request.startDate() != null && request.endDate() != null && request.endDate().isBefore(request.startDate())) {
            throw CoreV2Errors.badRequest("The end date is before the start date");
        }
        mapper.update(request, activity);
        if (request.assignedStaffIds() != null) {
            activity.setAssignedStaff(users.resolveAll(request.assignedStaffIds(), activity.getAssignedStaff()));
        }
        activity.setProgress(request.progress() == null ? BigDecimal.ZERO : request.progress());
        activity.setStatus(request.status() != null ? request.status() : defaultStatus(activity.getProgress()));
        if (activity.getStatus() == ActivityStatus.COMPLETED) {
            activity.setProgress(HUNDRED);
        }
        return mapper.toResponse(repository.saveAndFlush(activity));
    }

    private static ActivityStatus defaultStatus(BigDecimal progress) {
        if (progress.compareTo(HUNDRED) >= 0)
            return ActivityStatus.COMPLETED;
        return progress.signum() > 0 ? ActivityStatus.IN_PROGRESS : ActivityStatus.PLANNED;
    }

    /** Budget-weighted progress, earned value (Σ budget × % done) and spend over the non-cancelled activities. */
    static ActivitySummaryResponse summarize(UUID projectId, List<Activity> all) {
        List<Activity> activities = all.stream().filter(a -> a.getStatus() != ActivityStatus.CANCELLED).toList();
        BigDecimal budget = sum(activities.stream().map(Activity::getBudget).toList());
        BigDecimal spent = sum(activities.stream().map(Activity::getSpent).toList());
        BigDecimal earned = sum(activities.stream().map(Activity::earnedValue).toList());
        long completed = activities.stream().filter(a -> a.getStatus() == ActivityStatus.COMPLETED).count();

        BigDecimal progress;
        if (budget.signum() > 0) {
            progress = earned.multiply(HUNDRED).divide(budget, 2, RoundingMode.HALF_UP);
        } else if (!activities.isEmpty()) {
            progress = sum(activities.stream().map(Activity::getProgress).toList())
                    .divide(BigDecimal.valueOf(activities.size()), 2, RoundingMode.HALF_UP);
        } else {
            progress = BigDecimal.ZERO;
        }
        BigDecimal budgetUsed = budget.signum() > 0
                ? spent.multiply(HUNDRED).divide(budget, 2, RoundingMode.HALF_UP)
                : null;
        return new ActivitySummaryResponse(projectId, activities.size(), completed, budget, spent, earned,
                earned.subtract(spent), progress, budgetUsed);
    }

    private static BigDecimal sum(List<BigDecimal> values) {
        return values.stream().filter(Objects::nonNull).reduce(BigDecimal.ZERO, BigDecimal::add);
    }

    private Activity find(UUID id) {
        return repository.findById(id).orElseThrow(() -> CoreV2Errors.notFound("Activity", id));
    }
}
