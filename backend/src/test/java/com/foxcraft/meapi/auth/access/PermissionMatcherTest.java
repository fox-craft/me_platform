package com.foxcraft.meapi.auth.access;

import org.junit.jupiter.api.Test;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

class PermissionMatcherTest {

    @Test
    void exactWildcardAndNamespaceMatches() {
        assertThat(PermissionMatcher.matches("outcomes:view", "outcomes:view")).isTrue();
        assertThat(PermissionMatcher.matches("*", "anything:at:all")).isTrue();
        assertThat(PermissionMatcher.matches("outcomes:*", "outcomes:edit:own")).isTrue();
        assertThat(PermissionMatcher.matches("outcomes:*", "targets:view")).isFalse();
        assertThat(PermissionMatcher.matches("outcomes:edit", "outcomes:edit:own")).isFalse();
    }

    @Test
    void namespaceWildcardDoesNotGrantEverything() {
        assertThat(PermissionMatcher.matches("admin:*", "*")).isFalse();
    }

    @Test
    void catalogExpansionKeepsStarLiteral() {
        assertThat(PermissionCatalog.expand(List.of("*"))).containsExactly("*");
        assertThat(PermissionCatalog.expand(List.of("export:*")))
                .containsExactlyInAnyOrder("export:reports", "export:aggregates", "export:data");
    }

    @Test
    void everyRoleDefaultUsesCatalogCodes() {
        for (RoleDefaults.Definition role : RoleDefaults.ROLES) {
            assertThat(role.permissions()).as(role.name()).isNotEmpty();
            assertThat(PermissionCatalog.CODES).containsAll(role.permissions());
        }
    }

    @Test
    void matrixHighlights() {
        List<String> officer = RoleDefaults.find("PROJECT_DATA_OFFICER").orElseThrow().permissions();
        assertThat(officer).contains("outcomes:edit:own").doesNotContain("outcomes:edit", "outcomes:validate");

        List<String> programLeader = RoleDefaults.find("PROGRAM_LEADER").orElseThrow().permissions();
        assertThat(programLeader).contains("outcomes:validate", "outcomes:approve").doesNotContain("outcomes:enter");

        List<String> dataManager = RoleDefaults.find("DATA_MANAGER").orElseThrow().permissions();
        assertThat(dataManager).contains("data:admin", "data:sensitive:view").doesNotContain("outcomes:approve");

        RoleDefaults.Definition donor = RoleDefaults.find("DONOR").orElseThrow();
        assertThat(donor.publishedOnly()).isTrue();
        assertThat(donor.donorKpisOnly()).isTrue();
        assertThat(donor.aggregatesOnly()).isTrue();
        assertThat(donor.permissions()).doesNotContain("data:sensitive:view", "mappings:view");
    }
}
