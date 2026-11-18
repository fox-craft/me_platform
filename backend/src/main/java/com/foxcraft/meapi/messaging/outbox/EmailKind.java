package com.foxcraft.meapi.messaging.outbox;

/** What an outbox email is about; lets admins see e.g. a failed invitation on the user. */
public enum EmailKind {
    INVITATION, ACCESS_REQUEST, PASSWORD_CHANGED, PASSWORD_RESET, COLLECTOR_LINK
}
