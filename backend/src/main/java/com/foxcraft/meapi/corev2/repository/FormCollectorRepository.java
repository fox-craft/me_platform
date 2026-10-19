package com.foxcraft.meapi.corev2.repository;

import com.foxcraft.meapi.corev2.model.FormCollector;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

import java.util.List;
import java.util.UUID;

public interface FormCollectorRepository extends JpaRepository<FormCollector, UUID> {
    @Query("SELECT c FROM FormCollector c JOIN FETCH c.user JOIN FETCH c.form f JOIN FETCH f.project WHERE f.id = :formId")
    List<FormCollector> findByFormId(UUID formId);

    @Query("SELECT c FROM FormCollector c JOIN FETCH c.form f JOIN FETCH f.project WHERE c.user.id = :userId")
    List<FormCollector> findByUserId(UUID userId);
}
