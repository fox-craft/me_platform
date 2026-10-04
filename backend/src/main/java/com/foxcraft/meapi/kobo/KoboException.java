package com.foxcraft.meapi.kobo;

/** A call to KPI's private API failed (KPI down, refused, or not configured). */
public class KoboException extends RuntimeException {
    private final int status;

    public KoboException(int status, String message, Throwable cause) {
        super(message, cause);
        this.status = status;
    }

    /** The HTTP status KPI answered, or 0 when it couldn't be reached. */
    public int status() {
        return status;
    }
}
