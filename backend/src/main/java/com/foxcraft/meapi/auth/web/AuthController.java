package com.foxcraft.meapi.auth.web;

import com.foxcraft.meapi.auth.domain.UserPrincipal;
import com.foxcraft.meapi.auth.dto.response.UserResponse;
import com.foxcraft.meapi.auth.service.CurrentUserService;
import com.foxcraft.meapi.auth.service.UserService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.security.SecurityRequirement;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * The signed-in user. Sign-in itself (passwords, SSO, password resets) happens in Keycloak;
 * the frontend calls /auth/me with the Keycloak access token right after sign-in.
 */
@RestController
@RequestMapping(value = "auth")
@RequiredArgsConstructor
public class AuthController {
    private final CurrentUserService currentUserService;
    private final UserService userService;

    @GetMapping("/me")
    @Operation(summary = "The signed-in user with their roles, effective permissions, data policy and tenant. "
            + "The first call after a Keycloak sign-in links (or, for an unknown user, refuses with "
            + "403 ACCOUNT_NOT_PROVISIONED) the platform user.", security = @SecurityRequirement(name = "bearerAuth"))
    public UserResponse me() {
        UserPrincipal principal = currentUserService.getUserPrincipal();
        return userService.getProfile(principal);
    }
}
