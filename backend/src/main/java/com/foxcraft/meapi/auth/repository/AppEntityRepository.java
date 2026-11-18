package com.foxcraft.meapi.auth.repository;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;

import com.foxcraft.meapi.auth.domain.AppEntity;
import com.foxcraft.meapi.auth.domain.AppEntityType;

import java.util.Optional;
import java.util.UUID;

public interface AppEntityRepository extends JpaRepository<AppEntity, UUID>, JpaSpecificationExecutor<AppEntity> {
    boolean existsByNameAndType(String name, AppEntityType type);

    Optional<AppEntity> findByNameAndType(String name, AppEntityType type);

    boolean existsByParentId(UUID parentId);

    Optional<AppEntity> findByNameAndParentId(String name, UUID parentId);
}
