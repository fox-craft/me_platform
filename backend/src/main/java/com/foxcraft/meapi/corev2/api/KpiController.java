package com.foxcraft.meapi.corev2.api;

import com.foxcraft.meapi.corev2.dto.request.KpiRequest;
import com.foxcraft.meapi.corev2.dto.response.KpiResponse;
import com.foxcraft.meapi.corev2.service.KpiService;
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

import java.util.UUID;

@RestController("v2KpiController")
@RequestMapping("/v2/kpis")
@RequiredArgsConstructor
public class KpiController {
    private final KpiService service;

    @GetMapping
    @PreAuthorize("@access.has('kpis:view')")
    public Page<KpiResponse> list(@RequestParam(required = false) String search,
            @PageableDefault(size = 50, sort = "code") Pageable pageable) {
        return service.list(search, pageable);
    }

    @GetMapping("/{id}")
    @PreAuthorize("@access.has('kpis:view')")
    public KpiResponse get(@PathVariable UUID id) {
        return service.get(id);
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    @PreAuthorize("@access.has('kpis:create')")
    public KpiResponse create(@Valid @RequestBody KpiRequest request) {
        return service.create(request);
    }

    @PutMapping("/{id}")
    @PreAuthorize("@access.has('kpis:edit')")
    public KpiResponse update(@PathVariable UUID id, @Valid @RequestBody KpiRequest request) {
        return service.update(id, request);
    }

    @DeleteMapping("/{id}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    @PreAuthorize("@access.has('kpis:delete')")
    public void delete(@PathVariable UUID id) {
        service.delete(id);
    }
}
