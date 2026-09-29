package com.foxcraft.meapi.corev2.repository;

import com.foxcraft.meapi.corev2.model.KpiOutcome;
import jakarta.annotation.Nonnull;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.data.jpa.repository.EntityGraph;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.stereotype.Repository;

import java.util.Collection;
import java.util.List;
import java.util.UUID;

@Repository("v2KpiOutcomeRepository")
public interface KpiOutcomeRepository extends JpaRepository<KpiOutcome, UUID>, JpaSpecificationExecutor<KpiOutcome> {

    @Nonnull
    @EntityGraph(attributePaths = { "kpi", "program", "project" })
    Page<KpiOutcome> findAll(@Nonnull Specification<KpiOutcome> spec, @Nonnull Pageable pageable);

    @Nonnull
    @EntityGraph(attributePaths = { "kpi", "program", "project" })
    List<KpiOutcome> findAll(@Nonnull Specification<KpiOutcome> spec);

    /** Unverified outcomes are pipeline output that can be regenerated, so they bypass the soft delete. */
    @Modifying
    @Query(value = "DELETE FROM me.kpi_outcome WHERE id IN (:ids) AND status = 'UNVERIFIED'", nativeQuery = true)
    int hardDeleteUnverified(Collection<UUID> ids);
}
