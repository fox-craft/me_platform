package com.foxcraft.meapi.auth.repository;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

import com.foxcraft.meapi.auth.domain.Role;

import java.util.Collection;
import java.util.List;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;

public interface RoleRepository extends JpaRepository<Role, UUID> {
    Optional<Role> findRoleByName(String name);

    boolean existsByNameIgnoreCase(String name);

    @Query("select r from Role r where r.name in (?1)")
    Set<Role> findRolesByNames(List<String> roleNames);

    Set<Role> findAllByIdIn(Collection<UUID> roleIds);

    @Query(value = "select count(*) from app_user_role where role_id = ?1", nativeQuery = true)
    long countUsersWithRole(UUID roleId);
}
