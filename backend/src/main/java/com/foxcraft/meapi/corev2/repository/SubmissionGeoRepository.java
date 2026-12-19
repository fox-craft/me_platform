package com.foxcraft.meapi.corev2.repository;

import com.foxcraft.meapi.corev2.dto.response.SubmissionProgramCount;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.event.EventListener;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;

/**
 * Submission geometries for maps, built by PostGIS: Mapbox Vector Tiles (ST_AsMVT, one Point
 * feature per submission in layer {@value #LAYER}, web mercator z/x/y) and GeoJSON. Every
 * filter is optional; an empty list means "any".
 */
@Slf4j
@Repository("v2SubmissionGeoRepository")
@RequiredArgsConstructor
public class SubmissionGeoRepository {
    public static final String LAYER = "submissions";
    static final int EXTENT = 4096;
    static final int BUFFER = 64;

    /**
     * What the map shows. Empty lists don't filter. quarters are 1-4, months 1-12 (UTC, of the
     * submission time); visibleProjects null means every project; donorKpisOnly keeps only
     * submissions reporting a donor-relevant KPI.
     */
    public record Filter(List<UUID> kpiIds, List<UUID> programIds, List<UUID> projectIds, List<Integer> years,
            List<Integer> quarters, List<Integer> months, List<String> admin0En, List<String> region,
            List<String> admin1En, boolean donorKpisOnly, Set<UUID> visibleProjects) {
    }

    /** A submission's owner, for access checks, and its JSON document. */
    public record Detail(UUID projectId, UUID programId, String json) {
    }

    private static final String NONE_TEXT = "__none__";
    private static final UUID NONE_UUID = new UUID(0, 0);
    private static final int NONE_INT = Integer.MIN_VALUE;

    /** Shared by both formats: the live submissions with a point that pass the filters. */
    private static final String SELECTED = """
            subs AS (
                SELECT s.id, s.geom, s.dataset_id, s.submission_id, s.submission_uuid, s.submission_time,
                       s.kpi_id, k.code AS kpi_code, s.admin0_en, s.region, s.admin1_en, s.admin2_en,
                       s.project_id, p.code AS project_code, s.program_id, pg.code AS program_code
                FROM submission s
                LEFT JOIN project p ON p.id = s.project_id
                LEFT JOIN program pg ON pg.id = s.program_id
                LEFT JOIN kpi k ON k.id = s.kpi_id
                WHERE s.deleted_date IS NULL AND s.geom IS NOT NULL
                  AND (:anyKpi OR s.kpi_id IN (:kpiIds))
                  AND (:anyProgram OR s.program_id IN (:programIds))
                  AND (:anyProject OR s.project_id IN (:projectIds))
                  AND (:anyYear OR EXTRACT(YEAR FROM s.submission_time AT TIME ZONE 'UTC') IN (:years))
                  AND (:anyQuarter OR EXTRACT(QUARTER FROM s.submission_time AT TIME ZONE 'UTC') IN (:quarters))
                  AND (:anyMonth OR EXTRACT(MONTH FROM s.submission_time AT TIME ZONE 'UTC') IN (:months))
                  AND (:anyAdmin0 OR s.admin0_en IN (:admin0))
                  AND (:anyRegion OR s.region IN (:regions))
                  AND (:anyAdmin1 OR s.admin1_en IN (:admin1))
                  AND (NOT :donorOnly OR (k.donor_relevant AND k.deleted_date IS NULL))
                  AND (:allProjects OR s.project_id IN (:visibleProjects))
            )""";

    private static final String TILE_SQL = "WITH " + SELECTED + """
            ,
            bounds AS (
                SELECT ST_TileEnvelope(:z, :x, :y) AS env
            ),
            features AS (
                SELECT ST_AsMVTGeom(ST_Transform(l.geom, 3857), b.env, :extent, :buffer, true) AS geom,
                       l.id::text AS id, l.dataset_id::text AS dataset_id, l.submission_id, l.submission_uuid,
                       l.submission_time::text AS submission_time,
                       l.project_id::text AS project_id, l.project_code,
                       l.program_id::text AS program_id, l.program_code,
                       l.kpi_id::text AS kpi_id, l.kpi_code,
                       l.admin0_en, l.region, l.admin1_en, l.admin2_en
                FROM subs l
                CROSS JOIN bounds b
                WHERE l.geom && ST_Transform(b.env, 4326)
            )
            SELECT ST_AsMVT(features.*, :layer, :extent, 'geom')
            FROM features
            WHERE geom IS NOT NULL
            """;

