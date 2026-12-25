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
import java.util.List;
import java.util.Map;
import java.util.function.Function;
import java.util.stream.Collectors;

/**
 * Seeds the permission catalog and the built-in roles. Existing roles are left as
 * admins configured them, except that permissions new to the catalog are added to the
 * built-in roles whose defaults include them; a role row without a display name (created
 * before roles carried a policy) gets its defaults once. Called by DataInitializer on startup; built-in
 * roles that are missing are only created during the one-off bootstrap, so a role an admin deleted stays gone.
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class RoleSeeder {
    private final PermissionRepository permissionRepository;
    private final RoleRepository roleRepository;

    /**
     * @param createMissingRoles create built-in roles that don't exist (the one-off bootstrap); otherwise only
     *                           the catalog and the existing roles are brought up to date
     */
    @Transactional
    public void seed(boolean createMissingRoles) {
        Map<String, Permission> existing = permissionRepository.findAll().stream()
                .collect(Collectors.toMap(Permission::getCode, Function.identity()));
        Map<String, Permission> added = new java.util.LinkedHashMap<>();
        for (PermissionCatalog.Entry entry : PermissionCatalog.ENTRIES) {
            if (!existing.containsKey(entry.code())) {
                added.put(entry.code(), permissionRepository.save(Permission.builder().code(entry.code())
                        .category(entry.category()).description(entry.description()).build()));
            }
        }
        if (!added.isEmpty()) {
            log.info("Added {} permissions to the catalog", added.size());
        }

        for (RoleDefaults.Definition definition : RoleDefaults.ROLES) {
            Role role = roleRepository.findRoleByName(definition.name()).orElse(null);
            if (role == null) {
                // roles added after the first release are created on existing databases too, no reseed needed
                if (!createMissingRoles && !RoleDefaults.ENSURED.contains(definition.name())) {
                    continue;
                }
                role = Role.builder().name(definition.name()).build();
                applyDefaults(role, definition);
                roleRepository.save(role);
                log.info("Created role {}", definition.name());
            } else if (role.getDisplayName() == null) {
                applyDefaults(role, definition);
                roleRepository.save(role);
                log.info("Applied default access to existing role {}", definition.name());
            } else if (!added.isEmpty()) {
                // a permission new to the catalog goes to the built-in roles whose defaults have it;
                // admins can't have removed what didn't exist yet, so their edits are kept
                List<Permission> grant = definition.permissions().stream().filter(added::containsKey)
                        .map(added::get).toList();
                if (!grant.isEmpty()) {
                    role.getPermissions().addAll(grant);
                    roleRepository.save(role);
                    log.info("Granted new permissions {} to role {}", grant.stream().map(Permission::getCode).toList(),
                            definition.name());
                }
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
