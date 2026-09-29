package com.foxcraft.meapi.corev2.model;

import com.foxcraft.meapi.lib.AbstractEntity;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;
import lombok.Getter;
import lombok.Setter;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.annotations.SQLDelete;
import org.hibernate.type.SqlTypes;
import org.locationtech.jts.geom.MultiPoint;

import java.util.List;
import java.util.Map;

/**
 * One raw data dump (e.g. all submissions of a Kobo asset for a project). The
 * id is the dataset id KpiOutcome.datasetId points back to. geom collects the
 * submissions' geopoints (WGS 84); the Kobo pipeline's extract_geom fills it after
 * each dump, and GET /v2/data-logs/tiles/{z}/{x}/{y}.mvt serves it as vector tiles.
 */
@Entity(name = "V2DataLog")
@Table(name = "data_log", schema = "me")
@SQLDelete(sql = "UPDATE me.data_log SET deleted_date = CURRENT_TIMESTAMP, deleted = true WHERE id = ?")
@Getter
@Setter
public class DataLog extends AbstractEntity {
    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "project_id")
    private Project project;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "program_id")
    private Program program;

    private String assetUid;

    private Integer submissionCount;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(columnDefinition = "jsonb", nullable = false)
    private List<Map<String, Object>> data;

    @Column(columnDefinition = "geometry(MultiPoint,4326)")
    private MultiPoint geom;
}
