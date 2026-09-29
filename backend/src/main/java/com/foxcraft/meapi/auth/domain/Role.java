package com.foxcraft.meapi.auth.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.FetchType;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.JoinTable;
import jakarta.persistence.ManyToMany;
import jakarta.persistence.Table;
import jakarta.persistence.UniqueConstraint;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;
import org.hibernate.annotations.ColumnDefault;
import org.hibernate.annotations.Fetch;
import org.hibernate.annotations.FetchMode;

import java.util.HashSet;
import java.util.Objects;
import java.util.Set;

import com.foxcraft.meapi.lib.AbstractEntity;

/**
 * A named access policy: default permissions plus the data scope and privacy
 * restrictions they apply under. System roles are seeded from RoleDefaults and
 * cannot be deleted, but their permissions and policy can be edited.
 */
@Entity
@Table(name = "app_role", uniqueConstraints = { @UniqueConstraint(columnNames = { "name" }) })
@NoArgsConstructor
@AllArgsConstructor
@Builder
@Getter
@Setter
public class Role extends AbstractEntity {
    @Column(name = "name", nullable = false)
    private String name;

    private String displayName;

    @Column(columnDefinition = "text")
    private String description;

    @Column(name = "system_role", nullable = false)
    @ColumnDefault("false")
    private boolean system;

    @Builder.Default
    @ManyToMany(fetch = FetchType.EAGER)
    @Fetch(FetchMode.SUBSELECT)
    @JoinTable(name = "app_role_permission", joinColumns = @JoinColumn(name = "role_id"), inverseJoinColumns = @JoinColumn(name = "permission_id"))
    private Set<Permission> permissions = new HashSet<>();

    @Enumerated(EnumType.STRING)
    @Builder.Default
    private DataScope dataScope = DataScope.PROJECT;

    /** Only approved (published) outcomes. */
    @Column(nullable = false)
    @ColumnDefault("false")
    private boolean publishedOnly;

    /** Only KPIs flagged donor relevant. */
    @Column(nullable = false)
    @ColumnDefault("false")
    private boolean donorKpisOnly;

    /** Only total (non-disaggregated) rows, no admin1 detail and no raw data logs. */
    @Column(nullable = false)
    @ColumnDefault("false")
    private boolean aggregatesOnly;

    @Override
    public boolean equals(Object o) {
        if (this == o)
            return true;
        if (o == null || getClass() != o.getClass())
            return false;
        Role role = (Role) o;
        return Objects.equals(name, role.name);
    }

    @Override
    public int hashCode() {
        return Objects.hash(name);
    }
}
