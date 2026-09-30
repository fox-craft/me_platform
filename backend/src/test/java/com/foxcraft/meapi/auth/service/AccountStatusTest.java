package com.foxcraft.meapi.auth.service;

import com.foxcraft.meapi.auth.config.JwtTokenProvider;
import com.foxcraft.meapi.auth.domain.Status;
import com.foxcraft.meapi.auth.domain.User;
import com.foxcraft.meapi.auth.domain.UserPrincipal;
import com.foxcraft.meapi.auth.dto.request.CreatePassword;
import com.foxcraft.meapi.auth.dto.request.PasswordChangeRequest;
import com.foxcraft.meapi.auth.dto.response.JwtAuthenticationResponse;
import com.foxcraft.meapi.auth.mapper.UserMapper;
import com.foxcraft.meapi.auth.repository.RefreshTokenRepository;
import com.foxcraft.meapi.auth.repository.UserRepository;
import com.foxcraft.meapi.auth.sso.IdTokenVerifier;
import com.foxcraft.meapi.messaging.AccountEmails;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.springframework.security.authentication.AuthenticationManager;
import org.springframework.security.authentication.DisabledException;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.transaction.support.TransactionTemplate;

import java.time.LocalDateTime;
import java.util.HashSet;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class AccountStatusTest {
    private final UserService users = mock(UserService.class);
    private final JwtTokenProvider tokens = mock(JwtTokenProvider.class);
    private final RefreshTokenRepository refreshTokens = new RefreshTokenRepository();
    private final AuthService auth = new AuthService(mock(AuthenticationManager.class), users, tokens,
            mock(AccountEmails.class), refreshTokens, mock(UserMapper.class), mock(UserRepository.class),
            mock(IdTokenVerifier.class), mock(TransactionTemplate.class));

    @AfterEach
    void clearAuthentication() {
        SecurityContextHolder.clearContext();
    }

    @Test
    void deactivatedAccountCannotRefreshEvenWithAValidStoredToken() {
        User user = user(Status.DEACTIVATED);
        refreshTokens.save("refresh", user);
        when(tokens.getUserIdFromJWT("refresh", "Refresh")).thenReturn(user.getId());
        when(tokens.validateToken("refresh", "Refresh")).thenReturn(true);
        when(tokens.generateToken(any(), anyString()))
                .thenReturn(JwtAuthenticationResponse.builder().token("new-token").expiryMs(1).build());
        when(users.getUserDetailsById(user.getId())).thenReturn(UserPrincipal.create(user));
        when(users.getUserByEmailOrUsername(user.getEmail())).thenReturn(user);

        assertThatThrownBy(() -> auth.refreshAccessToken("refresh")).isInstanceOf(DisabledException.class);
        verify(tokens, never()).generateToken(any(), anyString());
    }

    @Test
    void activeAccountCanRefresh() {
        User user = user(Status.ACTIVE);
        refreshTokens.save("refresh", user);
        when(tokens.getUserIdFromJWT("refresh", "Refresh")).thenReturn(user.getId());
        when(tokens.validateToken("refresh", "Refresh")).thenReturn(true);
        when(users.getUserDetailsById(user.getId())).thenReturn(UserPrincipal.create(user));
        when(users.getUserByEmailOrUsername(user.getEmail())).thenReturn(user);
        when(tokens.generateToken(any(), anyString()))
                .thenReturn(JwtAuthenticationResponse.builder().token("new-token").expiryMs(1).build());

        assertThat(auth.refreshAccessToken("refresh").getAccessToken().getToken()).isEqualTo("new-token");
    }

    @Test
    void passwordChangeCannotReactivateAnAccount() {
        User user = user(Status.DEACTIVATED);
        when(users.getUserById(user.getId())).thenReturn(user);

        assertThatThrownBy(() -> auth.changePassword(change(), UserPrincipal.create(user)))
                .isInstanceOf(DisabledException.class);
        assertThat(user.getStatus()).isEqualTo(Status.DEACTIVATED);
        verify(users, never()).save(any());
    }

    @Test
    void passwordCreationCannotReactivateAnAccount() {
        User user = user(Status.DEACTIVATED);
        when(users.getUserByEmailOrUsername(user.getEmail())).thenReturn(user);

        assertThatThrownBy(() -> auth.createPassword(create(), UserPrincipal.create(user)))
                .isInstanceOf(DisabledException.class);
        assertThat(user.getStatus()).isEqualTo(Status.DEACTIVATED);
        verify(users, never()).save(any());
    }

    @Test
    void changingPasswordClearsTheRequirementWithoutChangingActivationDate() {
        User user = user(Status.ACTIVE);
        LocalDateTime activated = user.getDateActivated();
        when(users.getUserById(user.getId())).thenReturn(user);
        when(users.doPasswordEncoding("new")).thenReturn("encoded-new");
        when(users.save(user)).thenReturn(user);

        auth.changePassword(change(), UserPrincipal.create(user));

        assertThat(user.isSetPassword()).isFalse();
        assertThat(user.getDateActivated()).isEqualTo(activated);
        assertThat(user.getPassword()).isEqualTo("encoded-new");
    }

    @Test
    void creatingPasswordClearsTheRequirementWithoutChangingActivationDate() {
        User user = user(Status.ACTIVE);
        LocalDateTime activated = user.getDateActivated();
        when(users.getUserByEmailOrUsername(user.getEmail())).thenReturn(user);
        when(users.doPasswordEncoding("new")).thenReturn("encoded-new");
        when(users.save(user)).thenReturn(user);

        auth.createPassword(create(), UserPrincipal.create(user));

        assertThat(user.isSetPassword()).isFalse();
        assertThat(user.getDateActivated()).isEqualTo(activated);
        assertThat(user.getPassword()).isEqualTo("encoded-new");
    }

    private static PasswordChangeRequest change() {
        return PasswordChangeRequest.builder().oldPassword("old").newPassword("new").build();
    }

    private static CreatePassword create() {
        return CreatePassword.builder().oldPassword("old").newPassword("new").build();
    }

    private static User user(Status status) {
        User user = new User();
        user.setId(UUID.randomUUID());
        user.setEmail("user@iita.org");
        user.setStatus(status);
        user.setPassword("encoded-old");
        user.setRoles(new HashSet<>());
        user.setSetPassword(true);
        user.setDateActivated(LocalDateTime.of(2025, 1, 1, 0, 0));
        return user;
    }
}
