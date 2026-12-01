package com.foxcraft.meapi.corev2.repository;

import com.foxcraft.meapi.corev2.model.OutcomeLineage;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.UUID;

@Repository("v2OutcomeLineageRepository")
public interface OutcomeLineageRepository extends JpaRepository<OutcomeLineage, UUID> {
    List<OutcomeLineage> findByOutcomeId(UUID outcomeId);
}
