package com.foxcraft.meapi.auth.seed;

import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;

import java.time.LocalDateTime;

/**
 * One-off seed steps run once per database: a marker row is written in the same transaction as the
 * seed, so a failed seed leaves no marker and is retried on the next start, and a later deletion or
 * rename of what was seeded (the Amilen tenant, the super admin, demo KPIs) is never undone.
 */
@Component
@RequiredArgsConstructor
public class SeedMarkers {
    /** Root tenant, built-in roles and the super admin (DataInitializer). */
    public static final String BOOTSTRAP = "BOOTSTRAP";
    /** The M&E framework: KPIs, programs, projects, activities (CoreV2Seeder). */
    public static final String COREV2_FRAMEWORK = "COREV2_FRAMEWORK";

    private final SeedMarkerRepository repository;

    public boolean isDone(String name) {
        return repository.existsById(name);
    }

    /** Idempotent. Call inside the seeding transaction. */
    public void markDone(String name) {
        if (!repository.existsById(name)) {
            repository.save(new SeedMarker(name, LocalDateTime.now()));
        }
    }
}
