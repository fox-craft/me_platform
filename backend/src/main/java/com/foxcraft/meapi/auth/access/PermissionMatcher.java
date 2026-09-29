package com.foxcraft.meapi.auth.access;

import java.util.Collection;

/**
 * Permission matching, the same rules as the frontend's hasPermission
 * (frontend/src/lib/permissions.tsx): "*" grants everything and "ns:*" grants
 * every permission starting with "ns:".
 */
public final class PermissionMatcher {
    public static final String ALL = "*";
    public static final String OWN_SUFFIX = ":own";

    private PermissionMatcher() {
    }

    public static boolean matches(String granted, String required) {
        if (granted == null || required == null)
            return false;
        if (granted.equals(ALL) || granted.equals(required))
            return true;
        if (granted.endsWith(":*")) {
            String namespace = granted.substring(0, granted.length() - 1);
            return required.startsWith(namespace);
        }
        return false;
    }

    public static boolean has(Collection<String> granted, String required) {
        return granted != null && granted.stream().anyMatch(g -> matches(g, required));
    }
}
