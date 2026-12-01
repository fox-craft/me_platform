package com.foxcraft.meapi.corev2.dto.response;

import com.foxcraft.meapi.corev2.dto.AdminLevelDto;
import com.foxcraft.meapi.corev2.dto.PeriodDto;
import com.foxcraft.meapi.corev2.dto.TrendDto;
import com.foxcraft.meapi.corev2.model.OutcomeStatus;
import com.foxcraft.meapi.lib.dto.AuditResponse;

import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.Map;
import java.util.UUID;

public record KpiOutcomeResponse(
        UUID id,
        MinimalRef kpi,
        MinimalRef program,
        MinimalRef project,
        PeriodDto period,
        AdminLevelDto admin,
        Map<String, String> disaggregate,
        BigDecimal value,
        TrendDto trend,
        Boolean onTrack,
        UUID datasetId,
        OutcomeStatus status,
        String verifiedBy,
        LocalDateTime verifiedDate,
        String flaggedBy,
        LocalDateTime flaggedDate,
        @Deprecated String approvedBy,
        @Deprecated LocalDateTime approvedDate,
        AuditResponse audit,
        BigDecimal numerator,
        BigDecimal denominator,
        BigDecimal pendingValue) {

    /** Aggregate-only view: no sub-national detail and no link to the raw dataset. */
    public KpiOutcomeResponse aggregated() {
        AdminLevelDto country = admin == null ? null : new AdminLevelDto(admin.admin0En(), admin.region(), null);
        return new KpiOutcomeResponse(id, kpi, program, project, period, country, disaggregate, value, trend,
                onTrack, null, status, verifiedBy, verifiedDate, flaggedBy, flaggedDate, approvedBy, approvedDate,
                audit, numerator, denominator, pendingValue);
    }
}
