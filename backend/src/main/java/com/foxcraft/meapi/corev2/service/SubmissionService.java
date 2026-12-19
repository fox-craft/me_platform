package com.foxcraft.meapi.corev2.service;

import com.foxcraft.meapi.corev2.dto.response.SubmissionProgramCount;
import com.foxcraft.meapi.auth.access.AccessScope;
import com.foxcraft.meapi.auth.access.AccessService;
import com.foxcraft.meapi.corev2.dto.request.OutcomeFilter;
import com.foxcraft.meapi.corev2.repository.SubmissionGeoRepository;
import com.foxcraft.meapi.corev2.repository.SubmissionGeoRepository.Detail;
import com.foxcraft.meapi.lib.Quarter;
import lombok.RequiredArgsConstructor;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.UUID;

/** Submissions on the map (vector tiles, GeoJSON) and one submission's detail. */
@Service("v2SubmissionService")
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class SubmissionService {
    static final int MAX_ZOOM = 22;

    private final SubmissionGeoRepository repository;
    private final AccessService access;

    /** Vector tile z/x/y of submission points; the platform's OutcomeFilter narrows them. */
    public byte[] tile(int z, int x, int y, OutcomeFilter filter) {
        requireIndividualRecords();
        if (z < 0 || z > MAX_ZOOM) {
            throw CoreV2Errors.badRequest("Zoom must be between 0 and " + MAX_ZOOM + ": " + z);
        }
        long tiles = 1L << z;
        if (x < 0 || x >= tiles || y < 0 || y >= tiles) {
            throw CoreV2Errors.badRequest(String.format("Tile %d/%d/%d is outside the zoom level's grid", z, x, y));
        }
        return repository.tile(z, x, y, toFilter(filter));
    }

    /**
     * Submission points as a GeoJSON FeatureCollection. bbox is "west,south,east,north" in
     * degrees, as Leaflet's LatLngBounds.toBBoxString() gives it.
     */
    public String geoJson(OutcomeFilter filter, String bbox) {
        requireIndividualRecords();
        return repository.geoJson(toFilter(filter), parseBbox(bbox));
    }

    /** Per program, how many submissions the map shows under the filter (the legend's entries). */
    public List<SubmissionProgramCount> programCounts(OutcomeFilter filter) {
        requireIndividualRecords();
        return repository.programCounts(toFilter(filter));
    }

    /**
     * Which of the filter's fields apply to a submission: KPIs, programs, projects, the period
     * of its submission time and its admin areas. Outcome-only fields (disaggregate, status,
     * onTrack, dataset, KPI code) don't. The caller's projects and donor-KPI policy are added.
     */
    /** Each point is one survey record (a respondent's location): aggregates-only roles never get them. */
    private void requireIndividualRecords() {
        if (access.scope().policy().aggregatesOnly()) {
            throw new AccessDeniedException("Individual submissions are not available to aggregate-only roles");
        }
    }

    private SubmissionGeoRepository.Filter toFilter(OutcomeFilter f) {
        AccessScope scope = access.scope();
        return new SubmissionGeoRepository.Filter(
                f.kpiId(), f.programId(), f.projectId(), f.year(), quarters(f.quarter()), f.month(),
                f.admin0En(), f.region(), f.admin1En(), scope.policy().donorKpisOnly(), scope.projectIds());
    }

    private static List<Integer> quarters(List<Quarter> quarters) {
        return quarters == null ? null : quarters.stream().map(q -> q.ordinal() + 1).toList();
    }

    /** The submission's row (where, when, which KPIs) with its answers; needs data:sensitive:view. */
    public String detail(UUID datasetId, String submissionId) {
        AccessScope scope = access.scope();
        if (scope.policy().aggregatesOnly() || !scope.sensitiveAccess()) {
            throw new AccessDeniedException("Submissions need data:sensitive:view");
        }
        Detail detail = repository.detail(datasetId, submissionId).orElseThrow(
                () -> CoreV2Errors.notFound("Submission " + submissionId + " of data log", datasetId));
        access.requireRow(detail.programId(), detail.projectId());
        return detail.json();
    }

    static double[] parseBbox(String bbox) {
        if (bbox == null || bbox.isBlank()) {
            return null;
        }
        String[] parts = bbox.split(",");
        if (parts.length != 4) {
            throw CoreV2Errors.badRequest("bbox must be west,south,east,north: " + bbox);
        }
        double[] box = new double[4];
        try {
            for (int i = 0; i < 4; i++) {
                box[i] = Double.parseDouble(parts[i].trim());
            }
        } catch (NumberFormatException e) {
            throw CoreV2Errors.badRequest("bbox must be four numbers west,south,east,north: " + bbox);
        }
        // Leaflet's bounds run past ±180 when the map is panned around the world
        box[0] = Math.max(-180, box[0]);
        box[2] = Math.min(180, box[2]);
        box[1] = Math.max(-90, box[1]);
        box[3] = Math.min(90, box[3]);
        if (box[0] >= box[2] || box[1] >= box[3]) {
            throw CoreV2Errors.badRequest("bbox must have west < east and south < north: " + bbox);
        }
        return box;
    }
}
