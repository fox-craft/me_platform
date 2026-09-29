package com.foxcraft.meapi.corev2.dto.request;

import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.Size;

import java.util.Set;
import java.util.UUID;

/**
 * POST /v2/dashboard/trends. kpiIds: the KPIs of the dashboard being drawn (all KPIs for the
 * institutional view, a program's linked KPIs, a project's indicators). filter: the usual
 * outcome filters (program, project, period, admin area, disaggregate, status…), applied to
 * outcomes and, where they make sense, to targets. granularity defaults to YEARS.
 */
public record TrendRequest(
        @NotEmpty @Size(max = 500) Set<UUID> kpiIds,
        OutcomeFilter filter,
        TrendGranularity granularity) {
}
