package com.foxcraft.meapi.auth.domain;

import java.util.Arrays;
import java.util.Optional;

/**
 * How a user signs in. Sign-in now goes through Keycloak (KEYCLOAK: the identity's subject is
 * the Keycloak user id), which handles passwords and federates organisation SSO itself. The
 * other values are kept for identities recorded before Keycloak (and the invitation form).
 */
public enum AuthProvider {
    KEYCLOAK("keycloak", "Single sign-on"),
    PASSWORD("password", "Email and password"),
    GOOGLE("google", "Google"),
    MICROSOFT_ENTRA("microsoft-entra-id", "Microsoft (Entra ID)"),
    /** Unique ID (phone / national ID) + one-time code; reserved for the OTP flow. */
    OTP("otp", "ID and one-time code");

    private final String nextAuthId;
    private final String label;

    AuthProvider(String nextAuthId, String label) {
        this.nextAuthId = nextAuthId;
        this.label = label;
    }

    public String nextAuthId() {
        return nextAuthId;
    }

    public String label() {
        return label;
    }

    /** Accepts the enum name or the NextAuth provider id. */
    public static Optional<AuthProvider> parse(String value) {
        if (value == null)
            return Optional.empty();
        return Arrays.stream(values())
                .filter(p -> p.name().equalsIgnoreCase(value) || p.nextAuthId.equalsIgnoreCase(value))
                .findFirst();
    }
}
