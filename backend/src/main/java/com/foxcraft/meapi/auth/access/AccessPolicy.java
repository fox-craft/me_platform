package com.foxcraft.meapi.auth.access;

import com.foxcraft.meapi.auth.domain.DataScope;

/**
 * The data policy a user's permissions apply under: how far they reach (scope)
 * and which privacy restrictions narrow what they see.
 */
public record AccessPolicy(DataScope scope, boolean publishedOnly, boolean donorKpisOnly, boolean aggregatesOnly) {

    public static final AccessPolicy UNRESTRICTED = new AccessPolicy(DataScope.GLOBAL, false, false, false);
}
