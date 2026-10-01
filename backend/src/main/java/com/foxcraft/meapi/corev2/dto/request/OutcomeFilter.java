package com.foxcraft.meapi.corev2.dto.request;

import com.foxcraft.meapi.corev2.model.OutcomeStatus;
import com.foxcraft.meapi.lib.Quarter;

import java.util.List;
import java.util.UUID;

/**
 * Query filters over KpiOutcome fields. Every field takes several values (repeat the query
 * param, or a JSON array): an outcome matches when, for each field given, it has one of its
 * values. A quarter also matches the outcomes reported for one of its months.
 * {@code disaggregate} takes {@code key:value} pairs, e.g. {@code ?disaggregate=sex:female};
 * values of one key are alternatives (sex:female or sex:male), different keys combine
 * (sex:female with age_group:youth).
 */
public record OutcomeFilter(
        List<UUID> kpiId,
        List<String> kpiCode,
        List<UUID> programId,
        List<UUID> projectId,
        List<Integer> year,
        List<Quarter> quarter,
        List<Integer> month,
        List<String> admin0En,
        List<String> region,
        List<String> admin1En,
        List<String> disaggregate,
        List<OutcomeStatus> status,
        Boolean onTrack,
        List<UUID> datasetId) {

    public static final OutcomeFilter NONE = new OutcomeFilter(null, null, null, null, null, null, null, null,
            null, null, null, null, null, null);

    /** The same filter, limited to one program. */
    public OutcomeFilter withProgram(UUID id) {
        return new OutcomeFilter(kpiId, kpiCode, List.of(id), projectId, year, quarter, month, admin0En, region,
                admin1En, disaggregate, status, onTrack, datasetId);
    }

    /** The same filter, limited to one project. */
    public OutcomeFilter withProject(UUID id) {
        return new OutcomeFilter(kpiId, kpiCode, programId, List.of(id), year, quarter, month, admin0En, region,
                admin1En, disaggregate, status, onTrack, datasetId);
    }

    /** The same filter over one KPI's rows of every disaggregate. */
    public OutcomeFilter forBreakdownOf(UUID kpi) {
        return new OutcomeFilter(List.of(kpi), null, programId, projectId, year, quarter, month, admin0En, region,
                admin1En, null, status, onTrack, datasetId);
    }
}
