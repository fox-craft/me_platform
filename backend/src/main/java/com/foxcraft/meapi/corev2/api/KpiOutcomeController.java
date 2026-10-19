package com.foxcraft.meapi.corev2.api;

import com.foxcraft.meapi.corev2.dto.request.KpiOutcomeRequest;
import com.foxcraft.meapi.corev2.dto.request.OutcomeFilter;
import com.foxcraft.meapi.corev2.dto.request.OutcomeStatusRequest;
import com.foxcraft.meapi.corev2.dto.response.KpiOutcomeResponse;
import com.foxcraft.meapi.corev2.service.KpiOutcomeService;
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

import java.util.List;
import java.util.Map;
import java.util.UUID;

@RestController("v2KpiOutcomeController")
@RequestMapping("/v2/outcomes")
@RequiredArgsConstructor
public class KpiOutcomeController {
    private final KpiOutcomeService service;

    /** outcomes:view (admin side) or dashboard:data:view (the dashboards' Data page). */
    @GetMapping
    @PreAuthorize("@access.hasAny('outcomes:view', 'dashboard:data:view')")
    public Page<KpiOutcomeResponse> list(OutcomeFilter filter,
            @PageableDefault(size = 50, sort = "period.year", direction = Sort.Direction.DESC) Pageable pageable) {
        return service.list(filter, pageable);
    }

    @GetMapping("/{id}")
    @PreAuthorize("@access.has('outcomes:view')")
    public KpiOutcomeResponse get(@PathVariable UUID id) {
        return service.get(id);
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    @PreAuthorize("@access.has('outcomes:enter')")
    public KpiOutcomeResponse create(@Valid @RequestBody KpiOutcomeRequest request) {
        return service.create(request);
    }

    /** outcomes:edit, or outcomes:edit:own for outcomes the caller entered (checked by the service). */
    @PutMapping("/{id}")
    @PreAuthorize("@access.hasAny('outcomes:edit', 'outcomes:edit:own')")
    public KpiOutcomeResponse update(@PathVariable UUID id, @Valid @RequestBody KpiOutcomeRequest request) {
        return service.update(id, request);
    }

    @DeleteMapping("/{id}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    @PreAuthorize("@access.hasAny('outcomes:delete', 'outcomes:validate', 'outcomes:approve')")
    public void delete(@PathVariable UUID id) {
        service.delete(List.of(id));
    }

    @DeleteMapping
    @ResponseStatus(HttpStatus.NO_CONTENT)
    @PreAuthorize("@access.hasAny('outcomes:delete', 'outcomes:validate', 'outcomes:approve')")
    public void deleteMany(@RequestBody List<UUID> ids) {
        service.delete(ids);
    }

    /** Review: marks the outcomes VERIFIED (approved for the dashboards) or FLAGGED. */
    @PostMapping("/verify")
    @PreAuthorize("@access.hasAny('outcomes:validate', 'outcomes:approve')")
    public List<KpiOutcomeResponse> verify(@Valid @RequestBody OutcomeStatusRequest request) {
        return service.verify(request);
    }

    @PostMapping("/recompute-trends")
    @PreAuthorize("@access.hasAny('outcomes:validate', 'targets:edit')")
    public Map<String, Integer> recomputeTrends(OutcomeFilter filter) {
        return Map.of("updated", service.recomputeTrends(filter));
    }
}
