package com.foxcraft.meapi.corev2.api;

import com.foxcraft.meapi.corev2.dto.request.OutcomeFilter;
import com.foxcraft.meapi.corev2.dto.request.TrendRequest;
import com.foxcraft.meapi.corev2.dto.response.FilterOptionsResponse;
import com.foxcraft.meapi.corev2.dto.response.KpiBreakdownResponse;
import com.foxcraft.meapi.corev2.dto.response.KpiDetailResponse;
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
import org.springframework.web.bind.annotation.PathVariable;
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
     * status counts (each KPI's latest year with data), per program the caller can see, over the
     * outcomes matching the filter.
     */
    @GetMapping("/program-summaries")
    @Operation(summary = "Per program: projects, KPIs, years with data and KPI status counts")
    @PreAuthorize("@access.has('dashboard:view')")
    public List<ProgramSummaryResponse> programSummaries(OutcomeFilter filter) {
        return trendService.programSummaries(filter);
    }

    /**
     * Project cards and headers: per project under the filter's programs (and/or just its projects, or `projectIds`),
     * its KPI ids, years with data, KPI status counts (each KPI's latest year with data) and overall status, over
     * the outcomes matching the filter.
     */
    @GetMapping("/project-summaries")
    @Operation(summary = "Per project: KPI ids, years with data, KPI status counts and overall status")
    @PreAuthorize("@access.has('dashboard:view')")
    public List<ProjectSummaryResponse> projectSummaries(@RequestParam(required = false) List<UUID> projectIds,
            OutcomeFilter filter) {
        return trendService.projectSummaries(projectIds, filter);
    }

    /**
     * One KPI's values by disaggregate (sex, age group, …) per year, over the outcomes matching
     * the filter (kpiId required; its disaggregate is ignored). Empty when the KPI has no
     * breakdown rows the caller may see.
     */
    @GetMapping("/breakdowns")
    @Operation(summary = "A KPI's yearly values along each of its disaggregates")
    @PreAuthorize("@access.has('dashboard:view')")
    public List<KpiBreakdownResponse> breakdowns(OutcomeFilter filter) {
        return trendService.breakdowns(filter);
    }

    /**
     * One KPI in depth, for comparing it across programs and projects: its institution-level
     * figures, the number of programs and projects reporting it and how many are on track, at
     * risk or off track, and each one's own performance. Heavier than /metrics (one trend per
     * program and project), hence its own endpoint.
     */
    @GetMapping("/kpis/{kpiId}/detail")
    @Operation(summary = "A KPI's metrics at institution level and per program and project reporting it")
    @PreAuthorize("@access.has('dashboard:view')")
    public KpiDetailResponse kpiDetail(@PathVariable UUID kpiId, OutcomeFilter filter) {
        return trendService.kpiDetail(kpiId, filter);
    }

    /**
     * The years, admin areas and disaggregates found in the outcomes the caller can see, within
     * the filter's programs/projects: the choices of the dashboard filters.
     */
    @GetMapping("/filter-options")
    @Operation(summary = "Years, admin areas and disaggregates the outcomes can be filtered by")
    @PreAuthorize("@access.has('dashboard:view')")
    public FilterOptionsResponse filterOptions(OutcomeFilter filter) {
        return service.filterOptions(filter);
    }

    @PostMapping("/trends")
    @Operation(summary = "KPI trends per year or quarter: value, target, progress and variance")
    @PreAuthorize("@access.has('dashboard:view')")
    public List<KpiTrendResponse> trends(@Valid @RequestBody TrendRequest request) {
        return trendService.trends(request);
    }
}
