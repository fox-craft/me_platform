package com.foxcraft.meapi.auth.domain;

import com.foxcraft.meapi.lib.AbstractEntity;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Table;
import jakarta.persistence.UniqueConstraint;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.util.Objects;

/**
 * One grantable action, coded "resource:action" (e.g. "outcomes:validate") like the
 * frontend's permission strings. "*" grants everything. A trailing ":own" variant
 * (e.g. "outcomes:edit:own") only applies to records the user created.
 * The catalog is seeded from PermissionCatalog; roles and users reference rows here.
 */
@Entity
@Table(name = "app_permission", uniqueConstraints = { @UniqueConstraint(columnNames = { "code" }) })
@NoArgsConstructor
@AllArgsConstructor
@Builder
@Getter
@Setter
public class Permission extends AbstractEntity {
    @Column(nullable = false)
    private String code;

    private String category;

    private String description;

    @Override
    public boolean equals(Object o) {
        if (this == o)
            return true;
        if (o == null || getClass() != o.getClass())
            return false;
        return Objects.equals(code, ((Permission) o).code);
    }

    @Override
    public int hashCode() {
        return Objects.hash(code);
    }
}
