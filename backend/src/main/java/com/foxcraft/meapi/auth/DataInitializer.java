package com.foxcraft.meapi.auth;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.CommandLineRunner;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.event.EventListener;
import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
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
import com.foxcraft.meapi.config.AppConfig;

import java.util.HashSet;
import java.util.List;
import java.util.Set;

/**
 * Startup: seeds the permission catalog and built-in roles, the root tenant (IITA) and the
 * super admin, then puts records created before tenancy was enforced into the root tenant.
 */
@Component
@Order(Ordered.HIGHEST_PRECEDENCE)
@RequiredArgsConstructor
@Slf4j
public class DataInitializer implements CommandLineRunner {

    private final UserRepository userRepository;
    private final BCryptPasswordEncoder passwordEncoder;
    private final RoleRepository roleRepository;
    private final AppEntityRepository entityRepository;
    private final AppConfig appConfig;
    private final RoleSeeder roleSeeder;
    private final JdbcTemplate jdbcTemplate;

    @Override
    @Transactional
    public void run(String... args) {
        roleSeeder.seed();

        final String defaultUsername = appConfig.getSecurity().getSuperAdmin().getUsername();
        final String defaultPassword = appConfig.getSecurity().getSuperAdmin().getPassword();
        AppEntity parentEntity = parentEntity();

        int moved = userRepository.assignTenantWhereMissing(parentEntity.getId());
        if (moved > 0) {
            log.info("Assigned {} users without a tenant to {}", moved, parentEntity.getName());
        }

        int identities = userRepository.addPasswordIdentityWhereMissing();
        if (identities > 0) {
            log.info("Recorded password sign-in for {} existing users", identities);
        }

        Set<Role> superAdminRole = roleRepository.findRolesByNames(List.of(RoleDefaults.SUPER_ADMIN));
        User existing = userRepository.findUserByEmail(defaultUsername).orElse(null);
        if (existing != null) {
            // earlier versions looked up a "SUPERADMIN" role that was never created
            if (existing.getRoles() == null || existing.getRoles().isEmpty()) {
                existing.setRoles(new HashSet<>(superAdminRole));
                userRepository.save(existing);
                log.info("Granted {} to the default super admin", RoleDefaults.SUPER_ADMIN);
            }
            return;
        }

        // Create the initial superadmin
        User superAdmin = new User();
        superAdmin.setEmail(defaultUsername);
        superAdmin.setPassword(passwordEncoder.encode(defaultPassword));
        superAdmin.setRoles(new HashSet<>(superAdminRole));
        superAdmin.setStatus(Status.ACTIVE);
        superAdmin.setFirstName("Super");
        superAdmin.setLastName("Admin");
        superAdmin.setSetPassword(false);
        superAdmin.setEntity(parentEntity);
        superAdmin.addIdentity(AuthProvider.PASSWORD, null, defaultUsername);

        userRepository.save(superAdmin);
        log.info("Initial superadmin created with username: {}", defaultUsername);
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
        for (String table : List.of("me.program", "me.project")) {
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
