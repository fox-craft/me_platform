package com.foxcraft.meapi.corev2.dto.response;

import com.foxcraft.meapi.corev2.model.AdminAreas;
import com.foxcraft.meapi.corev2.model.ProjectStatus;
import com.foxcraft.meapi.corev2.model.KpiStatus;

import java.math.BigDecimal;
import java.util.List;
import java.util.UUID;

/**
 * A project card / project dashboard header. Status counts are over the project's KPIs (under
 * `programId` when given), each judged on the requested year (else its latest year with data)
 * with the project's own outcomes.
 *
 * @param programIds the programs the project reports KPIs under (only `programId` when filtered by it)
 * @param kpiIds  the project's KPIs (that the caller can see), for fetching its trends
 * @param status  the worst status among KPIs with a target; NO_TARGET when none has one
 * @param budget  the total project budget, in `currency`
 * @param projectStatus where the project is in its life (planned, active, …); null when not set
 */
public record ProjectSummaryResponse(
        UUID projectId,
        String code,
        String name,
        String summary,
        String currency,
        UUID programId,
        List<UUID> programIds,
        List<UUID> kpiIds,
        Integer firstYear,
        Integer lastYear,
        long onTrack,
        long atRisk,
        long offTrack,
        long noTarget,
        long outcomeCount,
        KpiStatus status,
        Integer startYear,
        Integer endYear,
        BigDecimal budget,
        ProjectStatus projectStatus,
        MinimalUser manager,
        AdminAreas areas) {
}
