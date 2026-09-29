package com.foxcraft.meapi.corev2.api;

import com.foxcraft.meapi.corev2.dto.request.TargetBaselineFilter;
import com.foxcraft.meapi.corev2.dto.request.TargetBaselineRequest;
import com.foxcraft.meapi.corev2.dto.response.TargetBaselineResponse;
import com.foxcraft.meapi.corev2.service.TargetBaselineService;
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

@RestController("v2TargetBaselineController")
@RequestMapping("/v2/targets-baselines")
@RequiredArgsConstructor
public class TargetBaselineController {
    private final TargetBaselineService service;

    @GetMapping
    @PreAuthorize("@access.has('targets:view')")
    public Page<TargetBaselineResponse> list(TargetBaselineFilter filter,
            @PageableDefault(size = 50, sort = "period.year", direction = Sort.Direction.DESC) Pageable pageable) {
        return service.list(filter, pageable);
    }

    @GetMapping("/{id}")
    @PreAuthorize("@access.has('targets:view')")
    public TargetBaselineResponse get(@PathVariable UUID id) {
        return service.get(id);
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    @PreAuthorize("@access.has('targets:enter')")
    public TargetBaselineResponse create(@Valid @RequestBody TargetBaselineRequest request) {
        return service.create(request);
    }

    @PutMapping("/{id}")
    @PreAuthorize("@access.hasAny('targets:edit', 'targets:edit:own')")
    public TargetBaselineResponse update(@PathVariable UUID id, @Valid @RequestBody TargetBaselineRequest request) {
        return service.update(id, request);
    }

    @DeleteMapping("/{id}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    @PreAuthorize("@access.has('targets:delete')")
    public void delete(@PathVariable UUID id) {
        service.delete(id);
    }
}
