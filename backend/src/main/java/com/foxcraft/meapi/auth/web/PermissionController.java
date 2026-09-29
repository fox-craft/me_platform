package com.foxcraft.meapi.auth.web;

import io.swagger.v3.oas.annotations.Operation;
import lombok.RequiredArgsConstructor;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.foxcraft.meapi.auth.domain.Permission;
import com.foxcraft.meapi.auth.dto.response.PermissionResponse;
import com.foxcraft.meapi.auth.repository.PermissionRepository;

import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@RestController
@RequestMapping("permissions")
@RequiredArgsConstructor
public class PermissionController {
    private final PermissionRepository permissionRepository;

    @GetMapping
    @Operation(summary = "The permission catalog, grouped by category")
    @PreAuthorize("@access.hasAny('roles:view', 'users:manage')")
    public Map<String, List<PermissionResponse>> getPermissions() {
        return permissionRepository.findAll().stream()
                .sorted(Comparator.comparing(Permission::getCode))
                .map(PermissionResponse::from)
                .collect(Collectors.groupingBy(p -> p.category() == null ? "Other" : p.category(),
                        LinkedHashMap::new, Collectors.toList()));
    }
}
