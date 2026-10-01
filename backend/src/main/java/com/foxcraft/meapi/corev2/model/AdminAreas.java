package com.foxcraft.meapi.corev2.model;

import jakarta.persistence.Column;
import jakarta.persistence.Embeddable;
import lombok.AllArgsConstructor;
import lombok.EqualsAndHashCode;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;

import java.util.List;

/**
 * Where a project or activity takes place: it can span several areas at each admin level
 * (regions of Africa, countries, then the two sub-national levels), named as in the outcomes'
 * AdminLevel.
 */
@Embeddable
@NoArgsConstructor
@AllArgsConstructor
@EqualsAndHashCode
@Getter
@Setter
public class AdminAreas {
    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "area_regions", columnDefinition = "jsonb")
    private List<String> region;

    /** countries */
    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "area_admin0", columnDefinition = "jsonb")
    private List<String> admin0;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "area_admin1", columnDefinition = "jsonb")
    private List<String> admin1;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(name = "area_admin2", columnDefinition = "jsonb")
    private List<String> admin2;
}
