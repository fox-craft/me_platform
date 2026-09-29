package com.foxcraft.meapi.corev2.model;

import jakarta.persistence.Column;
import jakarta.persistence.Embeddable;
import lombok.AllArgsConstructor;
import lombok.EqualsAndHashCode;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

@Embeddable
@NoArgsConstructor
@AllArgsConstructor
@EqualsAndHashCode
@Getter
@Setter
public class AdminLevel {
    @Column(name = "admin0_en")
    private String admin0En; // country

    private String region;

    @Column(name = "admin1_en")
    private String admin1En;
}
