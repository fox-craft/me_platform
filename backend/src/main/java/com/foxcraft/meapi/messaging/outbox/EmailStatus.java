package com.foxcraft.meapi.messaging.outbox;

/** PENDING: queued or waiting for a retry; SENT; FAILED: gave up after the last attempt. */
public enum EmailStatus {
    PENDING, SENT, FAILED
}
