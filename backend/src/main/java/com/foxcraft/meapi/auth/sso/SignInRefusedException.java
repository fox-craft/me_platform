package com.foxcraft.meapi.auth.sso;

import org.springframework.security.core.AuthenticationException;

/**
 * A valid Keycloak token whose user may not use the platform (not set up, deactivated).
 * Answered 403 {status, error: code, message} by JwtAuthenticationEntryPoint; the codes are
 * AccountAccessException's, which the frontend maps to messages (lib/auth-errors.ts).
 */
public class SignInRefusedException extends AuthenticationException {
    private final String code;

    public SignInRefusedException(String code, String message) {
        super(message);
        this.code = code;
    }

    public String getCode() {
        return code;
    }
}
