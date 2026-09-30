package com.foxcraft.meapi.auth.service;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;

import java.time.LocalDateTime;
import java.util.UUID;

import org.springframework.http.HttpStatus;
import org.springframework.security.authentication.AuthenticationManager;
import org.springframework.security.authentication.DisabledException;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.core.userdetails.UserDetails;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionTemplate;
import org.springframework.web.server.ResponseStatusException;

import com.foxcraft.meapi.auth.config.JwtTokenProvider;
import com.foxcraft.meapi.auth.domain.AuthProvider;
import com.foxcraft.meapi.auth.domain.Status;
import com.foxcraft.meapi.auth.domain.User;
import com.foxcraft.meapi.auth.domain.UserIdentity;
import com.foxcraft.meapi.auth.domain.UserPrincipal;
import com.foxcraft.meapi.auth.dto.request.CreatePassword;
import com.foxcraft.meapi.auth.dto.request.SocialLoginRequest;
import com.foxcraft.meapi.auth.exception.AccountAccessException;
import com.foxcraft.meapi.auth.repository.UserRepository;
import com.foxcraft.meapi.auth.sso.IdTokenVerifier;
import com.foxcraft.meapi.auth.sso.VerifiedIdentity;
import com.foxcraft.meapi.auth.dto.request.ForgotPassword;
import com.foxcraft.meapi.auth.dto.request.LoginRequestDto;
import com.foxcraft.meapi.auth.dto.request.PasswordChangeRequest;
import com.foxcraft.meapi.auth.dto.response.GenericResponse;
import com.foxcraft.meapi.auth.dto.response.JwtAuthenticationResponse;
import com.foxcraft.meapi.auth.dto.response.LoginResponse;
import com.foxcraft.meapi.auth.dto.response.UserResponse;
import com.foxcraft.meapi.auth.exception.AppException;
import com.foxcraft.meapi.auth.mapper.UserMapper;
import com.foxcraft.meapi.auth.repository.RefreshTokenRepository;
import com.foxcraft.meapi.lib.AppUtils;
import com.foxcraft.meapi.messaging.AccountEmails;

@Slf4j
@Service
@RequiredArgsConstructor
public class AuthService {

    private final AuthenticationManager authenticationManager;
    private final UserService userService;
    private final JwtTokenProvider tokenProvider;
    private final AccountEmails accountEmails;
    private final RefreshTokenRepository refreshTokenRepository;
    private final UserMapper userMapper;
    private final UserRepository userRepository;
    private final IdTokenVerifier idTokenVerifier;
    private final TransactionTemplate transactionTemplate;

    /** Email + password. Bad credentials are a 401, inactive accounts a 403 (GlobalExceptionHandler). */
    @Transactional
    public LoginResponse login(LoginRequestDto loginRequestDto) {
        Authentication authentication = authenticationManager.authenticate(
                new UsernamePasswordAuthenticationToken(
                        loginRequestDto.getEmail().trim(),
                        loginRequestDto.getPassword()));

        User user = userService.getUserByEmailOrUsername(loginRequestDto.getEmail().trim());
        user.addIdentity(AuthProvider.PASSWORD, null, user.getEmail()).setLastLoginDate(LocalDateTime.now());
        user.setLastLogin(LocalDateTime.now());
        return issueTokens(userService.save(user), authentication);
    }

