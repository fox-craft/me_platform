package com.foxcraft.meapi.auth.provisioning;

/** A system a platform user is provisioned in. Each has a {@link ProvisioningHandler}. */
public enum ProvisioningTarget {
    /** The sign-in account: profile, tenant, roles, invitation. */
    KEYCLOAK,
    /** KoboToolbox: the user's data collectors (personal form links), see KoboCollectorProvisioner. */
    KOBO
}
