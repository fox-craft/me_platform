package com.foxcraft.meapi.corev2.repository;

import com.foxcraft.meapi.corev2.model.ProjectKpi;
import jakarta.annotation.Nonnull;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.data.jpa.repository.EntityGraph;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;
import org.springframework.stereotype.Repository;

import java.util.UUID;

@Repository("v2ProjectKpiRepository")
public interface ProjectKpiRepository extends JpaRepository<ProjectKpi, UUID>, JpaSpecificationExecutor<ProjectKpi> {
    boolean existsByAssetUidAndBlockKey(String assetUid, String blockKey);

    boolean existsByAssetUidAndBlockKeyAndIdNot(String assetUid, String blockKey, UUID id);

    @Nonnull
    @EntityGraph(attributePaths = { "project", "program", "kpi" })
    Page<ProjectKpi> findAll(@Nonnull Specification<ProjectKpi> spec, @Nonnull Pageable pageable);
}
