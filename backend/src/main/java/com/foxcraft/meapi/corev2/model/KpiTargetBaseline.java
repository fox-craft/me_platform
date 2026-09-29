package com.foxcraft.meapi.corev2.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Index;
import jakarta.persistence.Table;
import lombok.Getter;
import lombok.Setter;
import org.hibernate.annotations.SQLDelete;

@Entity(name = "V2KpiTargetBaseline")
@Table(name = "kpi_target_baseline", schema = "me", indexes = {
        @Index(name = "ix_kpi_target_baseline_kpi", columnList = "kpi_id, type, period_year")
})
@SQLDelete(sql = "UPDATE me.kpi_target_baseline SET deleted_date = CURRENT_TIMESTAMP, deleted = true WHERE id = ?")
@Getter
@Setter
public class KpiTargetBaseline extends KpiMeasurement {
    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private TargetBaselineType type;
}
