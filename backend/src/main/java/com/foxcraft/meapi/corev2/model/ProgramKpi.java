package com.foxcraft.meapi.corev2.model;

import com.foxcraft.meapi.lib.AbstractEntity;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;
import lombok.Getter;
import lombok.Setter;
import org.hibernate.annotations.SQLDelete;

@Entity(name = "V2ProgramKpi")
@Table(name = "program_kpi", schema = "me")
@SQLDelete(sql = "UPDATE me.program_kpi SET deleted_date = CURRENT_TIMESTAMP, deleted = true WHERE id = ?")
@Getter
@Setter
public class ProgramKpi extends AbstractEntity {
    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "program_id")
    private Program program;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "kpi_id")
    private Kpi kpi;
}
