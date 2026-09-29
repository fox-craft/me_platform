package com.foxcraft.meapi.auth.exception;

import lombok.Getter;

/**
 * Sign-in refused for an account reason the frontend should show the user
 * (e.g. ACCOUNT_NOT_PROVISIONED); returned as 403 {status, error: code, message}.
 */
@Getter
public class AccountAccessException extends RuntimeException {
    public static final String NOT_PROVISIONED = "ACCOUNT_NOT_PROVISIONED";
    public static final String DEACTIVATED = "ACCOUNT_DEACTIVATED";
    public static final String DISABLED = "ACCOUNT_DISABLED";

    private final String code;

    public AccountAccessException(String code, String message) {
        super(message);
        this.code = code;
    }
}
