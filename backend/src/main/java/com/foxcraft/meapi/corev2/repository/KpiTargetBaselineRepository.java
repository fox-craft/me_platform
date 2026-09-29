package com.foxcraft.meapi.corev2.repository;

import com.foxcraft.meapi.corev2.model.KpiTargetBaseline;
import com.foxcraft.meapi.corev2.model.TargetBaselineType;
import jakarta.annotation.Nonnull;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.data.jpa.repository.EntityGraph;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;
import org.springframework.data.jpa.repository.Query;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.UUID;

@Repository("v2KpiTargetBaselineRepository")
public interface KpiTargetBaselineRepository
        extends JpaRepository<KpiTargetBaseline, UUID>, JpaSpecificationExecutor<KpiTargetBaseline> {

    @Nonnull
    @EntityGraph(attributePaths = { "kpi", "program", "project" })
    Page<KpiTargetBaseline> findAll(@Nonnull Specification<KpiTargetBaseline> spec, @Nonnull Pageable pageable);

    /**
     * Candidates for an outcome's trend: same KPI, program and project (null matches null),
     * up to the outcome's year. Period, admin area and disaggregate are matched by the caller.
     */
    @Query("""
            select t from V2KpiTargetBaseline t left join t.program pg left join t.project pj
            where t.kpi.id = :kpiId and t.type = :type and t.period.year <= :year
              and ((:programId is null and pg is null) or pg.id = :programId)
              and ((:projectId is null and pj is null) or pj.id = :projectId)
            """)
    List<KpiTargetBaseline> findCandidates(UUID kpiId, TargetBaselineType type, UUID programId, UUID projectId,
            Integer year);
}
