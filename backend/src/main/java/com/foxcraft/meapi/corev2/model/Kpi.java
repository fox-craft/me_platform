package com.foxcraft.meapi.corev2.model;

import com.foxcraft.meapi.auth.domain.AppEntity;
import jakarta.persistence.JoinColumn;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;
import jakarta.persistence.ManyToOne;
import org.hibernate.annotations.NotFound;
import org.hibernate.annotations.NotFoundAction;

import com.foxcraft.meapi.lib.AbstractEntity;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Table;
import lombok.Getter;
import lombok.Setter;
import org.hibernate.annotations.ColumnDefault;
import org.hibernate.annotations.SQLDelete;

@Entity(name = "V2Kpi")
@Table(name = "kpi")
@SQLDelete(sql = "UPDATE kpi SET deleted_date = CURRENT_TIMESTAMP, deleted = true WHERE id = ?")
@Getter
@Setter
public class Kpi extends AbstractEntity {
    @Column(nullable = false)
    private String code; // e.g. "KPI 4a"

    @Column(nullable = false)
    private String name;

    @Column(columnDefinition = "text")
    private String details;

    private String category;

    /**
     * How survey data is turned into this KPI's outcomes by default (disaggregates, admin areas, filters, as
     * question keys of the standard data dictionary). Project indicators inherit it unless they define their own
     * (ProjectKpi.inheritDisaggregatorConfig). aggregateMethod is not used here: see aggregationMethod.
     */
    @JdbcTypeCode(SqlTypes.JSON)
    @Column(columnDefinition = "jsonb")
    private DisaggregatorConfig disaggregatorConfig;

    /** Where the KPI's data comes from: a unit of the organisation (a sub entity of the institution), or the institution itself. */
    @ManyToOne
    @JoinColumn(name = "source_entity_id")
    @NotFound(action = NotFoundAction.IGNORE)
    private AppEntity source;

    private String unit;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private AggregationMethod aggregationMethod;

    /** Shown to donor users (roles with donorKpisOnly). */
    @Column(nullable = false)
    @ColumnDefault("false")
    private boolean donorRelevant;

    /**
     * Fed by individually identifiable beneficiary records (e.g. KPIs 4-7): users without
     * data:sensitive:view only see its total rows, not disaggregated breakdowns.
     */
    @Column(nullable = false)
    @ColumnDefault("false")
    private boolean sensitive;
}
