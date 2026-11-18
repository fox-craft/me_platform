package com.foxcraft.meapi.corev2.repository;

import com.foxcraft.meapi.corev2.model.Project;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;
import org.springframework.data.jpa.repository.Query;
import org.springframework.stereotype.Repository;

import java.util.Collection;
import java.util.List;
import java.util.UUID;

@Repository("v2ProjectRepository")
public interface ProjectRepository extends JpaRepository<Project, UUID>, JpaSpecificationExecutor<Project> {
    /** [programId, projectId] pairs of the projects put in the given programs. */
    @Query("select pid, p.id from V2Project p join p.programIds pid where pid in :programIds")
    List<Object[]> findProgramProjectPairs(Collection<UUID> programIds);

    /** [projectId, programId] pairs of every project put in a program. */
    @Query("select p.id, pid from V2Project p join p.programIds pid")
    List<Object[]> findProjectProgramPairs();

    boolean existsByCodeIgnoreCase(String code);

    boolean existsByCodeIgnoreCaseAndIdNot(String code, UUID id);

    Page<Project> findByNameContainingIgnoreCaseOrCodeContainingIgnoreCase(String name, String code, Pageable pageable);
}
