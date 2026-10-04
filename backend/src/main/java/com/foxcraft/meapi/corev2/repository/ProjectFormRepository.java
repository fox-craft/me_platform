package com.foxcraft.meapi.corev2.repository;

import com.foxcraft.meapi.corev2.model.ProjectForm;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

public interface ProjectFormRepository extends JpaRepository<ProjectForm, UUID> {
    @Query("SELECT f FROM ProjectForm f JOIN FETCH f.project WHERE f.project.id = :projectId ORDER BY f.name")
    List<ProjectForm> findByProjectId(UUID projectId);

    @Query("SELECT f FROM ProjectForm f JOIN FETCH f.project ORDER BY f.project.name, f.name")
    List<ProjectForm> findAllWithProject();

    Optional<ProjectForm> findByIdAndProjectId(UUID id, UUID projectId);

    boolean existsByProjectIdAndAssetUid(UUID projectId, String assetUid);

    boolean existsByAssetUid(String assetUid);
}
