package com.foxcraft.meapi.corev2.model;

import com.foxcraft.meapi.lib.AbstractEntity;
import jakarta.persistence.Column;
import jakarta.persistence.Embedded;
import jakarta.persistence.FetchType;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.MappedSuperclass;
import jakarta.persistence.PrePersist;
import jakarta.persistence.PreUpdate;
import lombok.Getter;
import lombok.Setter;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;

import java.math.BigDecimal;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/**
 * The dimensions shared by KpiOutcome and KpiTargetBaseline: one value of a
 * KPI for a program/project, period, admin area and disaggregate.
 * An empty disaggregate ({}) is the total row; {"sex": "female"} a breakdown.
 */
@MappedSuperclass
@Getter
@Setter
public abstract class KpiMeasurement extends AbstractEntity {
    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "kpi_id")
    private Kpi kpi;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "program_id")
    private Program program;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "project_id")
    private Project project;

    @Embedded
    private Period period;

    @Embedded
    private AdminLevel admin;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(columnDefinition = "jsonb", nullable = false)
    private Map<String, String> disaggregate = new HashMap<>();

    @Column(name = "value", precision = 20, scale = 4)
    private BigDecimal value;

    private UUID datasetId; // the DataLog the value was extracted from, null when entered manually

    public void setDisaggregate(Map<String, String> disaggregate) {
        this.disaggregate = disaggregate == null ? new HashMap<>() : disaggregate;
    }

    @PrePersist
    @PreUpdate
    void normalizeDisaggregate() {
        setDisaggregate(disaggregate);
    }
}
