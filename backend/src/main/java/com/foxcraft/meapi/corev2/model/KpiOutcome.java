package com.foxcraft.meapi.corev2.model;

import jakarta.persistence.Column;
import jakarta.persistence.Embedded;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Index;
import jakarta.persistence.Table;
import lombok.Getter;
import lombok.Setter;
import org.hibernate.annotations.SQLDelete;

import java.time.LocalDateTime;

/**
 * An achieved KPI value. The Kobo pipeline writes these as UNVERIFIED; an M&E
 * officer verifies (validates) them, then a program leader or MEL staff approves
 * (publishes) verified ones. Verified outcomes are soft deleted, unverified ones
 * are deleted outright (see KpiOutcomeService#delete).
 */
@Entity(name = "V2KpiOutcome")
@Table(name = "kpi_outcome", schema = "me", indexes = {
        @Index(name = "ix_kpi_outcome_kpi_period", columnList = "kpi_id, period_year, period_quarter"),
        @Index(name = "ix_kpi_outcome_project", columnList = "project_id"),
        @Index(name = "ix_kpi_outcome_program", columnList = "program_id")
})
@SQLDelete(sql = "UPDATE me.kpi_outcome SET deleted_date = CURRENT_TIMESTAMP, deleted = true WHERE id = ?")
@Getter
@Setter
public class KpiOutcome extends KpiMeasurement {
    @Embedded
    private Trend trend;

    private Boolean onTrack;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private OutcomeStatus status = OutcomeStatus.UNVERIFIED;

    private String verifiedBy;

    private LocalDateTime verifiedDate;

    /** Set when a verified outcome is approved; approved outcomes are the published ones. */
    private String approvedBy;

    private LocalDateTime approvedDate;
}
