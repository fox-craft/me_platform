package com.foxcraft.meapi.auth.dto.response;

import lombok.Builder;
import lombok.Data;

import java.io.Serializable;

@Builder
@Data
public class LoginResponse implements Serializable {
    private UserResponse user;
    private JwtAuthenticationResponse accessToken;
    private JwtAuthenticationResponse refreshToken;
}
