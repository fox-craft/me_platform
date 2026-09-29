package com.foxcraft.meapi.auth.web;

import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.security.SecurityRequirement;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.foxcraft.meapi.auth.dto.request.CreatePassword;
import com.foxcraft.meapi.auth.dto.request.ForgotPassword;
import com.foxcraft.meapi.auth.dto.request.LoginRequestDto;
import com.foxcraft.meapi.auth.dto.request.PasswordChangeRequest;
import com.foxcraft.meapi.auth.dto.request.RefreshTokenRequestDto;
import com.foxcraft.meapi.auth.dto.request.SocialLoginRequest;
import com.foxcraft.meapi.auth.dto.response.GenericResponse;
import com.foxcraft.meapi.auth.dto.response.LoginResponse;
import com.foxcraft.meapi.auth.dto.response.UserResponse;
import com.foxcraft.meapi.auth.service.AuthService;
import com.foxcraft.meapi.auth.service.CurrentUserService;
import com.foxcraft.meapi.auth.service.UserService;

@RestController
@RequestMapping(value = "auth")
@RequiredArgsConstructor
public class AuthController {
    private final CurrentUserService authenticationFacade;
    private final AuthService authService;
    private final UserService userService;

    @PostMapping(value = "/login")
    public LoginResponse login(@Valid @RequestBody LoginRequestDto loginRequestDto) {
        return authService.login(loginRequestDto);
    }

    @PostMapping("/social")
    @Operation(summary = "Sign in with Google / Microsoft Entra: exchange the provider's id_token for platform tokens. "
            + "Links the provider to the user with that email; unknown emails get 403 ACCOUNT_NOT_PROVISIONED "
            + "and are reported to the admins.")
    public LoginResponse socialLogin(@Valid @RequestBody SocialLoginRequest request) {
        return authService.socialLogin(request);
    }

    @GetMapping("/me")
    @Operation(summary = "The logged in user with their roles, effective permissions, data policy and tenant", security = @SecurityRequirement(name = "bearerAuth"))
    public UserResponse me() {
        return userService.getUser(authenticationFacade.getUserPrincipal().getId());
    }

    @PostMapping("/refresh")
    public LoginResponse refreshAccessToken(@RequestBody RefreshTokenRequestDto request) {
        return authService.refreshAccessToken(request.getRefreshToken());
    }

    @PostMapping(value = "/change-password")
    @Operation(summary = "Change password for logged in users", security = @SecurityRequirement(name = "bearerAuth"))
    public GenericResponse<UserResponse> changePassword(
            @Valid @RequestBody PasswordChangeRequest passwordChangeRequest) {
        return authService.changePassword(passwordChangeRequest,
                authenticationFacade.getUserPrincipal());
    }

    @PostMapping(value = "/create-password")
    @Operation(summary = "Create password for users using the forgot password flow")
    public GenericResponse<UserResponse> changePassword(@Valid @RequestBody CreatePassword createPassword) {

        return authService.createPassword(createPassword, authenticationFacade.getUserPrincipal());
    }

    @PostMapping(value = "/forgot-password")
    @Operation(summary = "Start forgot password flow")
    public GenericResponse<UserResponse> forgotPassword(@Valid @RequestBody ForgotPassword forgotPassword) {
        return authService.forgotPassword(forgotPassword);
    }

}
