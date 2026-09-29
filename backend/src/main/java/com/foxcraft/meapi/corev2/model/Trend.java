package com.foxcraft.meapi.corev2.model;

import jakarta.persistence.Embeddable;
import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

@Embeddable
@NoArgsConstructor
@AllArgsConstructor
@Getter
@Setter
public class Trend {
    private Double progress; // (actual - baseline) / (target - baseline) * 100
    private Double variance; // (actual - target) / target * 100
}
