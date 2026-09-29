package com.foxcraft.meapi.auth.dto.request;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.NoArgsConstructor;
import lombok.Data;

@Builder
@NoArgsConstructor
@AllArgsConstructor
@Data
public class ForgotPassword {
    private String email;
    private String redirectUrl;
}
