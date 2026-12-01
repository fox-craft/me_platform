package com.foxcraft.meapi.corev2.dto.request;

import java.util.List;

/**
 * Which submissions of a shared form are the project's: those whose answer to {@code field} is one
 * of {@code values}. Both empty: all of them (the project has the form to itself).
 */
public record FormRoutingRequest(String field, List<String> values) {
}
