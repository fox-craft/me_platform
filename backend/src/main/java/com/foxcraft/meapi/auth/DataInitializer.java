package com.foxcraft.meapi.auth;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.CommandLineRunner;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.event.EventListener;
import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import com.foxcraft.meapi.auth.access.RoleDefaults;
import com.foxcraft.meapi.auth.access.RoleSeeder;
import com.foxcraft.meapi.auth.domain.AppEntity;
import com.foxcraft.meapi.auth.domain.AppEntityType;
import com.foxcraft.meapi.auth.domain.AuthProvider;
import com.foxcraft.meapi.auth.domain.Role;
import com.foxcraft.meapi.auth.domain.Status;
import com.foxcraft.meapi.auth.domain.User;
import com.foxcraft.meapi.auth.repository.AppEntityRepository;
import com.foxcraft.meapi.auth.repository.RoleRepository;
import com.foxcraft.meapi.auth.repository.UserRepository;
import com.foxcraft.meapi.auth.provisioning.ProvisioningAction;
import com.foxcraft.meapi.auth.provisioning.ProvisioningService;
import com.foxcraft.meapi.config.AppConfig;

import java.time.LocalDateTime;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/**
 * Startup: seeds the permission catalog and built-in roles, the root tenant (IITA) and the
 * super admin, then puts records created before tenancy was enforced into the root tenant.
 * The super admin, and users from before Keycloak, are queued for provisioning in Keycloak
 * (auth/provisioning): the super admin gets the configured password there, other users set
 * one through "Forgot password" or a re-sent invitation.
 */
@Component
@Order(Ordered.HIGHEST_PRECEDENCE)
@RequiredArgsConstructor
@Slf4j
public class DataInitializer implements CommandLineRunner {

    private final UserRepository userRepository;
    private final RoleRepository roleRepository;
    private final AppEntityRepository entityRepository;
    private final AppConfig appConfig;
    private final RoleSeeder roleSeeder;
    private final JdbcTemplate jdbcTemplate;
    private final ProvisioningService provisioning;

    @Override
    @Transactional
    public void run(String... args) {
        roleSeeder.seed();

        final String defaultUsername = appConfig.getSecurity().getSuperAdmin().getUsername();
        AppEntity parentEntity = parentEntity();

        int moved = userRepository.assignTenantWhereMissing(parentEntity.getId());
        if (moved > 0) {
            log.info("Assigned {} users without a tenant to {}", moved, parentEntity.getName());
        }

        Set<Role> superAdminRole = roleRepository.findRolesByNames(List.of(RoleDefaults.SUPER_ADMIN));
        User superAdmin = userRepository.findUserByEmail(defaultUsername).orElse(null);
        if (superAdmin == null) {
            superAdmin = new User();
            superAdmin.setEmail(defaultUsername.trim().toLowerCase());
            superAdmin.setRoles(new HashSet<>(superAdminRole));
            superAdmin.setStatus(Status.ACTIVE);
            superAdmin.setDateActivated(LocalDateTime.now());
            superAdmin.setFirstName("Super");
            superAdmin.setLastName("Admin");
            superAdmin.setEntity(parentEntity);
            superAdmin = userRepository.save(superAdmin);
            log.info("Initial superadmin created with username: {}", defaultUsername);
        } else if (superAdmin.getRoles() == null || superAdmin.getRoles().isEmpty()) {
            // earlier versions looked up a "SUPERADMIN" role that was never created
            superAdmin.setRoles(new HashSet<>(superAdminRole));
            userRepository.save(superAdmin);
            log.info("Granted {} to the default super admin", RoleDefaults.SUPER_ADMIN);
        }
        if (!superAdmin.hasProvider(AuthProvider.KEYCLOAK) && !provisioning.hasOpenTasks(superAdmin.getId())) {
            provisioning.enqueue(superAdmin.getId(), ProvisioningAction.BOOTSTRAP_ADMIN);
            log.info("Queued the super admin {} for Keycloak", defaultUsername);
        }

        // users from before Keycloak: create their Keycloak accounts (no email is sent)
        int queued = 0;
        for (User user : userRepository.findByStatusIn(List.of(Status.ACTIVE, Status.PENDING_ACTIVATION))) {
            if (!user.getId().equals(superAdmin.getId()) && !user.hasProvider(AuthProvider.KEYCLOAK)
                    && !provisioning.hasOpenTasks(user.getId())) {
                provisioning.enqueue(user.getId(), ProvisioningAction.SYNC);
                queued++;
            }
        }
        if (queued > 0) {
            log.info("Queued {} existing users for Keycloak", queued);
        }
    }

    /**
     * After every runner (so after CoreV2Seeder): programs/projects without an owner
     * tenant belong to the root tenant.
     */
    @EventListener(ApplicationReadyEvent.class)
    public void assignOwnerTenants() {
        AppEntity parent = entityRepository.findByNameAndType(appConfig.getParentEntity().getName(),
                AppEntityType.PARENT).orElse(null);
        if (parent == null) {
            return;
        }
        for (String table : List.of("program", "project")) {
            int n = jdbcTemplate.update("UPDATE " + table + " SET owner_entity_id = ? WHERE owner_entity_id IS NULL",
                    parent.getId());
            if (n > 0) {
                log.info("Assigned {} rows of {} to tenant {}", n, table, parent.getName());
            }
        }
    }

    private AppEntity parentEntity() {
        final String ap = appConfig.getParentEntity().getName();
        final String abbrev = appConfig.getParentEntity().getAbbrev();
        AppEntity parentEntity = entityRepository.findByNameAndType(ap, AppEntityType.PARENT).orElse(null);
        if (parentEntity != null) {
            return parentEntity;
        }
        parentEntity = new AppEntity();
        parentEntity.setName(ap);
        parentEntity.setType(AppEntityType.PARENT);
        parentEntity.setStatus(Status.ACTIVE);
        parentEntity.setAbbrev(abbrev);
        parentEntity = entityRepository.save(parentEntity);
        log.info("Parent entity created with name: {}", ap);
        return parentEntity;
    }
}
