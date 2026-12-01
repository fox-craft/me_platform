package com.foxcraft.meapi.corev2.model;

import java.util.Map;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;
import com.foxcraft.meapi.lib.AbstractEntity;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;
import jakarta.persistence.UniqueConstraint;
import lombok.Getter;
import lombok.Setter;

/**
 * A FormBuilder (KoboToolbox KPI) survey linked to a project: the project's data collection
 * form. A project may have several; its ProjectKpis map blocks of these forms to indicators,
 * and users assigned as data collectors (FormCollector) get a personal link to fill it in.
 */
@Entity
@Table(name = "project_form", uniqueConstraints = @UniqueConstraint(columnNames = { "project_id", "asset_uid" }))
@Getter
@Setter
public class ProjectForm extends AbstractEntity {
    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "project_id")
    private Project project;

    /** The KPI asset uid. */
    @Column(name = "asset_uid", nullable = false)
    private String assetUid;

    /** The form's name in KPI when it was linked (refreshed when read from KPI). */
    private String name;

    /** The form's owner (KPI username). */
    private String owner;

    /**
     * Which of the form's submissions are this project's, {"field": question, "values": [answers]};
     * null: all of them. The pipeline applies it before storing the project's data log.
     */
    @JdbcTypeCode(SqlTypes.JSON)
    @Column(columnDefinition = "jsonb")
    private Map<String, Object> routing;
}
