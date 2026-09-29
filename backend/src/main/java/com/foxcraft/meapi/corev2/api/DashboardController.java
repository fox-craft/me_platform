package com.foxcraft.meapi.corev2.api;

import com.foxcraft.meapi.corev2.dto.request.OutcomeFilter;
import com.foxcraft.meapi.corev2.dto.request.TrendRequest;
import com.foxcraft.meapi.corev2.dto.response.KpiMetricResponse;
import com.foxcraft.meapi.corev2.dto.response.KpiTrendResponse;
import com.foxcraft.meapi.corev2.dto.response.ProgramSummaryResponse;
import com.foxcraft.meapi.corev2.dto.response.ProjectSummaryResponse;
import com.foxcraft.meapi.corev2.service.DashboardService;
import com.foxcraft.meapi.corev2.service.TrendService;
import io.swagger.v3.oas.annotations.Operation;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.UUID;

@RestController("v2DashboardController")
@RequestMapping("/v2/dashboard")
@RequiredArgsConstructor
public class DashboardController {
    private final DashboardService service;
    private final TrendService trendService;

    /** One aggregated value per KPI over the outcomes matching the filter (same filters as GET /v2/outcomes). */
    @GetMapping("/metrics")
    @PreAuthorize("@access.has('dashboard:view')")
    public List<KpiMetricResponse> metrics(OutcomeFilter filter) {
        return service.metrics(filter);
    }

    /**
     * Per KPI, the value, target, progress and variance for each year (granularity YEARS) or each
     * quarter (QUARTERS) of the filtered outcomes: the data behind trendlines. kpiIds is the
     * dashboard's KPIs (all, a program's, a project's); the filter is the same as for /metrics.
     * POST because the KPI list can be long.
     */
    /**
     * Program cards for the institutional dashboard: projects, KPIs, years with data and KPI
     * status counts (for `year`, else each KPI's latest year), per program the caller can see.
     */
    @GetMapping("/program-summaries")
    @Operation(summary = "Per program: projects, KPIs, years with data and KPI status counts")
    @PreAuthorize("@access.has('dashboard:view')")
    public List<ProgramSummaryResponse> programSummaries(@RequestParam(required = false) Integer year) {
        return trendService.programSummaries(year);
    }

    /**
     * Project cards and headers: per project under `programId` (and/or just `projectId`, or `projectIds`), its KPI ids,
     * years with data, KPI status counts (for `year`, else each KPI's latest year) and overall status.
     */
    @GetMapping("/project-summaries")
    @Operation(summary = "Per project: KPI ids, years with data, KPI status counts and overall status")
    @PreAuthorize("@access.has('dashboard:view')")
    public List<ProjectSummaryResponse> projectSummaries(@RequestParam(required = false) UUID programId,
            @RequestParam(required = false) UUID projectId,
            @RequestParam(required = false) List<UUID> projectIds,
            @RequestParam(required = false) Integer year) {
        return trendService.projectSummaries(programId, projectId, projectIds, year);
    }

    @PostMapping("/trends")
    @Operation(summary = "KPI trends per year or quarter: value, target, progress and variance")
    @PreAuthorize("@access.has('dashboard:view')")
    public List<KpiTrendResponse> trends(@Valid @RequestBody TrendRequest request) {
        return trendService.trends(request);
    }
}
