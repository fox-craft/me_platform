package com.foxcraft.meapi.auth.sso;

import com.foxcraft.meapi.auth.domain.AuthProvider;

/** Who the provider says signed in, taken from a verified id_token. */
public record VerifiedIdentity(AuthProvider provider, String subject, String email, String givenName,
        String familyName, String name, String picture) {
}
