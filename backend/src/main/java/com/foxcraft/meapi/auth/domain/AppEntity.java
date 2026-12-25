package com.foxcraft.meapi.auth.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.FetchType;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.OneToMany;
import jakarta.persistence.Table;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;
import org.hibernate.annotations.SQLDelete;

import com.foxcraft.meapi.lib.AbstractEntity;

import java.util.ArrayList;
import java.util.List;

/**
 * A tenant. Tenants form a tree rooted at the parent entity (Amilen, app.parent-entity);
 * a user sees the data of their tenant and its sub-tenants, narrowed by their role scope.
 */
@Entity
@Table(name = "app_entity")
@SQLDelete(sql = "UPDATE app_entity SET deleted_date = CURRENT_TIMESTAMP, deleted = true WHERE id = ?")
@NoArgsConstructor
@AllArgsConstructor
@Builder
@Getter
@Setter
public class AppEntity extends AbstractEntity {
    private String name;
    private String abbrev;
    @Enumerated(EnumType.STRING)
    private AppEntityType type;
    @Enumerated(EnumType.STRING)
    private Status status;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "parent_id")
    private AppEntity parent;

    @Column(columnDefinition = "text")
    private String description;

    private String contactEmail;

    private String country;

    // No cascade: users outlive their tenant (a tenant with users can only be deactivated).
    @Builder.Default
    @OneToMany(mappedBy = "entity", fetch = FetchType.LAZY)
    private List<User> users = new ArrayList<>();
}
