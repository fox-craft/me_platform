package com.foxcraft.meapi.corev2.repository;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.event.EventListener;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Repository;

import java.util.Set;
import java.util.UUID;

import com.foxcraft.meapi.auth.access.ScopeResolver;

/**
 * DataLog geometries for maps, built by PostGIS: Mapbox Vector Tiles (ST_AsMVT, one
 * MultiPoint feature per data_log in layer {@value #LAYER}, web mercator z/x/y) and
 * GeoJSON (one Point feature per submission). Every filter is optional; latestOnly keeps
 * the newest dump of each project asset, since older dumps repeat the same submissions.
 */
@Slf4j
@Repository("v2DataLogGeoRepository")
@RequiredArgsConstructor
public class DataLogGeoRepository {
    public static final String LAYER = "data_logs";
    static final int EXTENT = 4096;
    static final int BUFFER = 64;

    /** Shared by both formats: the selected, live data_logs with a geometry. */
    private static final String SELECTED_LOGS = """
            latest AS (  -- ids are uuidv7, so the greatest id is the newest dump of an asset
                SELECT DISTINCT ON (project_id, asset_uid) id
                FROM me.data_log
                WHERE deleted_date IS NULL
                ORDER BY project_id, asset_uid, id DESC
            ),
            logs AS (
                SELECT d.id, d.geom,
                       d.project_id, p.code AS project_code,
                       d.program_id, pg.code AS program_code,
                       d.asset_uid, d.submission_count, d.created_date
                FROM me.data_log d
                LEFT JOIN me.project p ON p.id = d.project_id
                LEFT JOIN me.program pg ON pg.id = d.program_id
                WHERE d.deleted_date IS NULL AND d.geom IS NOT NULL
                  AND (CAST(:projectId AS uuid) IS NULL OR d.project_id = CAST(:projectId AS uuid))
                  AND (CAST(:programId AS uuid) IS NULL OR d.program_id = CAST(:programId AS uuid))
                  AND (CAST(:assetUid AS text) IS NULL OR d.asset_uid = CAST(:assetUid AS text))
                  AND (NOT :latestOnly OR d.id IN (SELECT id FROM latest))
                  AND (CAST(:visibleProjects AS text) IS NULL
                       OR d.project_id = ANY(CAST(string_to_array(CAST(:visibleProjects AS text), ',') AS uuid[])))
            )""";

    private static final String TILE_SQL = "WITH " + SELECTED_LOGS + """
            ,
            bounds AS (
                SELECT ST_TileEnvelope(:z, :x, :y) AS env
            ),
            features AS (
                SELECT ST_AsMVTGeom(ST_Transform(l.geom, 3857), b.env, :extent, :buffer, true) AS geom,
                       l.id::text AS id,
                       l.project_id::text AS project_id, l.project_code,
                       l.program_id::text AS program_id, l.program_code,
                       l.asset_uid, l.submission_count,
                       l.created_date::text AS created_date
                FROM logs l
                CROSS JOIN bounds b
                WHERE l.geom && ST_Transform(b.env, 4326)
            )
            SELECT ST_AsMVT(features.*, :layer, :extent, 'geom')
            FROM features
            WHERE geom IS NOT NULL
            """;

    private static final String GEOJSON_SQL = "WITH " + SELECTED_LOGS + """
            ,
            bbox AS (
                SELECT CASE WHEN CAST(:west AS float8) IS NULL THEN NULL
                            ELSE ST_MakeEnvelope(:west, :south, :east, :north, 4326) END AS env
            ),
            points AS (
                SELECT l.*, dp.path[1] AS point_index, dp.geom AS point
                FROM logs l
                CROSS JOIN bbox b
                CROSS JOIN LATERAL ST_Dump(l.geom) AS dp
                WHERE b.env IS NULL OR l.geom && b.env
            )
            SELECT json_build_object(
                'type', 'FeatureCollection',
                'features', COALESCE(json_agg(json_build_object(
                    'type', 'Feature',
                    'id', pt.id::text || '-' || pt.point_index,
                    'geometry', ST_AsGeoJSON(pt.point, 6)::json,
                    'properties', json_build_object(
                        'dataLogId', pt.id,
                        'pointIndex', pt.point_index,
                        'projectId', pt.project_id,
                        'projectCode', pt.project_code,
                        'programId', pt.program_id,
                        'programCode', pt.program_code,
                        'assetUid', pt.asset_uid,
                        'submissionCount', pt.submission_count,
                        'createdDate', pt.created_date)
                ) ORDER BY pt.id, pt.point_index), '[]'::json)
            )::text
            FROM points pt, bbox b
            WHERE b.env IS NULL OR pt.point && b.env
            """;

    private final NamedParameterJdbcTemplate jdbc;

    /**
     * The tile's bytes; empty when no data_log has a point in it. visibleProjects limits
     * the logs to the caller's projects; null means all.
     */
    public byte[] tile(int z, int x, int y, UUID projectId, UUID programId, String assetUid, boolean latestOnly,
            Set<UUID> visibleProjects) {
        MapSqlParameterSource params = filters(projectId, programId, assetUid, latestOnly, visibleProjects)
                .addValue("z", z).addValue("x", x).addValue("y", y)
                .addValue("extent", EXTENT).addValue("buffer", BUFFER).addValue("layer", LAYER);
        byte[] tile = jdbc.queryForObject(TILE_SQL, params, byte[].class);
        return tile == null ? new byte[0] : tile;
    }

    /**
     * A GeoJSON FeatureCollection (WGS 84, [lon, lat]) with one Point per submission point.
     * bbox is west, south, east, north, or null for everywhere.
     */
    public String geoJson(UUID projectId, UUID programId, String assetUid, boolean latestOnly, double[] bbox,
            Set<UUID> visibleProjects) {
        MapSqlParameterSource params = filters(projectId, programId, assetUid, latestOnly, visibleProjects)
                .addValue("west", bbox == null ? null : bbox[0])
                .addValue("south", bbox == null ? null : bbox[1])
                .addValue("east", bbox == null ? null : bbox[2])
                .addValue("north", bbox == null ? null : bbox[3]);
        return jdbc.queryForObject(GEOJSON_SQL, params, String.class);
    }

    private static MapSqlParameterSource filters(UUID projectId, UUID programId, String assetUid,
            boolean latestOnly, Set<UUID> visibleProjects) {
        return new MapSqlParameterSource()
                .addValue("projectId", projectId).addValue("programId", programId)
                .addValue("assetUid", assetUid).addValue("latestOnly", latestOnly)
                .addValue("visibleProjects", visibleProjects == null ? null : ScopeResolver.join(visibleProjects));
    }

    /** Hibernate creates the geom column but not a spatial index; tiles and bbox queries need one. */
    @EventListener(ApplicationReadyEvent.class)
    public void ensureSpatialIndex() {
        try {
            jdbc.getJdbcTemplate().execute(
                    "CREATE INDEX IF NOT EXISTS data_log_geom_gist_idx ON me.data_log USING GIST (geom)");
        } catch (RuntimeException e) {
            log.warn("Could not create the spatial index on me.data_log.geom: {}", e.getMessage());
        }
    }
}
