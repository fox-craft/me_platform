package com.foxcraft.meapi.auth.access;

import com.foxcraft.meapi.auth.domain.Permission;
import com.foxcraft.meapi.auth.domain.Role;
import com.foxcraft.meapi.auth.repository.PermissionRepository;
import com.foxcraft.meapi.auth.repository.RoleRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import java.util.HashSet;
import java.util.Map;
import java.util.function.Function;
import java.util.stream.Collectors;

/**
 * Seeds the permission catalog and the built-in roles. Existing roles are left as
 * admins configured them; a role row without a display name (created before roles
 * carried a policy) gets its defaults once. Called by DataInitializer on startup.
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class RoleSeeder {
    private final PermissionRepository permissionRepository;
    private final RoleRepository roleRepository;

    @Transactional
    public void seed() {
        Map<String, Permission> existing = permissionRepository.findAll().stream()
                .collect(Collectors.toMap(Permission::getCode, Function.identity()));
        int added = 0;
        for (PermissionCatalog.Entry entry : PermissionCatalog.ENTRIES) {
            if (!existing.containsKey(entry.code())) {
                permissionRepository.save(Permission.builder().code(entry.code()).category(entry.category())
                        .description(entry.description()).build());
                added++;
            }
        }
        if (added > 0) {
            log.info("Added {} permissions to the catalog", added);
        }

        for (RoleDefaults.Definition definition : RoleDefaults.ROLES) {
            Role role = roleRepository.findRoleByName(definition.name()).orElse(null);
            if (role == null) {
                role = Role.builder().name(definition.name()).build();
                applyDefaults(role, definition);
                roleRepository.save(role);
                log.info("Created role {}", definition.name());
            } else if (role.getDisplayName() == null) {
                applyDefaults(role, definition);
                roleRepository.save(role);
                log.info("Applied default access to existing role {}", definition.name());
            }
        }
    }

    /** Resets a role's description, policy and permissions to the built-in defaults. */
    public void applyDefaults(Role role, RoleDefaults.Definition definition) {
        role.setDisplayName(definition.displayName());
        role.setDescription(definition.description());
        role.setSystem(true);
        role.setDataScope(definition.scope());
        role.setPublishedOnly(definition.publishedOnly());
        role.setDonorKpisOnly(definition.donorKpisOnly());
        role.setAggregatesOnly(definition.aggregatesOnly());
        role.setPermissions(new HashSet<>(permissionRepository.findByCodeIn(definition.permissions())));
    }
}
