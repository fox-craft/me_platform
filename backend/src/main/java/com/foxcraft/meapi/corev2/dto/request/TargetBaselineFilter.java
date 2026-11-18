package com.foxcraft.meapi.corev2.dto.request;

import com.foxcraft.meapi.corev2.model.TargetBaselineType;
import com.foxcraft.meapi.lib.Quarter;

import java.util.List;
import java.util.UUID;

public record TargetBaselineFilter(
        TargetBaselineType type,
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
        /** true = only institution-level rows (no program, no project); null/false = no such restriction. */
        Boolean institutional) {
}
