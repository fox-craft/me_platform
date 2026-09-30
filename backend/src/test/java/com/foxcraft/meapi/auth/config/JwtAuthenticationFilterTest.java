package com.foxcraft.meapi.auth.config;

import com.foxcraft.meapi.auth.service.UserService;
import org.junit.jupiter.api.Test;
import org.springframework.security.authentication.DisabledException;
import org.springframework.security.core.userdetails.User;
import org.springframework.test.util.ReflectionTestUtils;

import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class JwtAuthenticationFilterTest {
    private final JwtTokenProvider tokens = mock(JwtTokenProvider.class);
    private final UserService users = mock(UserService.class);

    @Test
    void existingTokenCannotAuthenticateAfterDeactivation() {
        UUID id = UUID.randomUUID();
        when(tokens.getUserIdFromJWT("existing-token", "Bearer")).thenReturn(id);
        when(users.getUserDetailsById(id)).thenReturn(User.withUsername("user@iita.org")
                .password("encoded").authorities("outcomes:view").disabled(true).build());

        assertThatThrownBy(() -> filter().getAuthentication("existing-token"))
                .isInstanceOf(DisabledException.class);
    }

    @Test
    void activeUsersCanAuthenticate() {
        UUID id = UUID.randomUUID();
        when(tokens.getUserIdFromJWT("token", "Bearer")).thenReturn(id);
        when(users.getUserDetailsById(id)).thenReturn(User.withUsername("user@iita.org")
                .password("encoded").authorities("outcomes:view").build());

        assertThat(filter().getAuthentication("token").isAuthenticated()).isTrue();
    }

    private JwtAuthenticationFilter filter() {
        JwtAuthenticationFilter filter = new JwtAuthenticationFilter();
        ReflectionTestUtils.setField(filter, "tokenProvider", tokens);
        ReflectionTestUtils.setField(filter, "userService", users);
        return filter;
    }
}
