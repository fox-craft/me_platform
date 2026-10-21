package com.foxcraft.meapi.auth.access;

import java.util.List;

/**
 * Every permission the platform checks. Seeded into app_permission on startup
 * (new codes are added, existing rows keep admin edits to their description).
 * The dashboard/programs/projects/reports/admin codes are the ones the frontend
 * menu (frontend/src/lib/constants/menu.ts) gates on.
 */
public final class PermissionCatalog {

    public record Entry(String code, String category, String description) {
    }

    public static final List<Entry> ENTRIES = List.of(
            new Entry("*", "System", "Full access to everything"),

            new Entry("dashboard:view", "Dashboards", "View dashboards"),
            new Entry("dashboard:institutional-kpis:view", "Dashboards", "View the institutional KPI dashboard"),
            new Entry("dashboard:program-kpis:view", "Dashboards", "View the program KPI dashboard"),
            new Entry("dashboard:programs:view", "Dashboards", "View the programs overview dashboard"),
            new Entry("dashboard:projects:view", "Dashboards", "View the projects overview dashboard"),
            new Entry("dashboard:compare:view", "Dashboards", "Compare a KPI across programs and projects"),
            new Entry("dashboard:map:view", "Dashboards", "View the GIS map"),
            new Entry("dashboard:data:view", "Dashboards", "View the raw outcome data behind the dashboards"),
            new Entry("reports:view", "Reports", "View reports"),

            new Entry("programs:view", "Programs", "View programs"),
            new Entry("programs:create", "Programs", "Create programs"),
            new Entry("programs:edit", "Programs", "Edit programs"),
            new Entry("programs:delete", "Programs", "Delete programs"),

            new Entry("projects:view", "Projects", "View projects"),
            new Entry("projects:create", "Projects", "Create projects"),
            new Entry("projects:edit", "Projects", "Edit any project in scope"),
            new Entry("projects:edit:own", "Projects", "Edit projects the user created"),
            new Entry("projects:delete", "Projects", "Delete projects"),

            new Entry("kpis:view", "KPIs", "View the KPI framework"),
            new Entry("kpis:create", "KPIs", "Create KPIs"),
            new Entry("kpis:edit", "KPIs", "Edit KPIs"),
            new Entry("kpis:delete", "KPIs", "Delete KPIs"),

            new Entry("mappings:view", "Mappings", "View program/project KPI mappings and data source config"),
            new Entry("mappings:edit", "Mappings", "Create, edit and delete program/project KPI mappings"),

            new Entry("targets:view", "Targets", "View targets and baselines"),
            new Entry("targets:enter", "Targets", "Enter targets and baselines"),
            new Entry("targets:edit", "Targets", "Edit targets and baselines"),
            new Entry("targets:delete", "Targets", "Delete targets and baselines"),

            new Entry("outcomes:view", "Outcomes", "View KPI outcomes"),
            new Entry("outcomes:enter", "Outcomes", "Enter KPI outcomes"),
            new Entry("outcomes:edit", "Outcomes", "Edit any unverified outcome in scope"),
            new Entry("outcomes:edit:own", "Outcomes", "Edit unverified outcomes the user entered"),
            new Entry("outcomes:delete", "Outcomes", "Delete outcomes"),
            new Entry("outcomes:validate", "Outcomes", "Review outcomes: verify (approve for the dashboards) or flag them"),
            new Entry("outcomes:approve", "Outcomes", "Approve outcomes for the dashboards (same review action as validating)"),

            new Entry("forms:view", "Data collection", "See the data collection forms of the projects they can access"),
            new Entry("forms:link", "Data collection",
                    "Link FormBuilder forms to projects, map them to indicators and assign data collectors"),
            new Entry("forms:collect", "Data collection",
                    "Fill in forms they are assigned to, with a personal data collector link (enumerators)"),

            new Entry("formbuilder:access", "FormBuilder",
                    "Sign in to the FormBuilder (KoboToolbox) with the platform account and use the forms they can reach"),
            new Entry("formbuilder:all-forms", "FormBuilder",
                    "See every form in the FormBuilder; without it, only the forms of the projects in their data scope"),

            new Entry("data:view", "Data layer", "View raw data log summaries"),
            new Entry("data:sensitive:view", "Data layer", "View row-level, personally identifiable beneficiary data"),
            new Entry("data:ingest", "Data layer", "Upload raw data logs"),
            new Entry("data:delete", "Data layer", "Delete raw data logs"),
            new Entry("data:admin", "Data layer", "Administer the data layer (staging, pipelines)"),

            new Entry("export:reports", "Export", "Export reports"),
            new Entry("export:aggregates", "Export", "Export aggregated KPI values"),
            new Entry("export:data", "Export", "Export detailed data"),

            new Entry("admin:framework:view", "Administration", "Open the M&E framework admin pages"),
            new Entry("admin:iam:view", "Administration", "Open the identity & access admin pages"),

            new Entry("users:view", "Identity & access", "View users"),
            new Entry("users:manage", "Identity & access", "Create, edit, deactivate users and set their access"),
            new Entry("roles:view", "Identity & access", "View roles and permissions"),
            new Entry("roles:manage", "Identity & access", "Create, edit and delete roles"),
            new Entry("tenants:view", "Identity & access", "View tenants (entities)"),
            new Entry("tenants:manage", "Identity & access", "Create, edit and deactivate tenants"));

    public static final List<String> CODES = ENTRIES.stream().map(Entry::code).toList();

    private PermissionCatalog() {
    }

    /** Expands wildcard patterns ("outcomes:*") into the catalog codes they match; "*" stays "*". */
    public static List<String> expand(List<String> patterns) {
        return CODES.stream()
                .filter(code -> patterns.contains(code)
                        || (!code.equals(PermissionMatcher.ALL) && patterns.stream()
                                .filter(p -> !p.equals(PermissionMatcher.ALL))
                                .anyMatch(p -> PermissionMatcher.matches(p, code))))
                .toList();
    }
}
