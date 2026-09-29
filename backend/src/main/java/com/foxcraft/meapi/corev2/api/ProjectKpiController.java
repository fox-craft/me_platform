package com.foxcraft.meapi.corev2.api;

import com.foxcraft.meapi.corev2.dto.request.ProjectKpiFilter;
import com.foxcraft.meapi.corev2.dto.request.ProjectKpiRequest;
import com.foxcraft.meapi.corev2.dto.response.ProjectKpiResponse;
import com.foxcraft.meapi.corev2.service.ProjectKpiService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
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
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import java.util.UUID;

@RestController("v2ProjectKpiController")
@RequestMapping("/v2/project-kpis")
@RequiredArgsConstructor
public class ProjectKpiController {
    private final ProjectKpiService service;

    @GetMapping
    @PreAuthorize("@access.has('mappings:view')")
    public Page<ProjectKpiResponse> list(ProjectKpiFilter filter,
            @PageableDefault(size = 50, sort = "createdDate", direction = Sort.Direction.DESC) Pageable pageable) {
        return service.list(filter, pageable);
    }

    @GetMapping("/{id}")
    @PreAuthorize("@access.has('mappings:view')")
    public ProjectKpiResponse get(@PathVariable UUID id) {
        return service.get(id);
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    @PreAuthorize("@access.has('mappings:edit')")
    public ProjectKpiResponse create(@Valid @RequestBody ProjectKpiRequest request) {
        return service.create(request);
    }

    @PutMapping("/{id}")
    @PreAuthorize("@access.has('mappings:edit')")
    public ProjectKpiResponse update(@PathVariable UUID id, @Valid @RequestBody ProjectKpiRequest request) {
        return service.update(id, request);
    }

    @DeleteMapping("/{id}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    @PreAuthorize("@access.has('mappings:edit')")
    public void delete(@PathVariable UUID id) {
        service.delete(id);
    }
}
