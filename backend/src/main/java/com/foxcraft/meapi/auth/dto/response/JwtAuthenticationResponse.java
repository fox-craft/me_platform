package com.foxcraft.meapi.auth.dto.response;

import lombok.Builder;
import lombok.Data;

@Data
@Builder
public class JwtAuthenticationResponse {
    private String token;
    @Builder.Default
    private String tokenType = "Bearer";
    private long expiryMs;

}
