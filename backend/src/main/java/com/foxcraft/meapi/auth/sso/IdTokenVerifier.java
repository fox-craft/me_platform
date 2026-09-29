package com.foxcraft.meapi.auth.sso;

import com.foxcraft.meapi.auth.domain.AuthProvider;
import com.foxcraft.meapi.config.AppConfig;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.HttpStatus;
import org.springframework.security.oauth2.core.DelegatingOAuth2TokenValidator;
import org.springframework.security.oauth2.core.OAuth2Error;
import org.springframework.security.oauth2.core.OAuth2TokenValidator;
import org.springframework.security.oauth2.core.OAuth2TokenValidatorResult;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.jwt.JwtDecoder;
import org.springframework.security.oauth2.jwt.JwtException;
import org.springframework.security.oauth2.jwt.JwtValidators;
import org.springframework.security.oauth2.jwt.NimbusJwtDecoder;
import org.springframework.stereotype.Component;
import org.springframework.util.StringUtils;
import org.springframework.web.server.ResponseStatusException;

import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Verifies the id_token NextAuth received from Google or Microsoft Entra (signature against
 * the provider's published keys, issuer, audience = our client id, expiry), so the backend
 * never trusts a profile it is merely told about. Decoders are built on first use and cached.
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class IdTokenVerifier {
    static final String GOOGLE_ISSUER = "https://accounts.google.com";

    private final AppConfig appConfig;
    private final Map<AuthProvider, JwtDecoder> decoders = new ConcurrentHashMap<>();

    public VerifiedIdentity verify(AuthProvider provider, String idToken) {
        if (!StringUtils.hasText(idToken)) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "idToken is required");
        }
        Jwt jwt;
        try {
            jwt = decoder(provider).decode(idToken);
        } catch (JwtException e) {
            log.warn("Rejected {} id_token: {}", provider, e.getMessage());
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Invalid " + provider.label() + " sign-in token");
        }
        return switch (provider) {
            case GOOGLE -> google(jwt);
            case MICROSOFT_ENTRA -> entra(jwt);
            default -> throw notSupported(provider);
        };
    }

    private VerifiedIdentity google(Jwt jwt) {
        if (!Boolean.TRUE.equals(jwt.getClaimAsBoolean("email_verified"))) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "The Google account's email is not verified");
        }
        return new VerifiedIdentity(AuthProvider.GOOGLE, jwt.getSubject(), email(jwt.getClaimAsString("email")),
                jwt.getClaimAsString("given_name"), jwt.getClaimAsString("family_name"),
                jwt.getClaimAsString("name"), jwt.getClaimAsString("picture"));
    }

    /** Entra: "oid" is the user's stable id across apps; the email may only be in preferred_username. */
    private VerifiedIdentity entra(Jwt jwt) {
        String subject = jwt.hasClaim("oid") ? jwt.getClaimAsString("oid") : jwt.getSubject();
        String email = jwt.hasClaim("email") ? jwt.getClaimAsString("email") : jwt.getClaimAsString("preferred_username");
        return new VerifiedIdentity(AuthProvider.MICROSOFT_ENTRA, subject, email(email),
                jwt.getClaimAsString("given_name"), jwt.getClaimAsString("family_name"),
                jwt.getClaimAsString("name"), null);
    }

    private static String email(String email) {
        if (!StringUtils.hasText(email) || !email.contains("@")) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "The sign-in token carries no email address");
        }
        return email.trim().toLowerCase();
    }

    private JwtDecoder decoder(AuthProvider provider) {
        return decoders.computeIfAbsent(provider, this::build);
    }

    private JwtDecoder build(AuthProvider provider) {
        String issuer;
        String audience;
        switch (provider) {
            case GOOGLE -> {
                issuer = GOOGLE_ISSUER;
                audience = appConfig.getAuth().getGoogle().getClientId();
            }
            case MICROSOFT_ENTRA -> {
                AppConfig.Entra entra = appConfig.getAuth().getEntra();
                issuer = StringUtils.hasText(entra.getTenantId())
                        ? "https://login.microsoftonline.com/" + entra.getTenantId() + "/v2.0"
                        : null;
                audience = entra.getClientId();
            }
            default -> throw notSupported(provider);
        }
        if (!StringUtils.hasText(issuer) || !StringUtils.hasText(audience)) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    provider.label() + " sign-in is not configured on the server");
        }
        NimbusJwtDecoder decoder = NimbusJwtDecoder.withIssuerLocation(issuer).build();
        OAuth2TokenValidator<Jwt> audienceValidator = jwt -> jwt.getAudience() != null
                && jwt.getAudience().contains(audience)
                        ? OAuth2TokenValidatorResult.success()
                        : OAuth2TokenValidatorResult.failure(
                                new OAuth2Error("invalid_token", "The token was not issued for this application", null));
        decoder.setJwtValidator(new DelegatingOAuth2TokenValidator<>(
                JwtValidators.createDefaultWithIssuer(issuer), audienceValidator));
        return decoder;
    }

    private static ResponseStatusException notSupported(AuthProvider provider) {
        return new ResponseStatusException(HttpStatus.BAD_REQUEST, "Unsupported sign-in provider: " + provider);
    }
}
