package com.foxcraft.meapi.auth.access;

import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Component;

import java.util.Collection;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import java.util.stream.Collectors;

/**
 * Resolves tenants to the programs/projects they can see, in plain SQL so the auth
 * package doesn't depend on corev2's JPA model. Id sets are passed as a comma
 * separated string and split in Postgres, which keeps empty sets valid SQL.
 * A null program/project owner counts as owned by the root tenant.
 */
@Component
@RequiredArgsConstructor
public class ScopeResolver {

    private static final String IDS = "CAST(string_to_array(CAST(:%s AS text), ',') AS uuid[])";

    private static final String SUBTREE_SQL = """
            WITH RECURSIVE tree AS (
                SELECT id FROM app_entity WHERE id = :id AND deleted_date IS NULL
                UNION
                SELECT e.id FROM app_entity e JOIN tree t ON e.parent_id = t.id WHERE e.deleted_date IS NULL
            )
            SELECT id FROM tree""";

    private static final String IS_ROOT_SQL = """
            SELECT count(*) FROM app_entity WHERE id = :id AND parent_id IS NULL AND deleted_date IS NULL""";

    private static final String TENANT_PROJECTS_SQL = """
            SELECT p.id FROM project p
            WHERE p.deleted_date IS NULL
              AND (p.owner_entity_id = ANY(%s)
                   OR (p.owner_entity_id IS NULL AND :includesRoot)
                   OR EXISTS (SELECT 1 FROM project_entity pe
                              WHERE pe.project_id = p.id AND pe.entity_id = ANY(%s)))"""
            .formatted(ids("tenants"), ids("tenants"));

    private static final String TENANT_PROGRAMS_SQL = """
            SELECT id FROM program
            WHERE deleted_date IS NULL
              AND (owner_entity_id = ANY(%s) OR (owner_entity_id IS NULL AND :includesRoot))"""
            .formatted(ids("tenants"));

    private static final String PROGRAMS_OF_PROJECTS_SQL = """
            SELECT program_id FROM project_kpi
            WHERE deleted_date IS NULL AND project_id = ANY(%s)
            UNION
            SELECT pp.program_id FROM project_program pp
            JOIN program pg ON pg.id = pp.program_id AND pg.deleted_date IS NULL
            WHERE pp.project_id = ANY(%s)"""
            .formatted(ids("ids"), ids("ids"));

    private static final String PROJECTS_OF_PROGRAMS_SQL = """
            SELECT project_id FROM project_kpi
            WHERE deleted_date IS NULL AND program_id = ANY(%s)
            UNION
            SELECT pp.project_id FROM project_program pp
            JOIN project p ON p.id = pp.project_id AND p.deleted_date IS NULL
            WHERE pp.program_id = ANY(%s)"""
            .formatted(ids("ids"), ids("ids"));

    private final NamedParameterJdbcTemplate jdbc;

    /** The tenant and all its descendants. */
    public Set<UUID> subtree(UUID entityId) {
        if (entityId == null)
            return Set.of();
        return new HashSet<>(jdbc.queryForList(SUBTREE_SQL, new MapSqlParameterSource("id", entityId), UUID.class));
    }

    /** Whether the tenant is the root of the tree (the parent entity, Amilen). */
    public boolean isRoot(UUID entityId) {
        if (entityId == null)
            return false;
        Long n = jdbc.queryForObject(IS_ROOT_SQL, new MapSqlParameterSource("id", entityId), Long.class);
        return n != null && n > 0;
    }

    /** Projects owned by, or linked (partner/donor) to, any of the tenants. */
    public Set<UUID> tenantProjects(Set<UUID> tenants, boolean includesRoot) {
        return query(TENANT_PROJECTS_SQL, new MapSqlParameterSource("tenants", join(tenants))
                .addValue("includesRoot", includesRoot));
    }

    /** Programs owned by any of the tenants. */
    public Set<UUID> tenantPrograms(Set<UUID> tenants, boolean includesRoot) {
        return query(TENANT_PROGRAMS_SQL, new MapSqlParameterSource("tenants", join(tenants))
                .addValue("includesRoot", includesRoot));
    }

    /** Programs the projects report KPIs to (project_kpi) or were put in (project_program). */
    public Set<UUID> programsOfProjects(Set<UUID> projectIds) {
        if (projectIds.isEmpty())
            return Set.of();
        return query(PROGRAMS_OF_PROJECTS_SQL, new MapSqlParameterSource("ids", join(projectIds)));
    }

    /** Projects reporting KPIs to the programs (project_kpi) or put in them (project_program). */
    public Set<UUID> projectsOfPrograms(Set<UUID> programIds) {
        if (programIds.isEmpty())
            return Set.of();
        return query(PROJECTS_OF_PROGRAMS_SQL, new MapSqlParameterSource("ids", join(programIds)));
    }

    private Set<UUID> query(String sql, MapSqlParameterSource params) {
        List<UUID> rows = jdbc.queryForList(sql, params, UUID.class);
        return new HashSet<>(rows);
    }

    private static String ids(String param) {
        return IDS.formatted(param);
    }

    /** Comma separated ids for {@link #IDS}; the empty string is the empty array. */
    public static String join(Collection<UUID> ids) {
        return ids.stream().map(UUID::toString).collect(Collectors.joining(","));
    }
}
