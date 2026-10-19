package com.foxcraft.meapi.auth.sso;

/** A Keycloak Admin REST API call failed (Keycloak down, refused, or misconfigured). */
public class KeycloakAdminException extends RuntimeException {
    private final int status;

    public KeycloakAdminException(int status, String message, Throwable cause) {
        super(message, cause);
        this.status = status;
    }

    /** The HTTP status Keycloak answered, or 0 when it couldn't be reached. */
    public int status() {
        return status;
    }
}
