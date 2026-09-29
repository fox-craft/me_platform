package com.foxcraft.meapi.auth.repository;

import org.springframework.data.jpa.repository.JpaRepository;

import com.foxcraft.meapi.auth.domain.Permission;

import java.util.Collection;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

public interface PermissionRepository extends JpaRepository<Permission, UUID> {
    Optional<Permission> findByCode(String code);

    List<Permission> findByCodeIn(Collection<String> codes);
}
