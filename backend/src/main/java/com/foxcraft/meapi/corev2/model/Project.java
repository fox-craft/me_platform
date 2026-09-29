package com.foxcraft.meapi.corev2.model;

import com.foxcraft.meapi.lib.AbstractEntity;
import jakarta.persistence.CollectionTable;
import jakarta.persistence.Column;
import jakarta.persistence.ElementCollection;
import jakarta.persistence.Entity;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.Table;
import lombok.Getter;
import lombok.Setter;
import org.hibernate.annotations.SQLDelete;

import java.util.HashSet;
import java.util.Set;
import java.util.UUID;

@Entity(name = "V2Project")
@Table(name = "project", schema = "me")
@SQLDelete(sql = "UPDATE me.project SET deleted_date = CURRENT_TIMESTAMP, deleted = true WHERE id = ?")
@Getter
@Setter
public class Project extends AbstractEntity {
    @Column(nullable = false)
    private String code;

    @Column(nullable = false)
    private String name;

    @Column(columnDefinition = "text")
    private String summary;

    /** ISO 4217 code for activity budgets and expenses, e.g. USD. */
    @Column(length = 3)
    private String currency;

    /** The tenant (auth AppEntity) that owns the project; null counts as the root tenant. */
    @Column(name = "owner_entity_id")
    private UUID ownerEntityId;

    /** Partner and donor tenants linked to the project: their users see its data. */
    @ElementCollection
    @CollectionTable(name = "project_entity", schema = "me", joinColumns = @JoinColumn(name = "project_id"))
    @Column(name = "entity_id")
    private Set<UUID> linkedEntityIds = new HashSet<>();
}
