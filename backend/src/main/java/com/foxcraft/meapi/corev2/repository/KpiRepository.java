package com.foxcraft.meapi.corev2.repository;

import com.foxcraft.meapi.corev2.model.Kpi;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;
import org.springframework.stereotype.Repository;

import java.util.Optional;
import java.util.UUID;

@Repository("v2KpiRepository")
public interface KpiRepository extends JpaRepository<Kpi, UUID>, JpaSpecificationExecutor<Kpi> {
    boolean existsByCodeIgnoreCase(String code);

    boolean existsByCodeIgnoreCaseAndIdNot(String code, UUID id);

    Optional<Kpi> findByCodeIgnoreCase(String code);

    Page<Kpi> findByNameContainingIgnoreCaseOrCodeContainingIgnoreCase(String name, String code, Pageable pageable);
}
