package com.foxcraft.meapi.corev2.model;

import com.foxcraft.meapi.lib.Quarter;
import jakarta.persistence.Column;
import jakarta.persistence.Embeddable;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import lombok.AllArgsConstructor;
import lombok.EqualsAndHashCode;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

/** Reporting period: a year, optionally narrowed to a quarter and/or month (1-12). */
@Embeddable
@NoArgsConstructor
@AllArgsConstructor
@EqualsAndHashCode
@Getter
@Setter
public class Period {
    @Column(name = "period_year", nullable = false)
    private Integer year;

    @Enumerated(EnumType.STRING)
    @Column(name = "period_quarter")
    private Quarter quarter;

    @Column(name = "period_month")
    private Integer month;
}
