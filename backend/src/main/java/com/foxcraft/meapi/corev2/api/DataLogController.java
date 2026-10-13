package com.foxcraft.meapi.corev2.api;

import com.foxcraft.meapi.corev2.dto.request.DataLogRequest;
import com.foxcraft.meapi.corev2.dto.response.DataLogResponse;
import com.foxcraft.meapi.corev2.dto.response.DataLogSummaryResponse;
import com.foxcraft.meapi.corev2.service.DataLogService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.data.web.PageableDefault;
import org.springframework.http.CacheControl;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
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

import java.time.Duration;
import java.util.Map;
import java.util.UUID;

@RestController("v2DataLogController")
@RequestMapping("/v2/data-logs")
@RequiredArgsConstructor
public class DataLogController {
    static final MediaType MVT = MediaType.parseMediaType("application/vnd.mapbox-vector-tile");

    private final DataLogService service;

    /** Summaries only; fetch one by id for its data. */
    @GetMapping
    @PreAuthorize("@access.has('data:view')")
    public Page<DataLogSummaryResponse> list(@RequestParam(required = false) UUID projectId,
            @RequestParam(required = false) UUID programId,
            @RequestParam(required = false) String assetUid,
            @PageableDefault(size = 50, sort = "createdDate", direction = Sort.Direction.DESC) Pageable pageable) {
        return service.list(projectId, programId, assetUid, pageable);
    }

    /**
     * Data log geopoints as a Mapbox Vector Tile (layer "data_logs", one MultiPoint
     * feature per data_log, properties id, project_id/_code, program_id/_code,
     * asset_uid, submission_count, created_date). XYZ tile scheme. Only the latest
     * dump of each project asset unless latestOnly=false, since older dumps repeat
     * the same submissions. 204 when the tile is empty.
     */
    /**
     * Submission points as a GeoJSON FeatureCollection, ready for react-leaflet's
     * {@code <GeoJSON data={...}/>}: one Point feature per submission ([lon, lat], WGS 84),
     * properties dataLogId, pointIndex, projectId/Code, programId/Code, assetUid,
     * submissionCount, createdDate. All filters optional; bbox "west,south,east,north"
     * (map.getBounds().toBBoxString()) limits it to the visible map. Only the latest dump
     * of each project asset unless latestOnly=false.
     */
    @GetMapping(value = "/geojson", produces = MediaType.APPLICATION_JSON_VALUE)
    @PreAuthorize("@access.has('dashboard:map:view')")
    public String geoJson(@RequestParam(required = false) UUID projectId,
            @RequestParam(required = false) UUID programId,
            @RequestParam(required = false) String assetUid,
            @RequestParam(defaultValue = "true") boolean latestOnly,
            @RequestParam(required = false) String bbox) {
        return service.geoJson(projectId, programId, assetUid, latestOnly, bbox);
    }

    @GetMapping(value = "/tiles/{z}/{x}/{y}.mvt", produces = "application/vnd.mapbox-vector-tile")
    @PreAuthorize("@access.has('dashboard:map:view')")
    public ResponseEntity<byte[]> tile(@PathVariable int z, @PathVariable int x, @PathVariable int y,
            @RequestParam(required = false) UUID projectId,
            @RequestParam(required = false) UUID programId,
            @RequestParam(required = false) String assetUid,
            @RequestParam(defaultValue = "true") boolean latestOnly) {
        byte[] tile = service.tile(z, x, y, projectId, programId, assetUid, latestOnly);
        if (tile.length == 0) {
            return ResponseEntity.noContent().build();
        }
        return ResponseEntity.ok()
                .contentType(MVT)
                .cacheControl(CacheControl.maxAge(Duration.ofMinutes(5)).cachePrivate())
                .body(tile);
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
