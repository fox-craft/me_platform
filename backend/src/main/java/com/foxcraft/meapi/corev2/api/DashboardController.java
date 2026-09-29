package com.foxcraft.meapi.corev2.api;

import com.foxcraft.meapi.corev2.dto.request.OutcomeFilter;
import com.foxcraft.meapi.corev2.dto.response.KpiMetricResponse;
import com.foxcraft.meapi.corev2.service.DashboardService;
import lombok.RequiredArgsConstructor;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@RestController("v2DashboardController")
@RequestMapping("/v2/dashboard")
@RequiredArgsConstructor
public class DashboardController {
    private final DashboardService service;

    /** One aggregated value per KPI over the outcomes matching the filter (same filters as GET /v2/outcomes). */
    @GetMapping("/metrics")
    @PreAuthorize("@access.has('dashboard:view')")
    public List<KpiMetricResponse> metrics(OutcomeFilter filter) {
        return service.metrics(filter);
    }
}
