package com.foxcraft.meapi.auth.service;

import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import com.foxcraft.meapi.auth.access.AccessService;
import com.foxcraft.meapi.auth.access.PermissionMatcher;
import com.foxcraft.meapi.auth.access.RoleDefaults;
import com.foxcraft.meapi.auth.access.RoleSeeder;
import com.foxcraft.meapi.auth.domain.Permission;
import com.foxcraft.meapi.auth.domain.Role;
import com.foxcraft.meapi.auth.dto.request.RoleRequest;
import com.foxcraft.meapi.auth.dto.response.RoleResponse;
import com.foxcraft.meapi.auth.repository.PermissionRepository;
import com.foxcraft.meapi.auth.repository.RoleRepository;

import java.util.Comparator;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import java.util.stream.Collectors;

/**
 * Roles are dynamic: admins create roles and change any role's permissions and policy.
 * Built-in (system) roles can be edited and reset to their defaults but not deleted or renamed.
 * Editing never lets the caller hand out permissions they don't hold themselves.
 */
@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class RoleService {
    private final RoleRepository roleRepository;
    private final PermissionRepository permissionRepository;
    private final RoleSeeder roleSeeder;
    private final AccessService access;

    public List<RoleResponse> list() {
        return roleRepository.findAll().stream()
                .sorted(Comparator.comparing(Role::isSystem).reversed().thenComparing(Role::getName))
                .map(role -> RoleResponse.fromRole(role, roleRepository.countUsersWithRole(role.getId())))
                .toList();
    }

    public RoleResponse get(UUID id) {
        Role role = find(id);
        return RoleResponse.fromRole(role, roleRepository.countUsersWithRole(id));
    }

    /** The built-in roles' default access, for "reset to defaults" hints in the UI. */
    public List<RoleDefaults.Definition> defaults() {
        return RoleDefaults.ROLES;
    }

    @Transactional
    public RoleResponse create(RoleRequest request) {
        String name = request.name().toUpperCase();
        if (roleRepository.existsByNameIgnoreCase(name)) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Role already exists: " + name);
        }
        Role role = Role.builder().name(name).system(false).build();
        apply(role, request);
        return RoleResponse.fromRole(roleRepository.save(role), 0L);
    }

    @Transactional
    public RoleResponse update(UUID id, RoleRequest request) {
        Role role = find(id);
        requireEditable(role);
        String name = request.name().toUpperCase();
        if (!role.getName().equals(name)) {
            if (role.isSystem()) {
                throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Built-in roles cannot be renamed");
            }
            if (roleRepository.existsByNameIgnoreCase(name)) {
                throw new ResponseStatusException(HttpStatus.CONFLICT, "Role already exists: " + name);
            }
            role.setName(name);
        }
        apply(role, request);
        return RoleResponse.fromRole(roleRepository.save(role), roleRepository.countUsersWithRole(id));
    }

    /** Restores a built-in role's default permissions and policy. */
    @Transactional
    public RoleResponse reset(UUID id) {
        Role role = find(id);
        requireEditable(role);
        RoleDefaults.Definition definition = RoleDefaults.find(role.getName())
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.BAD_REQUEST,
                        "Only built-in roles have defaults: " + role.getName()));
        access.requireGrantable(definition.permissions(), definition.scope(), "role " + role.getName());
        roleSeeder.applyDefaults(role, definition);
        return RoleResponse.fromRole(roleRepository.save(role), roleRepository.countUsersWithRole(id));
    }

    @Transactional
    public void delete(UUID id) {
        Role role = find(id);
        requireEditable(role);
        if (role.isSystem()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Built-in roles cannot be deleted");
        }
        if (roleRepository.countUsersWithRole(id) > 0) {
            throw new ResponseStatusException(HttpStatus.CONFLICT,
                    "The role is assigned to users; reassign them first");
        }
        roleRepository.delete(role);
    }

    private void apply(Role role, RoleRequest request) {
        Set<Permission> permissions = resolve(request.permissions());
        access.requireGrantable(permissions.stream().map(Permission::getCode).toList(), request.dataScope(),
                "role " + role.getName());
        role.setDisplayName(request.displayName() == null ? role.getName() : request.displayName());
        role.setDescription(request.description());
        role.setDataScope(request.dataScope());
        role.setPublishedOnly(request.publishedOnly());
        role.setDonorKpisOnly(request.donorKpisOnly());
        role.setAggregatesOnly(request.aggregatesOnly());
        role.setPermissions(permissions);
    }

    /** Roles that grant everything ("*") are only editable by super admins. */
    private void requireEditable(Role role) {
        boolean superRole = role.getPermissions().stream().anyMatch(p -> p.getCode().equals(PermissionMatcher.ALL));
        if (superRole && !access.isSuperAdmin()) {
            throw new AccessDeniedException("Only a super admin can change role " + role.getName());
        }
    }

    private Set<Permission> resolve(Set<String> codes) {
        if (codes == null || codes.isEmpty())
            return new HashSet<>();
        List<Permission> found = permissionRepository.findByCodeIn(codes);
        Set<String> foundCodes = found.stream().map(Permission::getCode).collect(Collectors.toSet());
        List<String> unknown = codes.stream().filter(c -> !foundCodes.contains(c)).toList();
        if (!unknown.isEmpty()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Unknown permissions: " + unknown);
        }
        return new HashSet<>(found);
    }

    private Role find(UUID id) {
        return roleRepository.findById(id).orElseThrow(
                () -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Role not found with id: " + id));
    }
}
