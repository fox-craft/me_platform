package com.foxcraft.meapi.corev2.dto.request;

import com.foxcraft.meapi.corev2.model.OutcomeStatus;
import com.foxcraft.meapi.lib.Quarter;

import java.util.List;
import java.util.UUID;

/**
 * Query filters over KpiOutcome fields. {@code disaggregate} takes repeated
 * {@code key:value} pairs, e.g. {@code ?disaggregate=sex:female}.
 */
public record OutcomeFilter(
        UUID kpiId,
        String kpiCode,
        UUID programId,
        UUID projectId,
        Integer year,
        Quarter quarter,
        Integer month,
        String admin0En,
        String region,
        String admin1En,
        List<String> disaggregate,
        OutcomeStatus status,
        Boolean onTrack,
        UUID datasetId) {
}
