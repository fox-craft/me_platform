package com.foxcraft.meapi.auth.service;

import com.foxcraft.meapi.auth.config.JwtTokenProvider;
import com.foxcraft.meapi.auth.domain.AuthProvider;
import com.foxcraft.meapi.auth.domain.Status;
import com.foxcraft.meapi.auth.domain.User;
import com.foxcraft.meapi.auth.dto.response.JwtAuthenticationResponse;
import com.foxcraft.meapi.auth.dto.response.LoginResponse;
import com.foxcraft.meapi.auth.exception.AccountAccessException;
import com.foxcraft.meapi.auth.mapper.UserMapper;
import com.foxcraft.meapi.auth.repository.RefreshTokenRepository;
import com.foxcraft.meapi.auth.repository.UserRepository;
import com.foxcraft.meapi.auth.sso.IdTokenVerifier;
import com.foxcraft.meapi.auth.sso.VerifiedIdentity;
import com.foxcraft.meapi.messaging.AccountEmails;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.security.authentication.AuthenticationManager;
import org.springframework.transaction.support.TransactionCallback;
import org.springframework.transaction.support.TransactionTemplate;

import java.util.HashSet;
import java.util.Optional;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class SocialLoginTest {
    private final UserService userService = mock(UserService.class);
    private final UserRepository userRepository = mock(UserRepository.class);
    private final JwtTokenProvider tokenProvider = mock(JwtTokenProvider.class);
    private final TransactionTemplate transactionTemplate = mock(TransactionTemplate.class);
    private final AuthService authService = new AuthService(mock(AuthenticationManager.class), userService,
            tokenProvider, mock(AccountEmails.class), new RefreshTokenRepository(), mock(UserMapper.class),
            userRepository, mock(IdTokenVerifier.class), transactionTemplate);

    private static final VerifiedIdentity GOOGLE = new VerifiedIdentity(AuthProvider.GOOGLE, "google-sub-1",
            "amaka@iita.org", "Amaka", "Okafor", "Amaka Okafor", "https://img/amaka.png");

    @BeforeEach
    @SuppressWarnings("unchecked")
    void setUp() {
        when(transactionTemplate.execute(any())).thenAnswer(
                inv -> ((TransactionCallback<Object>) inv.getArgument(0)).doInTransaction(null));
        when(tokenProvider.generateToken(any(), anyString()))
                .thenReturn(JwtAuthenticationResponse.builder().token("t").expiryMs(1).build());
        when(userService.save(any())).thenAnswer(inv -> inv.getArgument(0));
        when(userRepository.findByIdentity(any(), any())).thenReturn(Optional.empty());
    }

    @Test
    void passwordUserSigningInWithGoogleGetsGoogleLinked() {
        User user = user(Status.ACTIVE);
        user.addIdentity(AuthProvider.PASSWORD, null, user.getEmail());
        when(userRepository.findUserByEmail("amaka@iita.org")).thenReturn(Optional.of(user));
        when(userService.getUserById(user.getId())).thenReturn(user);

        LoginResponse response = authService.socialLogin(GOOGLE, null);

        assertThat(response.getAccessToken().getToken()).isEqualTo("t");
        assertThat(user.getAuthProviders()).containsExactlyInAnyOrder(AuthProvider.PASSWORD, AuthProvider.GOOGLE);
        assertThat(user.identity(AuthProvider.GOOGLE).orElseThrow().getSubject()).isEqualTo("google-sub-1");
        assertThat(user.getFirstName()).isEqualTo("Grace"); // existing names are kept
        assertThat(user.getImageUrl()).isEqualTo("https://img/amaka.png"); // empty ones are filled
        assertThat(user.getLastLogin()).isNotNull();
    }

    @Test
    void invitedGoogleIdentityGetsItsSubjectOnFirstSignIn() {
        User user = user(Status.ACTIVE);
        user.addIdentity(AuthProvider.GOOGLE, null, user.getEmail());
        when(userRepository.findUserByEmail("amaka@iita.org")).thenReturn(Optional.of(user));
        when(userService.getUserById(user.getId())).thenReturn(user);

        authService.socialLogin(GOOGLE, null);

        assertThat(user.getIdentities()).hasSize(1);
        assertThat(user.identity(AuthProvider.GOOGLE).orElseThrow().getSubject()).isEqualTo("google-sub-1");
    }

    @Test
    void unknownEmailBecomesAnAccessRequestAndIsRefused() {
        when(userRepository.findUserByEmail("amaka@iita.org")).thenReturn(Optional.empty());

        assertThatThrownBy(() -> authService.socialLogin(GOOGLE, null))
                .isInstanceOf(AccountAccessException.class)
                .extracting("code").isEqualTo(AccountAccessException.NOT_PROVISIONED);
        verify(userService).createAccessRequest(GOOGLE);
    }

    @Test
    void pendingAccessRequestIsRefusedWithoutAnotherRequest() {
        User user = user(Status.ACCESS_REQUEST);
        when(userRepository.findByIdentity(AuthProvider.GOOGLE, "google-sub-1")).thenReturn(Optional.of(user));
        when(userService.getUserById(user.getId())).thenReturn(user);

        assertThatThrownBy(() -> authService.socialLogin(GOOGLE, null))
                .extracting("code").isEqualTo(AccountAccessException.NOT_PROVISIONED);
        verify(userService, never()).createAccessRequest(any());
    }

    @Test
    void deactivatedUserIsRefused() {
        User user = user(Status.DEACTIVATED);
        when(userRepository.findUserByEmail("amaka@iita.org")).thenReturn(Optional.of(user));
        when(userService.getUserById(user.getId())).thenReturn(user);

        assertThatThrownBy(() -> authService.socialLogin(GOOGLE, null))
                .extracting("code").isEqualTo(AccountAccessException.DEACTIVATED);
    }

    private static User user(Status status) {
        User user = new User();
        user.setId(UUID.randomUUID());
        user.setEmail("amaka@iita.org");
        user.setFirstName("Grace");
        user.setLastName("Mwangi");
        user.setStatus(status);
        user.setRoles(new HashSet<>());
        user.setIdentities(new HashSet<>());
        user.setProgramIds(new HashSet<>());
        user.setProjectIds(new HashSet<>());
        return user;
    }
}
