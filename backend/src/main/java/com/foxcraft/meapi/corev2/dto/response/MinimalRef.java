package com.foxcraft.meapi.corev2.dto.response;

import java.util.UUID;

/** Minimal reference to a Kpi, Program or Project. */
public record MinimalRef(UUID id, String code, String name) {
}
