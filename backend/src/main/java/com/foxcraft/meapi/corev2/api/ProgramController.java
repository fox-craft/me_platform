package com.foxcraft.meapi.corev2.api;

import com.foxcraft.meapi.corev2.dto.request.ProgramRequest;
import com.foxcraft.meapi.corev2.dto.response.ProgramResponse;
import com.foxcraft.meapi.corev2.service.ProgramService;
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

@RestController("v2ProgramController")
@RequestMapping("/v2/programs")
@RequiredArgsConstructor
public class ProgramController {
    private final ProgramService service;

    @GetMapping
    @PreAuthorize("@access.has('programs:view')")
    public Page<ProgramResponse> list(@RequestParam(required = false) String search,
            @PageableDefault(size = 50, sort = "code") Pageable pageable) {
        return service.list(search, pageable);
    }

    @GetMapping("/{id}")
    @PreAuthorize("@access.has('programs:view')")
    public ProgramResponse get(@PathVariable UUID id) {
        return service.get(id);
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    @PreAuthorize("@access.has('programs:create')")
    public ProgramResponse create(@Valid @RequestBody ProgramRequest request) {
        return service.create(request);
    }

    @PutMapping("/{id}")
    @PreAuthorize("@access.has('programs:edit')")
    public ProgramResponse update(@PathVariable UUID id, @Valid @RequestBody ProgramRequest request) {
        return service.update(id, request);
    }

    @DeleteMapping("/{id}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    @PreAuthorize("@access.has('programs:delete')")
    public void delete(@PathVariable UUID id) {
        service.delete(id);
    }
}
