package com.foxcraft.meapi.auth.domain;

/**
 * Which programs/projects a user's permissions reach, widest first.
 * GLOBAL: everything, across tenants. TENANT: data owned by (or linked to) the
 * user's tenant and its sub-tenants. PROGRAM / PROJECT: only the programs /
 * projects assigned to the user, within their tenant.
 */
public enum DataScope {
    GLOBAL, TENANT, PROGRAM, PROJECT;

    public boolean widerThan(DataScope other) {
        return other == null || ordinal() < other.ordinal();
    }
}
