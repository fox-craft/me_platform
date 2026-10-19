package com.foxcraft.meapi.auth.sso;

import com.foxcraft.meapi.auth.domain.UserPrincipal;
import lombok.RequiredArgsConstructor;
import org.springframework.core.convert.converter.Converter;
import org.springframework.security.authentication.AbstractAuthenticationToken;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.stereotype.Component;

/**
 * Keycloak access token -> the platform's UserPrincipal, so everything after authentication
 * (@CurrentUser, AccessService, @access.has(...)) works on the user's database access.
 */
@Component
@RequiredArgsConstructor
public class KeycloakJwtAuthenticationConverter implements Converter<Jwt, AbstractAuthenticationToken> {
    private final SignInService signInService;

    @Override
    public AbstractAuthenticationToken convert(Jwt jwt) {
        UserPrincipal principal = signInService.principal(jwt);
        return new UsernamePasswordAuthenticationToken(principal, jwt, principal.getAuthorities());
    }
}
