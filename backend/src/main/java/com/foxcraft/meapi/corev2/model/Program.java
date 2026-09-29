package com.foxcraft.meapi.corev2.model;

import com.foxcraft.meapi.lib.AbstractEntity;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Table;
import lombok.Getter;
import lombok.Setter;
import org.hibernate.annotations.SQLDelete;

import java.util.UUID;

@Entity(name = "V2Program")
@Table(name = "program", schema = "me")
@SQLDelete(sql = "UPDATE me.program SET deleted_date = CURRENT_TIMESTAMP, deleted = true WHERE id = ?")
@Getter
@Setter
public class Program extends AbstractEntity {
    @Column(nullable = false)
    private String code;

    @Column(nullable = false)
    private String name;

    @Column(columnDefinition = "text")
    private String summary;

    /** The tenant (auth AppEntity) that owns the program; null counts as the root tenant. */
    @Column(name = "owner_entity_id")
    private UUID ownerEntityId;
}
