package com.foxcraft.meapi.corev2.api;

import com.foxcraft.meapi.corev2.dto.request.ActivityRequest;
import com.foxcraft.meapi.corev2.dto.response.ActivityResponse;
import com.foxcraft.meapi.corev2.dto.response.ActivitySummaryResponse;
import com.foxcraft.meapi.corev2.service.ActivityService;
import io.swagger.v3.oas.annotations.Operation;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;
import java.util.UUID;

/** Project activities: budget, spend and % done, from which project progress is derived. */
@RestController("v2ActivityController")
@RequiredArgsConstructor
public class ActivityController {
    private final ActivityService service;

    @GetMapping("/v2/projects/{projectId}/activities")
    @PreAuthorize("@access.has('projects:view')")
    public List<ActivityResponse> list(@PathVariable UUID projectId) {
        return service.list(projectId);
    }

    @GetMapping("/v2/projects/{projectId}/activities/summary")
    @Operation(summary = "Project progress (budget-weighted), earned value vs spend, from its activities")
    @PreAuthorize("@access.has('projects:view')")
    public ActivitySummaryResponse summary(@PathVariable UUID projectId) {
        return service.summary(projectId);
    }

    @GetMapping("/v2/projects/activity-summaries")
    @Operation(summary = "Activity summaries for several projects, keyed by project id")
    @PreAuthorize("@access.has('projects:view')")
    public Map<UUID, ActivitySummaryResponse> summaries(@RequestParam List<UUID> ids) {
        return service.summaries(ids);
    }

    @PostMapping("/v2/projects/{projectId}/activities")
    @ResponseStatus(HttpStatus.CREATED)
    @PreAuthorize("@access.hasAny('projects:edit', 'projects:edit:own')")
    public ActivityResponse create(@PathVariable UUID projectId, @Valid @RequestBody ActivityRequest request) {
        return service.create(projectId, request);
    }

    @PutMapping("/v2/activities/{id}")
    @PreAuthorize("@access.hasAny('projects:edit', 'projects:edit:own')")
    public ActivityResponse update(@PathVariable UUID id, @Valid @RequestBody ActivityRequest request) {
        return service.update(id, request);
    }

    @DeleteMapping("/v2/activities/{id}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    @PreAuthorize("@access.hasAny('projects:edit', 'projects:edit:own')")
    public void delete(@PathVariable UUID id) {
        service.delete(id);
    }
}
