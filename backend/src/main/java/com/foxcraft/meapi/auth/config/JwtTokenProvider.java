package com.foxcraft.meapi.auth.config;

import io.jsonwebtoken.Claims;
import io.jsonwebtoken.ExpiredJwtException;
import io.jsonwebtoken.Jws;
import io.jsonwebtoken.Jwts;
import io.jsonwebtoken.MalformedJwtException;
import io.jsonwebtoken.UnsupportedJwtException;
import io.jsonwebtoken.io.Decoders;
import io.jsonwebtoken.security.Keys;
import io.jsonwebtoken.security.SignatureException;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.security.core.Authentication;
import org.springframework.stereotype.Component;

import com.foxcraft.meapi.auth.domain.UserPrincipal;
import com.foxcraft.meapi.auth.dto.response.JwtAuthenticationResponse;
import com.foxcraft.meapi.config.AppConfig;

import javax.crypto.SecretKey;
import java.util.Date;
import java.util.UUID;

@Slf4j
@Component
@RequiredArgsConstructor
public class JwtTokenProvider {

    private final AppConfig appConfig;

    private SecretKey getSigningKey(String tokenType) {
        final String jwtSecret = appConfig.getSecurity().getJwt().getSecret();
        final String refreshSecret = appConfig.getSecurity().getRefresh().getSecret();
        ;

        String secret = tokenType.equals("Bearer") ? jwtSecret : refreshSecret;
        return Keys.hmacShaKeyFor(Decoders.BASE64.decode(secret));
    }

    public JwtAuthenticationResponse generateToken(Authentication authentication, String tokenType) {
        final long jwtExpirationInMs = appConfig.getSecurity().getJwt().getExpiration();
        final long refreshExpirationInMs = appConfig.getSecurity().getRefresh().getExpiration();
        final UserPrincipal userPrincipal = (UserPrincipal) authentication.getPrincipal();
        // TODO Validate userPrincipal for potential NPE
        Date now = new Date();
        final long tokenTimeToLive = tokenType.equals("Bearer") ? jwtExpirationInMs : refreshExpirationInMs;
        Date expiryDate = new Date(now.getTime() + tokenTimeToLive);

        final var jwt = Jwts.builder()
                .subject(String.valueOf(userPrincipal.getId()))
                .issuedAt(new Date())
                .expiration(expiryDate)
                .signWith(getSigningKey(tokenType))
                .compact();

        return JwtAuthenticationResponse.builder()
                .token(jwt)
                .tokenType(tokenType)
                .expiryMs(expiration(tokenType, jwtExpirationInMs, refreshExpirationInMs))
                .build();
    }

    private Long expiration(String tokenType, long jwtExpirationInMs, long refreshExpirationInMs) {
        return tokenType.equals("Bearer") ? jwtExpirationInMs : refreshExpirationInMs;
    }

    public UUID getUserIdFromJWT(String token, String tokenType) {
        Jws<Claims> jwt = Jwts.parser()
                .verifyWith(getSigningKey(tokenType)) // Use setSigningKey() on the Builder
                .build() // Build the immutable parser
                .parseSignedClaims(token);

        return UUID.fromString(jwt.getPayload().getSubject());
    }

    public boolean validateToken(String authToken, String tokenType) {
        try {
            Jwts.parser()
                    .verifyWith((SecretKey) getSigningKey(tokenType)) // Replaces setSigningKey(Key), using
                                                                      // verifyWith(SecretKey)
                    .build()
                    .parseSignedClaims(authToken);
            return true;
        } catch (MalformedJwtException ex) {
            log.error("Invalid JWT token");
        } catch (ExpiredJwtException ex) {
            log.error("Expired JWT token");
        } catch (UnsupportedJwtException ex) {
            log.error("Unsupported JWT token");
        } catch (IllegalArgumentException ex) {
            log.error("JWT claims string is empty.");
        } catch (SignatureException ex) { // Use non-deprecated SignatureException
            log.error("JWT signature does not match locally computed signature.");
        }
        return false;
    }
}