package com.foxcraft.meapi.corev2.api;

import com.foxcraft.meapi.corev2.dto.request.ProjectRequest;
import com.foxcraft.meapi.corev2.dto.response.ProjectResponse;
import com.foxcraft.meapi.corev2.service.ProjectService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.web.PageableDefault;
import org.springframework.http.HttpStatus;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import java.util.Set;
import java.util.UUID;

@RestController("v2ProjectController")
@RequestMapping("/v2/projects")
@RequiredArgsConstructor
public class ProjectController {
    private final ProjectService service;

    @GetMapping
    @PreAuthorize("@access.has('projects:view')")
    public Page<ProjectResponse> list(@RequestParam(required = false) String search,
            @PageableDefault(size = 50, sort = "code") Pageable pageable) {
        return service.list(search, pageable);
    }

    @GetMapping("/{id}")
    @PreAuthorize("@access.has('projects:view')")
    public ProjectResponse get(@PathVariable UUID id) {
        return service.get(id);
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    @PreAuthorize("@access.has('projects:create')")
    public ProjectResponse create(@Valid @RequestBody ProjectRequest request) {
        return service.create(request);
    }

    /** projects:edit, or projects:edit:own for projects the caller created (checked by the service). */
    @PutMapping("/{id}")
    @PreAuthorize("@access.hasAny('projects:edit', 'projects:edit:own')")
    public ProjectResponse update(@PathVariable UUID id, @Valid @RequestBody ProjectRequest request) {
        return service.update(id, request);
    }

    /** Replaces the partner/donor tenants whose users see this project's data. */
    @PutMapping("/{id}/entities")
    @PreAuthorize("@access.hasAny('projects:edit', 'projects:edit:own')")
    public ProjectResponse setLinkedEntities(@PathVariable UUID id, @RequestBody Set<UUID> entityIds) {
        return service.setLinkedEntities(id, entityIds);
    }

    @DeleteMapping("/{id}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    @PreAuthorize("@access.has('projects:delete')")
    public void delete(@PathVariable UUID id) {
        service.delete(id);
    }
}
