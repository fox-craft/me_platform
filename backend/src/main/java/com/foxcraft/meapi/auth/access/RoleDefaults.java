package com.foxcraft.meapi.auth.access;

import com.foxcraft.meapi.auth.domain.DataScope;

import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

/**
 * The built-in roles and their default access, from the platform's access matrix
 * (View / Enter / Edit / Validate / Approve / Export / Administer per role).
 * RoleSeeder creates missing roles from these; admins may then change them, and
 * POST /roles/{id}/reset restores these defaults.
 */
public final class RoleDefaults {
    public static final String SUPER_ADMIN = "SUPER_ADMIN";
    public static final String ADMIN = "ADMIN";
    /** Read-only role for demo users: sees every module, changes nothing. */
    public static final String DEMO_VIEWER = "DEMO_VIEWER";

    /** Built-in roles created at every start when missing, not only in the one-off bootstrap. */
    public static final java.util.Set<String> ENSURED = java.util.Set.of(DEMO_VIEWER);

    public record Definition(String name, String displayName, String description, DataScope scope,
            boolean publishedOnly, boolean donorKpisOnly, boolean aggregatesOnly, List<String> permissionPatterns) {

        public List<String> permissions() {
            return PermissionCatalog.expand(permissionPatterns);
        }
    }

    /** What every internal viewer gets: dashboards, framework, outcomes and targets. */
    private static final List<String> VIEW = List.of("dashboard:*", "reports:view", "programs:view",
            "projects:view", "kpis:view", "targets:view", "outcomes:view");

    /** VIEW plus mappings (data source config) and the projects' forms; not given to external users. */
    private static final List<String> INTERNAL_VIEW = with(VIEW, "mappings:view", "forms:view");

    public static final List<Definition> ROLES = List.of(
            new Definition(SUPER_ADMIN, "Super Admin", "Full access across all tenants.",
                    DataScope.GLOBAL, false, false, false, List.of("*")),
            new Definition(ADMIN, "Administrator",
                    "Manages users, roles and tenants within their tenant.",
                    DataScope.TENANT, false, false, false,
                    with(INTERNAL_VIEW, "admin:*", "users:*", "roles:*", "tenants:*", "formbuilder:access",
                            "formbuilder:all-forms")),
            new Definition("SENIOR_MANAGEMENT", "Senior Management", "Views all KPIs and exports.",
                    DataScope.TENANT, false, false, false, with(VIEW, "export:*")),
            new Definition("PROGRAM_LEADER", "Program Leader",
                    "Views, validates and approves the outcomes of their own programs and manages their targets and baselines.",
                    DataScope.PROGRAM, false, false, false,
                    with(INTERNAL_VIEW, "outcomes:validate", "outcomes:approve", "targets:enter", "targets:edit",
                            "targets:delete", "export:*")),
            new Definition("PROJECT_LEADER", "Project Leader",
                    "Views, enters and edits data of their own projects.",
                    DataScope.PROJECT, false, false, false,
                    with(INTERNAL_VIEW, "outcomes:enter", "outcomes:edit", "targets:enter", "targets:edit",
                            "targets:delete", "projects:edit", "forms:link", "export:*")),
            new Definition("MEL_STAFF", "MEL/MELIA Staff",
                    "Views all data and targets, enters, edits mappings, validates and approves.",
                    DataScope.TENANT, false, false, false,
                    with(INTERNAL_VIEW, "outcomes:enter", "outcomes:edit", "outcomes:validate", "outcomes:approve",
                            "mappings:*", "kpis:*", "programs:create", "programs:edit",
                            "projects:create", "projects:edit", "data:view", "data:sensitive:view",
                            "admin:framework:*", "forms:*", "formbuilder:access", "formbuilder:all-forms", "export:*")),
            new Definition("DATA_MANAGER", "Data Manager",
                    "Views all data, enters, edits staging/mappings, validates and administers the data layer.",
                    DataScope.TENANT, false, false, false,
                    with(INTERNAL_VIEW, "outcomes:enter", "outcomes:edit", "outcomes:validate", "mappings:*",
                            "data:*", "admin:framework:view", "forms:link", "formbuilder:access", "formbuilder:all-forms",
                            "export:*")),
            new Definition("PROJECT_DATA_OFFICER", "Project Data Officer",
                    "Enters data for their own projects and edits only their own entries.",
                    DataScope.PROJECT, false, false, false,
                    with(INTERNAL_VIEW, "outcomes:enter", "outcomes:edit:own", "projects:edit:own", "forms:collect",
                            "export:*")),
            new Definition("ENUMERATOR", "Enumerator / data collector",
                    "Fills in the forms they are assigned to as a data collector, with a personal link.",
                    DataScope.PROJECT, false, false, false, List.of("forms:view", "forms:collect")),
            new Definition("RESEARCHER", "Researcher", "Views published KPIs; limited export.",
                    DataScope.TENANT, true, false, false, with(VIEW, "export:aggregates")),
            new Definition("PARTNER", "Partner",
                    "Views aggregates of the projects their organisation is linked to; enters data where agreed.",
                    DataScope.TENANT, false, false, true, with(VIEW, "outcomes:enter")),
            new Definition(DEMO_VIEWER, "Demo Viewer",
                    "Read-only access to every module of the platform, for demonstrations to prospective clients. "
                            + "Can open and browse everything but cannot create, change, delete, approve or assign anything.",
                    DataScope.GLOBAL, false, false, false,
                    List.of("dashboard:*", "reports:view", "programs:view", "projects:view", "kpis:view",
                            "mappings:view", "targets:view", "outcomes:view", "forms:view", "data:view",
                            "data:sensitive:view", "export:reports", "export:aggregates", "admin:framework:view",
                            "admin:iam:view", "users:view", "roles:view", "tenants:view")),
            new Definition("DONOR", "Donor / External User",
                    "Views published, donor-relevant KPI aggregates of their projects; exports reports.",
                    DataScope.TENANT, true, true, true, with(VIEW, "export:reports")));

    private RoleDefaults() {
    }

    public static Optional<Definition> find(String name) {
        return ROLES.stream().filter(r -> r.name().equalsIgnoreCase(name)).findFirst();
    }

    private static List<String> with(List<String> base, String... more) {
        List<String> all = new ArrayList<>(base);
        all.addAll(List.of(more));
        return List.copyOf(all);
    }
}
