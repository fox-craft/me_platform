package com.foxcraft.meapi.auth.dto.request;

import lombok.Data;

import java.io.Serializable;

@Data
public class RefreshTokenRequestDto implements Serializable {
    private String refreshToken;
}
