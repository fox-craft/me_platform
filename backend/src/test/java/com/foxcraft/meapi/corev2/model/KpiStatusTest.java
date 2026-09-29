package com.foxcraft.meapi.corev2.model;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;

import static org.assertj.core.api.Assertions.assertThat;

class KpiStatusTest {

    private static KpiStatus of(String value, String target) {
        return KpiStatus.of(value == null ? null : new BigDecimal(value), target == null ? null : new BigDecimal(target));
    }

    @Test
    void thresholds() {
        assertThat(of("100", "100")).isEqualTo(KpiStatus.ON_TRACK);
        assertThat(of("120", "100")).isEqualTo(KpiStatus.ON_TRACK);
        assertThat(of("80", "100")).isEqualTo(KpiStatus.AT_RISK);
        assertThat(of("99.9", "100")).isEqualTo(KpiStatus.AT_RISK);
        assertThat(of("79.99", "100")).isEqualTo(KpiStatus.OFF_TRACK);
    }

    @Test
    void noTargetWithoutValueOrPositiveTarget() {
        assertThat(of(null, "100")).isEqualTo(KpiStatus.NO_TARGET);
        assertThat(of("5", null)).isEqualTo(KpiStatus.NO_TARGET);
        assertThat(of("5", "0")).isEqualTo(KpiStatus.NO_TARGET);
    }
}
