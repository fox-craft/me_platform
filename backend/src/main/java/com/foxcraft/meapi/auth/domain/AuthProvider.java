package com.foxcraft.meapi.auth.domain;

import java.util.Arrays;
import java.util.Optional;

/**
 * How a user signs in. One user (email) may have several. nextAuthId is the provider
 * id the frontend's NextAuth config uses (frontend/src/auth.ts).
 */
public enum AuthProvider {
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
