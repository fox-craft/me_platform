package com.foxcraft.meapi.corev2.model;

import com.foxcraft.meapi.auth.domain.User;
import com.foxcraft.meapi.lib.AbstractEntity;
import jakarta.persistence.CollectionTable;
import jakarta.persistence.Column;
import jakarta.persistence.ElementCollection;
import jakarta.persistence.Embedded;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;
import lombok.Getter;
import lombok.Setter;
import org.hibernate.annotations.NotFound;
import org.hibernate.annotations.NotFoundAction;
import org.hibernate.annotations.SQLDelete;

import java.math.BigDecimal;
import java.util.HashSet;
import java.util.Set;
import java.util.UUID;

@Entity(name = "V2Project")
@Table(name = "project")
@SQLDelete(sql = "UPDATE project SET deleted_date = CURRENT_TIMESTAMP, deleted = true WHERE id = ?")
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

    /**
     * The programs the project belongs to, chosen with the project. A project also belongs to the programs it
     * reports KPIs under (ProjectKpi), so it can be in a program before it has indicators.
     */
    @ElementCollection
    @CollectionTable(name = "project_program", joinColumns = @JoinColumn(name = "project_id"))
    @Column(name = "program_id")
    private Set<UUID> programIds = new HashSet<>();

    /** Partner and donor tenants linked to the project: their users see its data. */
    @ElementCollection
    @CollectionTable(name = "project_entity", joinColumns = @JoinColumn(name = "project_id"))
    @Column(name = "entity_id")
    private Set<UUID> linkedEntityIds = new HashSet<>();

    /** The project runs from the start of startYear to the end of endYear. */
    private Integer startYear;

    private Integer endYear;

    /** The total project budget, in `currency` (activity budgets are planned within it). */
    @Column(precision = 20, scale = 2)
    private BigDecimal budget;

    /** Null on projects from before the status existed. */
    @Enumerated(EnumType.STRING)
    private ProjectStatus status;

    /** The platform user managing the project; a deleted user reads as none. */
    @ManyToOne
    @JoinColumn(name = "manager_id")
    @NotFound(action = NotFoundAction.IGNORE)
    private User manager;

    @Embedded
    private AdminAreas areas;
}
