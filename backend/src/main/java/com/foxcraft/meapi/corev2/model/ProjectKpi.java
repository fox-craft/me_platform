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
import org.hibernate.annotations.ColumnDefault;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.annotations.SQLDelete;
import org.hibernate.type.SqlTypes;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/**
 * A KPI tracked by a project, and where its data comes from: each ProjectKpi
 * is one section/block of the project's Kobo survey (asset).
 */
@Entity(name = "V2ProjectKpi")
@Table(name = "project_kpi")
@SQLDelete(sql = "UPDATE project_kpi SET deleted_date = CURRENT_TIMESTAMP, deleted = true WHERE id = ?")
@Getter
@Setter
public class ProjectKpi extends AbstractEntity {
    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "project_id")
    private Project project;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "program_id")
    private Program program;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "kpi_id")
    private Kpi kpi;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(columnDefinition = "jsonb")
    private List<String> localIndicators = new ArrayList<>();

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(columnDefinition = "jsonb")
    private List<String> localOutcomes = new ArrayList<>();

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(columnDefinition = "jsonb")
    private Map<String, Object> dataSourceConfig;

    /**
     * The versioned mapping document: what is counted and how it is broken down (see
     * kobo_pipeline/mapping.py). When set, blockKey, valueQuestion and the disaggregator config are
     * not used.
     */
    @JdbcTypeCode(SqlTypes.JSON)
    @Column(columnDefinition = "jsonb")
    private Map<String, Object> mapping;

    private String assetUid; // Kobo asset uid (the project survey)

    private String blockKey; // survey section/block key, one block per ProjectKpi

    private String valueQuestion; // null for count based aggregation methods

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(columnDefinition = "jsonb")
    private DisaggregatorConfig disaggregatorConfig;

    /**
     * True: the indicator uses the KPI's institution-level disaggregatorConfig and its own is ignored (kept, so
     * switching back doesn't lose it). New indicators inherit; rows from before this existed have their own (false).
     */
    @Column(nullable = false)
    @ColumnDefault("false")
    private boolean inheritDisaggregatorConfig = true;

    /** The config in force: the KPI's when inherited, else the indicator's own (either may be null). */
    public DisaggregatorConfig effectiveDisaggregatorConfig() {
        return inheritDisaggregatorConfig ? kpi.getDisaggregatorConfig() : disaggregatorConfig;
    }

    /** The method the pipeline aggregates with: the project override, else the KPI's. */
    public AggregationMethod effectiveAggregationMethod() {
        DisaggregatorConfig config = effectiveDisaggregatorConfig();
        if (!inheritDisaggregatorConfig && config != null && config.aggregateMethod() != null) {
            return config.aggregateMethod();
        }
        return kpi.getAggregationMethod();
    }
}
