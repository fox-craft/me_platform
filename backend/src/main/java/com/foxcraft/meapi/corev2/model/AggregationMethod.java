package com.foxcraft.meapi.corev2.model;

public enum AggregationMethod {
    SUM, COUNT, DISTINCT_COUNT, AVERAGE, WEIGHTED_AVERAGE, PERCENTAGE, RATIO, LATEST;

    /**
     * Count based methods count submissions/respondents, so a ProjectKpi using
     * them needs no value question.
     */
    public boolean isCountBased() {
        return this == COUNT || this == DISTINCT_COUNT;
    }
}
