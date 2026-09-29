package com.foxcraft.meapi.corev2.service;

import java.util.Comparator;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public final class CoreV2Codes {

    private static final Pattern NUMBERED = Pattern.compile("^(.*?)(\\d+)(.*)$");

    private CoreV2Codes() {
    }

    /** Orders codes like "KPI 2" < "KPI 4a" < "KPI 10". */
    public static final Comparator<String> NATURAL_ORDER = (a, b) -> {
        Matcher ma = NUMBERED.matcher(a);
        Matcher mb = NUMBERED.matcher(b);
        if (ma.matches() && mb.matches() && ma.group(1).equals(mb.group(1))) {
            int byNumber = Long.compare(Long.parseLong(ma.group(2)), Long.parseLong(mb.group(2)));
            return byNumber != 0 ? byNumber : ma.group(3).compareTo(mb.group(3));
        }
        return a.compareTo(b);
    };
}
