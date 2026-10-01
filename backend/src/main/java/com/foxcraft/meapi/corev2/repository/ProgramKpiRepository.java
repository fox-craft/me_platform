package com.foxcraft.meapi.corev2.repository;

import com.foxcraft.meapi.corev2.model.ProgramKpi;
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

@Repository("v2ProgramKpiRepository")
public interface ProgramKpiRepository extends JpaRepository<ProgramKpi, UUID>, JpaSpecificationExecutor<ProgramKpi> {
    boolean existsByProgramIdAndKpiId(UUID programId, UUID kpiId);

    /** [programId, kpiId] pairs of the programs' KPI links. */
    @Query("select pk.program.id, pk.kpi.id from V2ProgramKpi pk where pk.program.id in :programIds")
    List<Object[]> findKpiIdsByPrograms(Collection<UUID> programIds);

    /** The programs a KPI is linked to. */
    @Query("select pk.program.id from V2ProgramKpi pk where pk.kpi.id = :kpiId")
    List<UUID> findProgramIdsByKpi(UUID kpiId);

    @Nonnull
    @EntityGraph(attributePaths = { "program", "kpi" })
    Page<ProgramKpi> findAll(@Nonnull Specification<ProgramKpi> spec, @Nonnull Pageable pageable);
}
