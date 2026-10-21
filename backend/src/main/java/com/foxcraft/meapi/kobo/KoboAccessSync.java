package com.foxcraft.meapi.kobo;

import com.foxcraft.meapi.auth.access.AccessScope;
import com.foxcraft.meapi.auth.access.AccessService;
import com.foxcraft.meapi.auth.access.EffectiveAccess;
import com.foxcraft.meapi.auth.access.PermissionMatcher;
import com.foxcraft.meapi.auth.domain.Permission;
import com.foxcraft.meapi.auth.domain.Role;
import com.foxcraft.meapi.auth.domain.Status;
import com.foxcraft.meapi.auth.domain.User;
import com.foxcraft.meapi.auth.repository.UserRepository;
import com.foxcraft.meapi.corev2.model.ProjectForm;
import com.foxcraft.meapi.corev2.repository.ProjectFormRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionTemplate;

import java.time.Duration;
import java.time.Instant;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Carries a user's platform access over to the FormBuilder (KPI), so the same roles, permissions
 * and data scope apply there:
 * <ul>
 * <li>{@code formbuilder:access} decides whether the user may use the FormBuilder at all (their
 * KPI account is created or activated, else deactivated);</li>
 * <li>{@code formbuilder:all-forms} makes them see every form; without it they get exactly the
 * forms linked to the projects in their data scope (program/project/tenant), in KPI's own
 * permissions.</li>
 * </ul>
 * Both can be changed per user (granted or revoked permissions), also for roles holding "*".
 * Pushed when the user's account changes (provisioning, KOBO target) and, to follow role edits,
 * assignments and form links, on a schedule; unchanged access is not pushed again.
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class KoboAccessSync {
    static final String ACCESS = "formbuilder:access";
    static final String ALL_FORMS = "formbuilder:all-forms";

    private final KoboClient kobo;
    private final AccessService access;
    private final UserRepository users;
    private final ProjectFormRepository projectForms;
    private final TransactionTemplate transactionTemplate;

    /** What was last pushed per user, to skip unchanged access. */
    private final Map<UUID, KoboForms.UserAccess> pushed = new ConcurrentHashMap<>();

    /**
     * Everyone is pushed again this often even if their access is unchanged: what KPI shares with
     * a user also depends on KPI's own content (a new library item, a form), not only on the
     * platform's decision.
     */
    @Value("${app.kobo.access-resync-interval:PT10M}")
    private Duration resyncInterval;
    private Instant lastFullPush = Instant.EPOCH;

    /** Pushes the user's access now; failures are thrown (the provisioning task retries). */
    public void sync(User user) {
        KoboForms.UserAccess access = accessOf(user, projectForms.findAllWithProject());
        kobo.syncUser(access);
        pushed.put(user.getId(), access);
    }

    @Scheduled(fixedDelayString = "${app.kobo.access-sync-interval:PT2M}",
            initialDelayString = "${app.kobo.access-sync-interval:PT2M}")
    public void reconcile() {
        if (!kobo.enabled()) {
            return;
        }
        if (Instant.now().isAfter(lastFullPush.plus(resyncInterval))) {
            pushed.clear();
            lastFullPush = Instant.now();
        }
        List<UUID> ids = transactionTemplate.execute(status -> users.findAll().stream()
                .filter(u -> u.getStatus() != Status.ACCESS_REQUEST).map(User::getId).toList());
        for (UUID id : Objects.requireNonNull(ids)) {
            try {
                transactionTemplate.executeWithoutResult(status -> users.findById(id).ifPresent(this::syncIfChanged));
            } catch (RuntimeException e) {
                log.warn("FormBuilder access of user {} not synced: {}", id, e.getMessage());
            }
        }
    }

    private void syncIfChanged(User user) {
        KoboForms.UserAccess access = accessOf(user, projectForms.findAllWithProject());
        if (!access.equals(pushed.get(user.getId()))) {
            kobo.syncUser(access);
            pushed.put(user.getId(), access);
        }
    }

    KoboForms.UserAccess accessOf(User user, List<ProjectForm> linked) {
        boolean active = (user.getStatus() == Status.ACTIVE || user.getStatus() == Status.PENDING_ACTIVATION)
                && user.isEnabled() && holds(user, ACCESS);
        boolean allForms = active && holds(user, ALL_FORMS);
        boolean staff = allForms && user.getRoles() != null
                && user.getRoles().stream().map(Role::getName).anyMatch("SUPER_ADMIN"::equals);
        List<String> managed = linked.stream().map(ProjectForm::getAssetUid).distinct().sorted().toList();
        List<String> allowed = List.of();
        if (active && !allForms) {
            AccessScope scope = access.scopeOf(user);
            allowed = linked.stream().filter(f -> scope.canSeeProject(f.getProject().getId()))
                    .map(ProjectForm::getAssetUid).distinct().sorted().toList();
        }
        return new KoboForms.UserAccess(user.getEmail(), user.getFirstName(), user.getLastName(), active, allForms,
                staff, allowed, managed);
    }

    /** Effective permission, where a per-user revoke also takes it from roles that hold it by "*". */
    static boolean holds(User user, String code) {
        boolean revoked = user.getRevokedPermissions() != null
                && user.getRevokedPermissions().stream().map(Permission::getCode).anyMatch(code::equals);
        return !revoked && PermissionMatcher.has(EffectiveAccess.permissions(user), code);
    }
}
