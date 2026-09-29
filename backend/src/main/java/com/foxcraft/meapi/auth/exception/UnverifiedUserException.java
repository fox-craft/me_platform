package com.foxcraft.meapi.auth.exception;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.ResponseStatus;

@ResponseStatus(HttpStatus.UNAUTHORIZED)
public class UnverifiedUserException extends AppException {
    public UnverifiedUserException(String key) {
        super(key);
    }
}
