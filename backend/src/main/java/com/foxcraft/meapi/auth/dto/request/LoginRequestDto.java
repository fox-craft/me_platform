package com.foxcraft.meapi.auth.dto.request;

import jakarta.validation.constraints.NotNull;
import lombok.Data;

import java.io.Serializable;

@Data
public class LoginRequestDto implements Serializable {
    @NotNull
    private String email;

    @NotNull
    private String password;

    public LoginRequestDto(String email, String password) {
        this.email = email;
        this.password = password;
    }
}
