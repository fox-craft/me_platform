package com.foxcraft.meapi.auth.dto.request;

import jakarta.validation.constraints.NotBlank;

/**
 * Sent by the frontend (NextAuth signIn callback) after Google/Entra authenticated the user.
 * provider: NextAuth's id ("google", "microsoft-entra-id") or the AuthProvider name.
 * idToken: the provider's id_token (account.id_token), verified by the backend; identity and
 * email come only from it. image: optional fallback profile picture (Entra tokens carry none).
 */
public record SocialLoginRequest(@NotBlank String provider, @NotBlank String idToken, String name, String image) {
}
