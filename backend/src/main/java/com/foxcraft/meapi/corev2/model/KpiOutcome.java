package com.foxcraft.meapi.corev2.model;

import java.math.BigDecimal;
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
 * An achieved KPI value. The Kobo pipeline writes these as UNVERIFIED; a reviewer verifies
 * them (VERIFIED = approved for the dashboards) or flags them (FLAGGED = in doubt), see
 * KpiOutcomeService#verify. Rejected outcomes are soft deleted (see KpiOutcomeService#delete).
 */
@Entity(name = "V2KpiOutcome")
@Table(name = "kpi_outcome", indexes = {
        @Index(name = "ix_kpi_outcome_kpi_period", columnList = "kpi_id, period_year, period_quarter"),
        @Index(name = "ix_kpi_outcome_project", columnList = "project_id"),
        @Index(name = "ix_kpi_outcome_program", columnList = "program_id")
})
@SQLDelete(sql = "UPDATE kpi_outcome SET deleted_date = CURRENT_TIMESTAMP, deleted = true WHERE id = ?")
@Getter
@Setter
public class KpiOutcome extends KpiMeasurement {
    @Embedded
    private Trend trend;

    private Boolean onTrack;

    /**
     * For averages, percentages and ratios of mapped indicators: the value's two parts, so rows are
     * combined by adding them (a percentage's value is 100 × numerator / denominator).
     */
    @Column(precision = 24, scale = 4)
    private BigDecimal numerator;

    @Column(precision = 24, scale = 4)
    private BigDecimal denominator;

    /** On a verified or flagged outcome: what the data now gives, when that differs from the value. */
    @Column(precision = 20, scale = 4)
    private BigDecimal pendingValue;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private OutcomeStatus status = OutcomeStatus.UNVERIFIED;

    private String verifiedBy;

    private LocalDateTime verifiedDate;

    /** Set while the status is FLAGGED. */
    private String flaggedBy;

    private LocalDateTime flaggedDate;

    /** @deprecated approving is now part of verifying; no longer written. Kept for rows approved before. */
    @Deprecated
    private String approvedBy;

    /** @deprecated see {@link #approvedBy}. */
    @Deprecated
    private LocalDateTime approvedDate;
}
