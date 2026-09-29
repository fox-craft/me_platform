package com.foxcraft.meapi.messaging;

public class EmailException extends RuntimeException {
    public EmailException(String key) {
        super(key);
    }
}
