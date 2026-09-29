package com.foxcraft.meapi.auth.web;

import io.swagger.v3.oas.annotations.Operation;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import com.foxcraft.meapi.auth.access.RoleDefaults;
import com.foxcraft.meapi.auth.dto.request.RoleRequest;
import com.foxcraft.meapi.auth.dto.response.RoleResponse;
import com.foxcraft.meapi.auth.service.RoleService;

import java.util.List;
import java.util.UUID;

@RequiredArgsConstructor
@RestController
@RequestMapping("roles")
public class RoleController {

    private final RoleService roleService;

    @GetMapping
    @PreAuthorize("@access.hasAny('roles:view', 'users:manage')")
    public List<RoleResponse> getRoles() {
        return roleService.list();
    }

    @GetMapping("/{id}")
    @PreAuthorize("@access.hasAny('roles:view', 'users:manage')")
    public RoleResponse getRole(@PathVariable UUID id) {
        return roleService.get(id);
    }

    @GetMapping("/defaults")
    @Operation(summary = "The built-in roles and their default permissions and policy")
    @PreAuthorize("@access.has('roles:view')")
    public List<RoleDefaults.Definition> getDefaults() {
        return roleService.defaults();
    }

    @ResponseStatus(value = HttpStatus.CREATED)
    @PostMapping
    @Operation(summary = "Create a role with its default permissions, data scope and privacy restrictions")
    @PreAuthorize("@access.has('roles:manage')")
    public RoleResponse createRole(@Valid @RequestBody RoleRequest request) {
        return roleService.create(request);
    }

    @PutMapping("/{id}")
    @Operation(summary = "Change a role's permissions and policy (applies to all its users immediately)")
    @PreAuthorize("@access.has('roles:manage')")
    public RoleResponse updateRole(@PathVariable UUID id, @Valid @RequestBody RoleRequest request) {
        return roleService.update(id, request);
    }

    @PostMapping("/{id}/reset")
    @Operation(summary = "Restore a built-in role's default permissions and policy")
    @PreAuthorize("@access.has('roles:manage')")
    public RoleResponse resetRole(@PathVariable UUID id) {
        return roleService.reset(id);
    }

    @DeleteMapping("/{id}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    @PreAuthorize("@access.has('roles:manage')")
    public void deleteRole(@PathVariable(name = "id") UUID roleId) {
        roleService.delete(roleId);
    }
}
