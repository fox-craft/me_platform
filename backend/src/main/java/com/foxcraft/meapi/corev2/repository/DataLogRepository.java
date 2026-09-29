package com.foxcraft.meapi.corev2.repository;

import com.foxcraft.meapi.corev2.dto.response.DataLogSummaryResponse;
import com.foxcraft.meapi.corev2.model.DataLog;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.stereotype.Repository;

import java.util.Collection;
import java.util.UUID;

@Repository("v2DataLogRepository")
public interface DataLogRepository extends JpaRepository<DataLog, UUID> {

    /**
     * Listing without the (large) data column. With allProjects false only logs of
     * visibleProjects are listed; the collection must not be empty (pass a placeholder id).
     */
    @Query(value = """
            select new com.foxcraft.meapi.corev2.dto.response.DataLogSummaryResponse(
                d.id, p.id, p.code, pg.id, pg.code, d.assetUid, d.submissionCount, d.createdDate)
            from V2DataLog d left join d.project p left join d.program pg
            where (:projectId is null or p.id = :projectId)
              and (:programId is null or pg.id = :programId)
              and (:assetUid is null or d.assetUid = :assetUid)
              and (:allProjects = true or p.id in :visibleProjects)
            """, countQuery = """
            select count(d) from V2DataLog d left join d.project p left join d.program pg
            where (:projectId is null or p.id = :projectId)
              and (:programId is null or pg.id = :programId)
              and (:assetUid is null or d.assetUid = :assetUid)
              and (:allProjects = true or p.id in :visibleProjects)
            """)
    Page<DataLogSummaryResponse> findSummaries(UUID projectId, UUID programId, String assetUid,
            boolean allProjects, Collection<UUID> visibleProjects, Pageable pageable);
}
