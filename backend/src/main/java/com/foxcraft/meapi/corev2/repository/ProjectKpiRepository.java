package com.foxcraft.meapi.corev2.repository;

import com.foxcraft.meapi.corev2.model.ProjectKpi;
import jakarta.annotation.Nonnull;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.data.jpa.repository.EntityGraph;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;
import org.springframework.data.jpa.repository.Query;
import org.springframework.stereotype.Repository;

import java.util.Collection;
import java.util.List;
import java.util.UUID;

@Repository("v2ProjectKpiRepository")
public interface ProjectKpiRepository extends JpaRepository<ProjectKpi, UUID>, JpaSpecificationExecutor<ProjectKpi> {
    boolean existsByAssetUidAndBlockKey(String assetUid, String blockKey);

    /** Indicators of the project mapping blocks of this form. */
    long countByProjectIdAndAssetUid(UUID projectId, String assetUid);

    /** [projectId, kpiId, programId] of the project indicators, optionally of one program and/or one project. */
    @Query("""
            select pk.project.id, pk.kpi.id, pk.program.id from V2ProjectKpi pk
            where (:programId is null or pk.program.id = :programId)
              and (:projectId is null or pk.project.id = :projectId)""")
    List<Object[]> findKpiLinks(UUID programId, UUID projectId);

    /** Distinct [projectId, programId] pairs of the projects reporting a KPI, per program they report it under. */
    @Query("select distinct pk.project.id, pk.program.id from V2ProjectKpi pk where pk.kpi.id = :kpiId")
    List<Object[]> findLinksByKpi(UUID kpiId);

    /** Distinct [programId, projectId] pairs: the projects reporting KPIs under each program. */
    @Query("select distinct pk.program.id, pk.project.id from V2ProjectKpi pk where pk.program.id in :programIds")
    List<Object[]> findProjectIdsByPrograms(Collection<UUID> programIds);

    /** The indicator of a project and program tracking a KPI (one block of the project's survey). */
    java.util.List<ProjectKpi> findByProjectIdAndProgramIdAndKpiId(UUID projectId, UUID programId, UUID kpiId);

    boolean existsByAssetUidAndBlockKeyAndIdNot(String assetUid, String blockKey, UUID id);

    @Nonnull
    @EntityGraph(attributePaths = { "project", "program", "kpi" })
    Page<ProjectKpi> findAll(@Nonnull Specification<ProjectKpi> spec, @Nonnull Pageable pageable);
}
