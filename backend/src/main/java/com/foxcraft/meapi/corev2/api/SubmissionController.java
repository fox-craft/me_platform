package com.foxcraft.meapi.corev2.api;

import java.util.List;
import com.foxcraft.meapi.corev2.dto.response.SubmissionProgramCount;
import com.foxcraft.meapi.corev2.dto.request.OutcomeFilter;
import com.foxcraft.meapi.corev2.service.SubmissionService;
import lombok.RequiredArgsConstructor;
import org.springframework.http.CacheControl;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.time.Duration;

/**
 * Kobo submissions as map layers. They take the platform's OutcomeFilter as query params
 * (repeat a param for several values); the fields that describe a submission apply: kpiId,
 * programId, projectId, year, quarter, month (of the submission time), admin0En, region and
 * admin1En. The rest of the filter is ignored.
 */
@RestController("v2SubmissionController")
@RequestMapping("/v2/submissions")
@RequiredArgsConstructor
public class SubmissionController {
    static final MediaType MVT = MediaType.parseMediaType("application/vnd.mapbox-vector-tile");

    private final SubmissionService service;

    /**
     * Submission points as a Mapbox Vector Tile (layer "submissions", one Point feature per
     * submission; properties id, dataset_id, submission_id, submission_uuid, submission_time,
     * project_id/_code, program_id/_code, kpi_id/_code, admin0_en, region,
     * admin1_en, admin2_en). XYZ tile scheme. 204 when the tile is empty.
     */
    @GetMapping(value = "/tiles/{z}/{x}/{y}.mvt", produces = "application/vnd.mapbox-vector-tile")
    @PreAuthorize("@access.has('dashboard:map:view')")
    public ResponseEntity<byte[]> tile(@PathVariable int z, @PathVariable int x, @PathVariable int y,
            OutcomeFilter filter) {
        byte[] tile = service.tile(z, x, y, filter);
        if (tile.length == 0) {
            return ResponseEntity.noContent().build();
        }
        return ResponseEntity.ok()
                .contentType(MVT)
                .cacheControl(CacheControl.maxAge(Duration.ofMinutes(5)).cachePrivate())
                .body(tile);
    }

    /** The programs of the submissions the map shows, with how many each has: the map legend. */
    @GetMapping(value = "/programs", produces = MediaType.APPLICATION_JSON_VALUE)
    @PreAuthorize("@access.has('dashboard:map:view')")
    public List<SubmissionProgramCount> programs(OutcomeFilter filter) {
        return service.programCounts(filter);
    }

    /**
     * Submission points as a GeoJSON FeatureCollection ([lon, lat], WGS 84), ready for
     * react-leaflet's {@code <GeoJSON data={...}/>}; properties id, datasetId, submissionId,
     * submissionUuid, submissionTime, projectId/Code, programId/Code, kpiId, kpiCode, admin0En, region,
     * admin1En, admin2En. bbox "west,south,east,north" (map.getBounds().toBBoxString()) limits
     * it to the visible map.
     */
    @GetMapping(value = "/geojson", produces = MediaType.APPLICATION_JSON_VALUE)
    @PreAuthorize("@access.has('dashboard:map:view')")
    public String geoJson(OutcomeFilter filter, @RequestParam(required = false) String bbox) {
        return service.geoJson(filter, bbox);
    }
}
