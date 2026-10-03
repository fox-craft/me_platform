package com.foxcraft.meapi.auth.provisioning;

/** What a provisioning task does for its user in its target system. All are idempotent. */
public enum ProvisioningAction {
    /** Create (or adopt) the account, bring it up to date, then send the set-password invitation. */
    INVITE,
    /** Bring the account up to date: profile, tenant, roles, enabled (and end sessions when deactivated). */
    SYNC,
    /** Email a link to choose a new password. */
    RESET_PASSWORD,
    /** The configured first super admin: SYNC, plus the configured password when the account has none. */
    BOOTSTRAP_ADMIN
}