    private static final String GEOJSON_SQL = "WITH " + SELECTED + """
            ,
            bbox AS (
                SELECT CASE WHEN CAST(:west AS float8) IS NULL THEN NULL
                            ELSE ST_MakeEnvelope(:west, :south, :east, :north, 4326) END AS env
            )
            SELECT json_build_object(
                'type', 'FeatureCollection',
                'features', COALESCE(json_agg(json_build_object(
                    'type', 'Feature',
                    'id', l.id,
                    'geometry', ST_AsGeoJSON(l.geom, 6)::json,
                    'properties', json_build_object(
                        'id', l.id,
                        'datasetId', l.dataset_id,
                        'submissionId', l.submission_id,
                        'submissionUuid', l.submission_uuid,
                        'submissionTime', l.submission_time,
                        'projectId', l.project_id,
                        'projectCode', l.project_code,
                        'programId', l.program_id,
                        'programCode', l.program_code,
                        'kpiId', l.kpi_id,
                        'kpiCode', l.kpi_code,
                        'admin0En', l.admin0_en,
                        'region', l.region,
                        'admin1En', l.admin1_en,
                        'admin2En', l.admin2_en)
                ) ORDER BY l.id), '[]'::json)
            )::text
            FROM subs l, bbox b
            WHERE b.env IS NULL OR l.geom && b.env
            """;

    /** How many of those submissions each program has: what the map's legend lists. */
    private static final String PROGRAM_COUNTS_SQL = "WITH " + SELECTED + """
            SELECT l.program_id, l.program_code, count(*) AS n
            FROM subs l
            GROUP BY l.program_id, l.program_code
            ORDER BY n DESC, l.program_code NULLS LAST
            """;

    /** One submission's row (matched by Kobo _id or _uuid) with its answers, as one JSON document. */
    private static final String DETAIL_SQL = """
            SELECT s.project_id, s.program_id,
                   json_build_object(
                       'id', s.id,
                       'datasetId', s.dataset_id,
                       'submissionId', s.submission_id,
                       'submissionUuid', s.submission_uuid,
                       'submissionTime', s.submission_time,
                       'assetUid', d.asset_uid,
                       'project', CASE WHEN p.id IS NULL THEN NULL
                                       ELSE json_build_object('id', p.id, 'code', p.code, 'name', p.name) END,
                       'program', CASE WHEN pg.id IS NULL THEN NULL
                                       ELSE json_build_object('id', pg.id, 'code', pg.code, 'name', pg.name) END,
                       'kpi', CASE WHEN k.id IS NULL THEN NULL
                                   ELSE json_build_object('id', k.id, 'code', k.code, 'name', k.name) END,
                       'admin0En', s.admin0_en,
                       'region', s.region,
                       'admin1En', s.admin1_en,
                       'admin2En', s.admin2_en,
                       'longitude', ST_X(s.geom),
                       'latitude', ST_Y(s.geom),
                       'data', d.data -> s.submission_index
                   )::text AS json
            FROM submission s
            JOIN data_log d ON d.id = s.dataset_id AND d.deleted_date IS NULL
            LEFT JOIN project p ON p.id = s.project_id
            LEFT JOIN program pg ON pg.id = s.program_id
            LEFT JOIN kpi k ON k.id = s.kpi_id AND k.deleted_date IS NULL
            WHERE s.deleted_date IS NULL AND s.dataset_id = :datasetId
              AND (s.submission_id = :submissionId OR s.submission_uuid = :submissionId)
            LIMIT 1
            """;

    private final NamedParameterJdbcTemplate jdbc;

    /** The tile's bytes; empty when no submission has a point in it. */
    public byte[] tile(int z, int x, int y, Filter filter) {
        MapSqlParameterSource params = params(filter)
                .addValue("z", z).addValue("x", x).addValue("y", y)
                .addValue("extent", EXTENT).addValue("buffer", BUFFER).addValue("layer", LAYER);
        byte[] tile = jdbc.queryForObject(TILE_SQL, params, byte[].class);
        return tile == null ? new byte[0] : tile;
    }

