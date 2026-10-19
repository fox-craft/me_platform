package com.foxcraft.meapi.corev2.api;

import com.foxcraft.meapi.corev2.dto.request.DataLogRequest;
import com.foxcraft.meapi.corev2.dto.response.DataLogResponse;
import com.foxcraft.meapi.corev2.dto.response.DataLogSummaryResponse;
import com.foxcraft.meapi.corev2.service.DataLogService;
import com.foxcraft.meapi.corev2.service.SubmissionService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.data.web.PageableDefault;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;
import java.util.UUID;

@RestController("v2DataLogController")
@RequestMapping("/v2/data-logs")
@RequiredArgsConstructor
public class DataLogController {
    private final DataLogService service;
    private final SubmissionService submissionService;

    /** Summaries only; fetch one by id for its data. */
    @GetMapping
    @PreAuthorize("@access.has('data:view')")
    public Page<DataLogSummaryResponse> list(@RequestParam(required = false) UUID projectId,
            @RequestParam(required = false) UUID programId,
            @RequestParam(required = false) String assetUid,
            @PageableDefault(size = 50, sort = "createdDate", direction = Sort.Direction.DESC) Pageable pageable) {
        return service.list(projectId, programId, assetUid, pageable);
    }

    /** The submissions are masked (data null, masked true) without data:sensitive:view. */
    @GetMapping("/{id}")
    @PreAuthorize("@access.has('data:view')")
    public DataLogResponse get(@PathVariable UUID id) {
        return service.get(id);
    }

    /**
     * A page of one dump's submissions (page/size). With outcomeId, only the submissions that
     * outcome was computed from. Needs data:sensitive:view as well.
     */
    @GetMapping("/{id}/submissions")
    @PreAuthorize("@access.has('data:view')")
    public Page<Map<String, Object>> submissions(@PathVariable UUID id, @RequestParam(required = false) UUID outcomeId,
            @PageableDefault(size = 25) Pageable pageable) {
        return service.submissions(id, outcomeId, pageable);
    }

    /**
     * One submission of a dump with the row the map is built from (project, program, KPIs,
     * admin areas, location, time) and its answers under {@code data}. submissionId is Kobo's
     * {@code _id} or {@code _uuid}; the map's point properties carry both with the datasetId.
     * Needs data:sensitive:view as well.
     */
    @GetMapping(value = "/{id}/submissions/{submissionId}", produces = MediaType.APPLICATION_JSON_VALUE)
    @PreAuthorize("@access.has('data:view')")
    public String submission(@PathVariable UUID id, @PathVariable String submissionId) {
        return submissionService.detail(id, submissionId);
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    @PreAuthorize("@access.has('data:ingest')")
    public DataLogResponse create(@Valid @RequestBody DataLogRequest request) {
        return service.create(request);
    }

    @DeleteMapping("/{id}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    @PreAuthorize("@access.has('data:delete')")
    public void delete(@PathVariable UUID id) {
        service.delete(id);
    }
}
