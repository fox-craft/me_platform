package com.foxcraft.meapi.auth.sso;

import com.foxcraft.meapi.auth.domain.AppEntity;
import com.foxcraft.meapi.auth.domain.AuthProvider;
import com.foxcraft.meapi.auth.domain.Role;
import com.foxcraft.meapi.auth.domain.Status;
import com.foxcraft.meapi.auth.domain.User;
import com.foxcraft.meapi.auth.domain.UserIdentity;
import com.foxcraft.meapi.auth.domain.UserPrincipal;
import com.foxcraft.meapi.auth.exception.AccountAccessException;
import com.foxcraft.meapi.auth.repository.AppEntityRepository;
import com.foxcraft.meapi.auth.repository.RoleRepository;
import com.foxcraft.meapi.auth.repository.UserRepository;
import com.foxcraft.meapi.messaging.AccountEmails;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.stereotype.Service;
import org.springframework.transaction.support.TransactionTemplate;

import java.time.Instant;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.UUID;

/**
 * Matches a Keycloak token to a platform user, on every API request:
 * - by the KEYCLOAK identity (the token's sub), else by verified email, which links the
 *   identity (users invited by the platform, users created before Keycloak);
 * - a token for someone the platform doesn't know: with platform roles and a known tenant_id
 *   (e.g. harvested from an organisation's identity provider) the user is created; otherwise an
 *   access request is recorded, the admins are emailed, and the request is refused;
 * - roles are the user's stored roles plus the platform roles in the token's roles claim.
 * Writes only when something changed (first sign-in, a new login session).
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class SignInService {
    private final UserRepository userRepository;
    private final RoleRepository roleRepository;
    private final AppEntityRepository entityRepository;
    private final AccountEmails accountEmails;
    private final TransactionTemplate transactionTemplate;

    public UserPrincipal principal(Jwt jwt) {
        Outcome outcome;
        try {
            outcome = transactionTemplate.execute(status -> resolve(jwt));
        } catch (DataIntegrityViolationException e) {
            // the user's first requests raced to create them; the other one won
            outcome = transactionTemplate.execute(status -> resolve(jwt));
        }
        if (outcome == null || outcome.refusal() != null) {
            throw outcome == null ? new SignInRefusedException(AccountAccessException.DISABLED, "Sign-in failed")
                    : outcome.refusal();
        }
        return outcome.principal();
    }

    private record Outcome(UserPrincipal principal, SignInRefusedException refusal) {
    }

    private Outcome resolve(Jwt jwt) {
        Claims claims = Claims.of(jwt);
        Set<Role> tokenRoles = claims.roles().isEmpty() ? Set.of()
                : roleRepository.findRolesByNames(List.copyOf(claims.roles()));
        AppEntity tokenTenant = claims.tenantId() == null ? null
                : entityRepository.findById(claims.tenantId()).orElse(null);

        User user = userRepository.findByIdentity(AuthProvider.KEYCLOAK, claims.subject()).orElse(null);
        if (user == null && claims.email() != null) {
            user = userRepository.findUserByEmail(claims.email()).orElse(null);
            if (user != null) {
                if (!claims.emailVerified()) {
                    return refuse(AccountAccessException.NOT_PROVISIONED, "Verify your email address ("
                            + claims.email() + ") in your account before signing in to the Integrated Data Collection and M&E System.");
                }
                link(user, claims);
            }
        }
        if (user == null) {
            if (!tokenRoles.isEmpty() && tokenTenant != null) {
                user = userRepository.save(newUser(claims, Status.ACTIVE, tokenTenant));
                log.info("Created {} from a Keycloak sign-in with roles {}", claims.email(), claims.roles());
            } else {
                userRepository.save(newUser(claims, Status.ACCESS_REQUEST, null));
                accountEmails.accessRequest(claims.email(), claims.name(), claims.signedInWith());
                return refuse(AccountAccessException.NOT_PROVISIONED, notProvisioned(claims.email()));
            }
        }

        switch (user.getStatus()) {
            case ACCESS_REQUEST -> {
                return refuse(AccountAccessException.NOT_PROVISIONED, notProvisioned(user.getEmail()));
            }
            case DEACTIVATED -> {
                return refuse(AccountAccessException.DEACTIVATED, "Your account (" + user.getEmail()
                        + ") has been deactivated on the Integrated Data Collection and M&E System. Contact your administrator.");
            }
            // the invitation went through: the token proves the Keycloak account exists
            case PENDING_ACTIVATION, PENDING -> user.activate();
            default -> {
            }
        }
        if (user.getEntity() == null && tokenTenant != null) {
            user.setEntity(tokenTenant);
        }
        recordLogin(user, claims);

        Set<Role> roles = new HashSet<>(user.getRoles() == null ? Set.of() : user.getRoles());
        roles.addAll(tokenRoles);
        return new Outcome(UserPrincipal.create(user, roles), null);
    }

    private static void link(User user, Claims claims) {
        UserIdentity identity = user.addIdentity(AuthProvider.KEYCLOAK, claims.subject(), claims.email());
        identity.setSubject(claims.subject()); // also when re-created in Keycloak
        if (identity.getLinkedDate() == null) {
            identity.setLinkedDate(LocalDateTime.now());
        }
        log.info("Linked {} to Keycloak user {}", user.getEmail(), claims.subject());
    }

    /** Once per Keycloak login (auth_time), not per request. */
    private static void recordLogin(User user, Claims claims) {
        LocalDateTime loggedIn = claims.authTime() == null ? null
                : LocalDateTime.ofInstant(claims.authTime(), ZoneId.systemDefault());
        if (loggedIn != null && (user.getLastLogin() == null || user.getLastLogin().isBefore(loggedIn))) {
            user.setLastLogin(loggedIn);
            user.identity(AuthProvider.KEYCLOAK).ifPresent(i -> i.setLastLoginDate(loggedIn));
        }
        if (isBlank(user.getFirstName()) && claims.givenName() != null)
            user.setFirstName(claims.givenName());
        if ((isBlank(user.getLastName()) || "-".equals(user.getLastName())) && claims.familyName() != null)
            user.setLastName(claims.familyName());
    }

    private static User newUser(Claims claims, Status status, AppEntity tenant) {
        User user = User.builder()
                .email(claims.email() == null ? claims.subject() + "@keycloak.invalid" : claims.email().toLowerCase())
                .firstName(firstNonBlank(claims.givenName(), claims.name(), claims.email(), "-"))
                .lastName(firstNonBlank(claims.familyName(), "-"))
                .status(status)
                .entity(tenant)
                .roles(new HashSet<>())
                .build();
        if (status == Status.ACTIVE) {
            user.setDateActivated(LocalDateTime.now());
        }
        link(user, claims);
        return user;
    }

    private static Outcome refuse(String code, String message) {
        return new Outcome(null, new SignInRefusedException(code, message));
    }

    private static String notProvisioned(String email) {
        return "Your account (" + email + ") has not been set up on the Integrated Data Collection and M&E System under any entity. "
                + "An administrator has been notified and will contact you.";
    }

    private static boolean isBlank(String value) {
        return value == null || value.isBlank();
    }

    private static String firstNonBlank(String... values) {
        for (String value : values) {
            if (!isBlank(value))
                return value;
        }
        return null;
    }

    /** The token claims the platform reads (set by the realm's me-web client mappers). */
    record Claims(String subject, String email, boolean emailVerified, String givenName, String familyName,
            String name, Set<String> roles, UUID tenantId, Instant authTime, String identityProvider) {

        static Claims of(Jwt jwt) {
            Set<String> roles = new HashSet<>();
            List<String> list = jwt.getClaimAsStringList("roles");
            if (list != null)
                roles.addAll(list);
            return new Claims(jwt.getSubject(), jwt.getClaimAsString("email"),
                    Boolean.TRUE.equals(jwt.getClaimAsBoolean("email_verified")),
                    jwt.getClaimAsString("given_name"), jwt.getClaimAsString("family_name"),
                    jwt.getClaimAsString("name"), roles, uuid(jwt.getClaimAsString("tenant_id")),
                    jwt.hasClaim("auth_time") ? jwt.getClaimAsInstant("auth_time") : null,
                    jwt.getClaimAsString("identity_provider"));
        }

        String signedInWith() {
            return identityProvider == null ? AuthProvider.KEYCLOAK.label()
                    : AuthProvider.KEYCLOAK.label() + " (" + identityProvider + ")";
        }

        private static UUID uuid(String value) {
            try {
                return value == null || value.isBlank() ? null : UUID.fromString(value.trim());
            } catch (IllegalArgumentException e) {
                return null;
            }
        }
    }
}
