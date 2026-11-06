package com.foxcraft.meapi.auth.seed;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.NoArgsConstructor;

import java.time.LocalDateTime;

/** Records that a one-off seed step has run, so it is never repeated (see {@link SeedMarkers}). */
@Entity
@Table(name = "app_seed_marker")
@NoArgsConstructor
@AllArgsConstructor
@Getter
public class SeedMarker {
    @Id
    private String name;

    @Column(nullable = false)
    private LocalDateTime appliedAt;
}
