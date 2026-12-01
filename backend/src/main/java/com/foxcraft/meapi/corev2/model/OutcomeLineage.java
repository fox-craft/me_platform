package com.foxcraft.meapi.corev2.model;

import com.foxcraft.meapi.lib.AbstractEntity;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Index;
import jakarta.persistence.Table;
import lombok.Getter;
import lombok.Setter;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;

import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * What an outcome of a mapped indicator was computed from, written by the pipeline: one entry per
 * counted unit with d (data_log id), k (project_kpi id), s (submission id: Kobo _id or _uuid),
 * i (position in the repeat) and h (keyed hash of the identity in a distinct count, if a secret is
 * set). The hashes are personal data: they are not exposed by the API.
 */
@Entity(name = "V2OutcomeLineage")
@Table(name = "outcome_lineage", indexes = @Index(name = "ix_outcome_lineage_outcome", columnList = "outcome_id"))
@Getter
@Setter
public class OutcomeLineage extends AbstractEntity {
    @Column(name = "outcome_id", nullable = false)
    private UUID outcomeId;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(columnDefinition = "jsonb", nullable = false)
    private List<Map<String, Object>> units;
}
