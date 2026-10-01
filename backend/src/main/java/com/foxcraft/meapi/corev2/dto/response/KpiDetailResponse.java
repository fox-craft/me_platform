package com.foxcraft.meapi.corev2.dto.response;

import com.foxcraft.meapi.corev2.model.AggregationMethod;
import com.foxcraft.meapi.corev2.model.KpiStatus;

import java.math.BigDecimal;
import java.util.List;
import java.util.UUID;

/**
 * One KPI in depth, for comparing it across the levels it is reported at: its institution-level
 * figures, how many programs and projects report it and how they stand, and each program's and
 * project's own performance. Every figure is from that level's own outcomes (a program's is not
 * the sum of its projects'), each judged on its latest year with data among the filtered outcomes.
 *
 * @param institution    the KPI over all visible outcomes matching the filter
 * @param programStatus  how the programs reporting the KPI stand
 * @param projectStatus  how the projects reporting it stand (one per project and program it reports under)
 * @param programs       the programs the KPI is linked to, by code
 * @param projects       the projects reporting it, by code; a project reporting it under two
 *                       programs has an entry for each
 */
public record KpiDetailResponse(
        UUID kpiId,
        String kpiCode,
        String kpiName,
        String details,
        String category,
        String unit,
        AggregationMethod aggregationMethod,
        Performance institution,
        long programCount,
        long projectCount,
        StatusCounts programStatus,
        StatusCounts projectStatus,
        List<Performance> programs,
        List<Performance> projects) {

    public record StatusCounts(long onTrack, long atRisk, long offTrack, long noTarget) {
    }

    /**
     * The KPI at one level (the institution, a program or a project).
     *
     * @param id          the program or project; null for the institution
     * @param programId   for a project: the program it reports the KPI under
     * @param year        the latest year with data, the one the headline figures are for; null without data
     * @param outcomeCount outcomes over all the years
     * @param points      one per year with outcomes or targets, oldest first
     */
    public record Performance(
            UUID id,
            String code,
            String name,
            UUID programId,
            String programCode,
            Integer year,
            BigDecimal value,
            BigDecimal target,
            BigDecimal baseline,
            Double progress,
            Double variance,
            KpiStatus status,
            long outcomeCount,
            List<TrendPointResponse> points) {
    }
}
