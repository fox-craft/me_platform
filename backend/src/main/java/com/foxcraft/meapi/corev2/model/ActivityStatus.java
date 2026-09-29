package com.foxcraft.meapi.corev2.model;

/** Where an activity is. Cancelled activities don't count towards project progress or budget. */
public enum ActivityStatus {
    PLANNED, IN_PROGRESS, ON_HOLD, COMPLETED, CANCELLED
}