    /**
     * Google / Microsoft Entra sign-in, after NextAuth's handshake with the provider. The id_token
     * is verified; the account is then matched by provider subject, else by email:
     * - a known, active user: the provider is linked to them (one user, several ways in), empty
     *   profile fields are filled from the provider, and backend tokens are issued;
     * - an unknown email: an access request is recorded, the admin mailbox is emailed and the
     *   sign-in is refused with ACCOUNT_NOT_PROVISIONED (users are only set up by admins).
     */
    public LoginResponse socialLogin(SocialLoginRequest request) {
        AuthProvider provider = AuthProvider.parse(request.provider())
                .filter(p -> p == AuthProvider.GOOGLE || p == AuthProvider.MICROSOFT_ENTRA)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.BAD_REQUEST,
                        "Unsupported sign-in provider: " + request.provider()));
        VerifiedIdentity identity = idTokenVerifier.verify(provider, request.idToken());
        return socialLogin(identity, request.image());
    }

    LoginResponse socialLogin(VerifiedIdentity identity, String fallbackImage) {
        User user = userRepository.findByIdentity(identity.provider(), identity.subject())
                .or(() -> userRepository.findUserByEmail(identity.email()))
                .orElse(null);
        if (user == null) {
            userService.createAccessRequest(identity);
            throw notProvisioned(identity.email());
        }
        return transactionTemplate.execute(status -> signInLinked(user.getId(), identity, fallbackImage));
    }

    private LoginResponse signInLinked(UUID userId, VerifiedIdentity identity, String fallbackImage) {
        User user = userService.getUserById(userId);
        switch (user.getStatus()) {
            case ACCESS_REQUEST -> throw notProvisioned(user.getEmail());
            case DEACTIVATED -> throw new AccountAccessException(AccountAccessException.DEACTIVATED,
                    "Your account (" + user.getEmail() + ") has been deactivated on the IITA M&E platform. "
                            + "Contact your administrator.");
            default -> {
            }
        }
        if (user.getStatus() != Status.ACTIVE) {
            throw notProvisioned(user.getEmail());
        }

        LocalDateTime now = LocalDateTime.now();
        UserIdentity linked = user.addIdentity(identity.provider(), identity.subject(), identity.email());
        if (linked.getSubject() == null) { // invited by an admin, or first sign-in with this provider
            linked.setSubject(identity.subject());
        }
        if (linked.getLinkedDate() == null) {
            linked.setLinkedDate(now);
        }
        linked.setEmail(identity.email());
        linked.setLastLoginDate(now);
        if (isBlank(user.getFirstName()))
            user.setFirstName(identity.givenName() != null ? identity.givenName() : identity.name());
        if (isBlank(user.getLastName()))
            user.setLastName(identity.familyName());
        if (isBlank(user.getImageUrl()))
            user.setImageUrl(identity.picture() != null ? identity.picture() : fallbackImage);
        user.setLastLogin(now);
        user = userService.save(user);

        UserPrincipal principal = UserPrincipal.create(user);
        Authentication authentication = new UsernamePasswordAuthenticationToken(principal, null,
                principal.getAuthorities());
        return issueTokens(user, authentication);
    }

    private LoginResponse issueTokens(User user, Authentication authentication) {
        SecurityContextHolder.getContext().setAuthentication(authentication);
        final JwtAuthenticationResponse accessToken = tokenProvider.generateToken(authentication, "Bearer");
        final JwtAuthenticationResponse refreshToken = tokenProvider.generateToken(authentication, "Refresh");
        refreshTokenRepository.save(refreshToken.getToken(), user);

        return LoginResponse
                .builder()
                .user(userMapper.toResponse(user))
                .accessToken(accessToken)
                .refreshToken(refreshToken)
                .build();
    }

    private static AccountAccessException notProvisioned(String email) {
        return new AccountAccessException(AccountAccessException.NOT_PROVISIONED,
                "Your account (" + email + ") has not been set up on the IITA M&E platform under any entity. "
                        + "An administrator has been notified and will contact you.");
    }

    private static boolean isBlank(String value) {
        return value == null || value.isBlank();
    }

    public LoginResponse refreshAccessToken(String refreshToken) {
        final UUID userId = tokenProvider.getUserIdFromJWT(refreshToken, "Refresh");
        if (userId == null) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN, "Invalid refresh token.");
        }
        final UserDetails currentUserDetails = userService.getUserDetailsById(userId);
        if (!currentUserDetails.isEnabled()) {
            throw new DisabledException("This account is not active");
        }
        final User refreshTokenUserDetails = refreshTokenRepository.findUserDetailsByToken(refreshToken);
        boolean valid = tokenProvider.validateToken(refreshToken, "Refresh") &&
                refreshTokenUserDetails != null &&
                refreshTokenUserDetails.getEmail().equals(currentUserDetails.getUsername());

        if (valid) {
            User user = userService.getUserByEmailOrUsername(currentUserDetails.getUsername());
            Authentication authentication = new UsernamePasswordAuthenticationToken(currentUserDetails, null,
                    currentUserDetails.getAuthorities());
            SecurityContextHolder.getContext().setAuthentication(authentication);

            final JwtAuthenticationResponse accessToken = tokenProvider.generateToken(authentication, "Bearer");
            final JwtAuthenticationResponse newRefreshToken = tokenProvider.generateToken(authentication, "Refresh");
            refreshTokenRepository.save(newRefreshToken.getToken(), user);

            return LoginResponse.builder()
                    .user(userMapper.toResponse(user))
                    .accessToken(accessToken)
                    .refreshToken(newRefreshToken)
                    .build();
        } else {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN, "Invalid refresh token.");
        }
    }

    @Transactional
    public GenericResponse<UserResponse> createPassword(CreatePassword passwordChange, UserPrincipal principal) {
        log.info("Password create request for user {}", principal.getId());
        User user = userService.getUserByEmailOrUsername(principal.getEmail());
        requireActive(user);
        if (userService.passwordDoesNotMatch(passwordChange.getOldPassword(), user.getPassword())) {
            throw new AppException("Wrong password provided");
        }
        user.setPassword(userService.doPasswordEncoding(passwordChange.getNewPassword()));
        user.setSetPassword(false);
        user = userService.save(user);
        return GenericResponse.<UserResponse>builder()
                .message("Password updated")
                .data(userMapper.toResponse(user))
                .build();
    }

    @Transactional
    public GenericResponse<UserResponse> changePassword(PasswordChangeRequest passwordChangeRequest,
            UserPrincipal principal) {
        UUID id = principal.getId();
        User user = userService.getUserById(id);
        requireActive(user);
        log.info("Password change request for user [{}]", user.getId());
        if (userService.passwordDoesNotMatch(passwordChangeRequest.getOldPassword(), user.getPassword())) {
            throw new AppException("Wrong password provided");
        }
        user.setSetPassword(false);
        user.setPassword(userService.doPasswordEncoding(passwordChangeRequest.getNewPassword()));
        log.debug("Password change success for user [{}]", user.getId());

        user = userService.save(user);
        accountEmails.passwordChanged(user); // queued with the change; a mail failure can't undo it
        UserResponse userResponse = userMapper.toResponse(user);
        return GenericResponse.<UserResponse>builder().data(userResponse)
                .message("Password successfully changed")
                .build();
    }

    /**
     * Emails a temporary password (to be replaced at the next sign-in). The account stays
     * active, and the response is the same whether or not the email is known, so it can't be
     * used to find out who has an account.
     */
    @Transactional
    public GenericResponse<UserResponse> forgotPassword(ForgotPassword forgotPassword) {
        String email = forgotPassword.getEmail() == null ? "" : forgotPassword.getEmail().trim();
        userRepository.findUserByEmail(email)
                .filter(user -> user.getStatus() == Status.ACTIVE)
                .ifPresent(user -> {
                    String tempPassword = AppUtils.randomStringGenerator(8);
                    user.setPassword(userService.doPasswordEncoding(tempPassword));
                    user.setSetPassword(true);
                    user.addIdentity(AuthProvider.PASSWORD, null, user.getEmail());
                    accountEmails.passwordReset(userService.save(user), tempPassword, forgotPassword.getRedirectUrl());
                });
        return GenericResponse.<UserResponse>builder()
                .message("If an active account exists for that email, a temporary password has been sent to it.")
                .build();
    }

    private static void requireActive(User user) {
        if (!user.isEnabled()) {
            throw new DisabledException("This account is not active");
        }
    }
}
