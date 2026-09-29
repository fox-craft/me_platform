package com.foxcraft.meapi.corev2.repository;

import com.foxcraft.meapi.corev2.model.Activity;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.stereotype.Repository;

import java.util.Collection;
import java.util.List;
import java.util.UUID;

@Repository("v2ActivityRepository")
public interface ActivityRepository extends JpaRepository<Activity, UUID> {

    @Query("select a from V2Activity a where a.project.id = :projectId order by a.startDate asc nulls last, a.name asc")
    List<Activity> findByProject(UUID projectId);

    @Query("select a from V2Activity a where a.project.id in :projectIds")
    List<Activity> findByProjects(Collection<UUID> projectIds);
}
