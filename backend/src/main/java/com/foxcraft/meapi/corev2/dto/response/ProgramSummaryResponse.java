package com.foxcraft.meapi.corev2.dto.response;

import com.foxcraft.meapi.corev2.model.AdminAreas;

import java.math.BigDecimal;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * A program card on the institutional dashboard. The status counts are over the program's KPIs,
 * each judged on its value for the requested year (else its latest year with data) against its
 * target, with the program's own outcomes — never by adding up project figures.
 *
 * @param projects  projects reporting KPIs under the program (that the caller can see)
 * @param projectIds those projects' ids, e.g. to roll up their activity progress
 * @param kpis      KPIs linked to the program (that the caller can see)
 * @param firstYear first year with outcomes, null without data
 * @param lastYear  last year with outcomes, null without data
 * @param noTarget  KPIs without data or without a target for the year
 * @param startYear the program's start year, else the earliest of its projects; null when none has one
 * @param endYear   the program's end year, else the latest of its projects
 * @param budgets   the program's grant value by its currency, else its projects' total budgets summed per
 *                  currency ("" for none); amounts in different currencies are never added together
 * @param areas     the regions, countries and sub-national areas recorded on the program, else those
 *                  its projects cover
 */
public record ProgramSummaryResponse(
        UUID programId,
        String code,
        String name,
        String summary,
        long projects,
        List<UUID> projectIds,
        long kpis,
        Integer firstYear,
        Integer lastYear,
        long onTrack,
        long atRisk,
        long offTrack,
        long noTarget,
        long outcomeCount,
        Integer startYear,
        Integer endYear,
        Map<String, BigDecimal> budgets,
        AdminAreas areas) {
}
