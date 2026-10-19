package com.foxcraft.meapi.corev2.model;

import com.foxcraft.meapi.lib.AbstractEntity;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.Index;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;
import jakarta.persistence.UniqueConstraint;
import lombok.Getter;
import lombok.Setter;
import org.locationtech.jts.geom.Point;

import java.time.Instant;

/**
 * One submission of a DataLog dump, exploded into its own row by the Kobo pipeline's
 * extract_geom so it can be mapped and filtered on its own. The submission's answers stay in
 * DataLog.data ({@link #submissionIndex} is its position there); this row keeps what the map
 * needs: where it was collected (geom, WGS 84; null when it has no usable geopoint), when,
 * the admin areas it was collected in, and the one KPI it reports on (selected in the survey). Served as GeoJSON and vector tiles by GET /v2/submissions/...
 */
@Entity(name = "V2Submission")
@Table(name = "submission",
        uniqueConstraints = @UniqueConstraint(name = "submission_dataset_submission_uk",
                columnNames = { "dataset_id", "submission_id" }),
        indexes = {
                @Index(name = "submission_project_idx", columnList = "project_id"),
                @Index(name = "submission_program_idx", columnList = "program_id"),
                @Index(name = "submission_kpi_idx", columnList = "kpi_id"),
                @Index(name = "submission_time_idx", columnList = "submission_time") })
@Getter
@Setter
public class Submission extends AbstractEntity {
    /** The dump (DataLog id) the submission came from. */
    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "dataset_id", nullable = false)
    private DataLog dataset;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "project_id")
    private Project project;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "program_id")
    private Program program;

    /** Kobo's {@code _id}, or its {@code _uuid} when there is none. */
    @Column(name = "submission_id", nullable = false)
    private String submissionId;

    /** Kobo's {@code _uuid}. */
    private String submissionUuid;

    /** Kobo's {@code _submission_time}. */
    private Instant submissionTime;

    /** Position of the submission in DataLog.data. */
    @Column(nullable = false)
    private Integer submissionIndex;

    /** The KPI the submission reports on: one per submission, as selected in the survey; null when none could be resolved. */
    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "kpi_id")
    private Kpi kpi;

    /** Country, region of Africa, first and second level admin areas, as the outcomes name them. */
    private String admin0En;
    private String region;
    private String admin1En;
    private String admin2En;

    @Column(columnDefinition = "geometry(Point,4326)")
    private Point geom;
}
