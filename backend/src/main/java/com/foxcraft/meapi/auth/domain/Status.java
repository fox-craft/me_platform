package com.foxcraft.meapi.auth.domain;

public enum Status {
    ACCESS_REQUEST, PENDING,
    /** Invited: saved locally while the account is provisioned in Keycloak (see auth/provisioning). */
    PENDING_ACTIVATION,
    ACTIVE, DEACTIVATED
}
