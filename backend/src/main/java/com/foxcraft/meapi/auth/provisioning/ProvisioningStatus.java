package com.foxcraft.meapi.auth.provisioning;

public enum ProvisioningStatus {
    /** Waiting for its first attempt or a retry. */
    PENDING,
    DONE,
    /** Gave up after the last retry; an admin can retry it. */
    FAILED
}