    /**
     * A GeoJSON FeatureCollection (WGS 84, [lon, lat]) with one Point per submission.
     * bbox is west, south, east, north, or null for everywhere.
     */
    public String geoJson(Filter filter, double[] bbox) {
        MapSqlParameterSource params = params(filter)
                .addValue("west", bbox == null ? null : bbox[0])
                .addValue("south", bbox == null ? null : bbox[1])
                .addValue("east", bbox == null ? null : bbox[2])
                .addValue("north", bbox == null ? null : bbox[3]);
        return jdbc.queryForObject(GEOJSON_SQL, params, String.class);
    }

    /** Submissions with a point per program (program null: none), most first. */
    public List<SubmissionProgramCount> programCounts(Filter filter) {
        return jdbc.query(PROGRAM_COUNTS_SQL, params(filter), (rs, i) -> new SubmissionProgramCount(
                rs.getObject("program_id", UUID.class), rs.getString("program_code"), rs.getLong("n")));
    }

    public Optional<Detail> detail(UUID datasetId, String submissionId) {
        return jdbc.query(DETAIL_SQL,
                new MapSqlParameterSource("datasetId", datasetId).addValue("submissionId", submissionId),
                rs -> rs.next()
                        ? Optional.of(new Detail(rs.getObject("project_id", UUID.class),
                                rs.getObject("program_id", UUID.class), rs.getString("json")))
                        : Optional.empty());
    }

    /** Deletes a dump's submissions, e.g. when the dump is deleted. */
    public int deleteByDataset(UUID datasetId) {
        return jdbc.update("DELETE FROM submission WHERE dataset_id = :id", new MapSqlParameterSource("id", datasetId));
    }

    private static MapSqlParameterSource params(Filter f) {
        // an empty list can't be expanded into IN (...), so each list is paired with an "any" flag
        // and a placeholder that matches nothing
        return new MapSqlParameterSource()
                .addValue("anyKpi", empty(f.kpiIds())).addValue("kpiIds", list(f.kpiIds(), NONE_UUID))
                .addValue("anyProgram", empty(f.programIds())).addValue("programIds", list(f.programIds(), NONE_UUID))
                .addValue("anyProject", empty(f.projectIds())).addValue("projectIds", list(f.projectIds(), NONE_UUID))
                .addValue("anyYear", empty(f.years())).addValue("years", list(f.years(), NONE_INT))
                .addValue("anyQuarter", empty(f.quarters())).addValue("quarters", list(f.quarters(), NONE_INT))
                .addValue("anyMonth", empty(f.months())).addValue("months", list(f.months(), NONE_INT))
                .addValue("anyAdmin0", empty(f.admin0En())).addValue("admin0", list(f.admin0En(), NONE_TEXT))
                .addValue("anyRegion", empty(f.region())).addValue("regions", list(f.region(), NONE_TEXT))
                .addValue("anyAdmin1", empty(f.admin1En())).addValue("admin1", list(f.admin1En(), NONE_TEXT))
                .addValue("donorOnly", f.donorKpisOnly())
                .addValue("allProjects", f.visibleProjects() == null)
                .addValue("visibleProjects", f.visibleProjects() == null || f.visibleProjects().isEmpty()
                        ? List.of(NONE_UUID) : List.copyOf(f.visibleProjects()));
    }

    private static boolean empty(List<?> values) {
        return values == null || values.isEmpty();
    }

    private static <T> List<T> list(List<T> values, T none) {
        return empty(values) ? List.of(none) : values;
    }

    /** Hibernate creates the geom column but not a spatial index; tiles and bbox queries need one. */
    @EventListener(ApplicationReadyEvent.class)
    public void ensureSpatialIndex() {
        try {
            jdbc.getJdbcTemplate().execute(
                    "CREATE INDEX IF NOT EXISTS submission_geom_gist_idx ON submission USING GIST (geom)");
        } catch (RuntimeException e) {
            log.warn("Could not create the spatial index on submission.geom: {}", e.getMessage());
        }
    }
}
