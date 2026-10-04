package com.foxcraft.meapi.corev2.dto.response;

import com.foxcraft.meapi.corev2.model.CollectorStatus;

import java.util.UUID;

/**
 * A form linked to a project.
 *
 * @param indicatorCount how many of the project's indicators (ProjectKpis) map blocks of it
 * @param collectorCount how many users are assigned to it as data collectors
 * @param myCollector    the caller's own data collector link, when they are assigned
 */
public record ProjectFormResponse(
        UUID id,
        MinimalRef project,
        String assetUid,
        String name,
        String owner,
        String formbuilderUrl,
        long indicatorCount,
        long collectorCount,
        MyCollector myCollector) {

    /** The caller's personal links: status ACTIVE once KPI has created them. */
    public record MyCollector(UUID id, CollectorStatus status, String enketoUrl, String collectUrl) {
    }
}
