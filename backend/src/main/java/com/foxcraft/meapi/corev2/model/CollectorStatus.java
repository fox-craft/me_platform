package com.foxcraft.meapi.corev2.model;

/** Where a data collector assignment stands in KPI (pushed by the provisioning worker). */
public enum CollectorStatus {
    /** Assigned; the collector and its links are being created in KPI. */
    PENDING,
    /** The collector exists in KPI and its links work. */
    ACTIVE,
    /** Unassigned (or the user deactivated); the collector is being removed from KPI. */
    REVOKING,
    /** KPI refused it; retried by the provisioning worker. */
    FAILED
}
