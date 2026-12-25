package com.foxcraft.meapi.auth.access;

import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

class DemoViewerRoleTest {

    private static final Set<String> WRITE_ACTIONS = Set.of("create", "edit", "delete", "enter", "validate", "approve",
            "manage", "ingest", "admin", "link", "collect", "data", "all-forms");

    @Test
    void demoViewerCanOpenEveryModuleButChangesNothing() {
        RoleDefaults.Definition demo = RoleDefaults.find(RoleDefaults.DEMO_VIEWER).orElseThrow();
        List<String> permissions = demo.permissions();

        assertTrue(permissions.containsAll(List.of("dashboard:map:view", "dashboard:data:view", "programs:view",
                "projects:view", "kpis:view", "outcomes:view", "data:view", "admin:framework:view",
                "admin:iam:view", "users:view", "roles:view", "tenants:view", "forms:view")));
        for (String code : permissions) {
            String action = code.substring(code.lastIndexOf(':') + 1);
            assertFalse(WRITE_ACTIONS.contains(action) && !code.startsWith("export:") && !code.startsWith("dashboard:"),
                    "demo viewer must not hold " + code);
            assertFalse(code.contains(":own"), code);
        }
        assertFalse(permissions.contains("*"));
        assertTrue(RoleDefaults.ENSURED.contains(RoleDefaults.DEMO_VIEWER));
        assertEquals(com.foxcraft.meapi.auth.domain.DataScope.GLOBAL, demo.scope());
    }
}
