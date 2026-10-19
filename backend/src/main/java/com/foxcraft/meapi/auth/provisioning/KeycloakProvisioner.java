package com.foxcraft.meapi.auth.provisioning;

import com.foxcraft.meapi.auth.domain.AuthProvider;
import com.foxcraft.meapi.auth.domain.Role;
import com.foxcraft.meapi.auth.domain.Status;
import com.foxcraft.meapi.auth.domain.User;
import com.foxcraft.meapi.auth.domain.UserIdentity;
import com.foxcraft.meapi.auth.repository.RoleRepository;
import com.foxcraft.meapi.auth.sso.KeycloakAdminClient;
import com.foxcraft.meapi.auth.sso.KeycloakAdminClient.IdentityProvider;
import com.foxcraft.meapi.auth.sso.KeycloakAdminClient.KeycloakUser;
import com.foxcraft.meapi.config.AppConfig;
import com.foxcraft.meapi.messaging.AccountEmails;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;

import java.time.LocalDateTime;
import java.util.HashSet;
import java.util.List;
import java.util.Objects;
import java.util.Optional;
import java.util.Set;
import java.util.stream.Collectors;

/**
 * Provisions platform users in Keycloak: the account (username = email), its tenant_id
 * attribute, enabled flag and realm roles (the user's platform roles), and the invitation
 * email: a set-password link, or, for people whose institution signs in through its own SSO
 * (an identity provider with their email domain), an invitation to sign in with it. The Keycloak user id is stored as the user's KEYCLOAK identity, which is also how
 * sign-ins are matched to the user.
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class KeycloakProvisioner implements ProvisioningHandler {
    static final List<String> INVITE_ACTIONS = List.of("UPDATE_PASSWORD");

    private final KeycloakAdminClient keycloak;
    private final RoleRepository roleRepository;
    private final AppConfig appConfig;
    private final AccountEmails accountEmails;

    @Override
    public ProvisioningTarget target() {
        return ProvisioningTarget.KEYCLOAK;
    }

    @Override
    public void handle(ProvisioningAction action, User user) {
        String keycloakId = ensureAccount(user);
        switch (action) {
            case INVITE -> {
                sync(keycloakId, user);
                Optional<IdentityProvider> sso = ssoFor(user);
                if (sso.isPresent()) {
                    // their organisation's sign-in: nothing to set up, just where to go
                    accountEmails.ssoInvitation(user, sso.get().displayName());
                } else {
                    keycloak.sendActionsEmail(keycloakId, INVITE_ACTIONS, signInUrl());
                }
            }
            case SYNC -> {
                sync(keycloakId, user);
                if (user.getStatus() == Status.DEACTIVATED) {
                    keycloak.logout(keycloakId);
                }
            }
            case RESET_PASSWORD -> keycloak.sendActionsEmail(keycloakId, INVITE_ACTIONS, signInUrl());
            case BOOTSTRAP_ADMIN -> {
                sync(keycloakId, user);
                String password = appConfig.getSecurity().getSuperAdmin().getPassword();
                if (password != null && !password.isBlank() && !keycloak.hasPassword(keycloakId)) {
                    keycloak.setPassword(keycloakId, password, false);
                    log.info("Set the configured password of super admin {} in Keycloak", user.getEmail());
                }
            }
        }
    }

    /**
     * The user's Keycloak id: the linked one, else an existing account with their email
     * (created in the Keycloak console, or by a sign-in), else a new account. Links it.
     */
    private String ensureAccount(User user) {
        UserIdentity identity = user.identity(AuthProvider.KEYCLOAK).orElse(null);
        if (identity != null && identity.getSubject() != null
                && keycloak.findUser(identity.getSubject()).isPresent()) {
            return identity.getSubject();
        }
        String id = keycloak.findUserByUsername(username(user)).map(KeycloakUser::id)
                .orElseGet(() -> keycloak.createUser(desired(null, user)));
        UserIdentity linked = user.addIdentity(AuthProvider.KEYCLOAK, id, user.getEmail());
        linked.setSubject(id);
        if (linked.getLinkedDate() == null) {
            linked.setLinkedDate(LocalDateTime.now());
        }
        log.info("Linked {} to Keycloak user {}", user.getEmail(), id);
        return id;
    }

    /**
     * Profile, tenant and realm roles. Roles an organisation's sign-in grants the user (mapped
     * from their institution's claims at each SSO sign-in) belong to the institution: they are
     * neither added nor removed here, so revoking them there is what revokes them.
     */
    private void sync(String keycloakId, User user) {
        keycloak.updateUser(desired(keycloakId, user));
        Set<String> platformRoles = roleRepository.findAll().stream().map(Role::getName)
                .collect(Collectors.toCollection(HashSet::new));
        Set<String> roles = user.getRoles() == null ? new HashSet<>()
                : user.getRoles().stream().map(Role::getName).collect(Collectors.toCollection(HashSet::new));
        Set<String> linked = keycloak.identityProviders().isEmpty() ? Set.of() : keycloak.linkedProviders(keycloakId);
        Set<String> institutionRoles = keycloak.identityProviders().stream()
                .filter(idp -> linked.contains(idp.alias()))
                .flatMap(idp -> idp.managedRoles().stream()).collect(Collectors.toSet());
        platformRoles.removeAll(institutionRoles);
        roles.removeAll(institutionRoles);
        keycloak.syncRealmRoles(keycloakId, roles, platformRoles);
    }

    /** The organisation sign-in for the user's email domain, if their institution uses one. */
    private Optional<IdentityProvider> ssoFor(User user) {
        String email = user.getEmail() == null ? "" : user.getEmail().toLowerCase();
        String domain = email.contains("@") ? email.substring(email.indexOf('@') + 1) : "";
        return keycloak.identityProviders().stream().filter(idp -> idp.emailDomains().contains(domain)).findFirst();
    }

    private static KeycloakUser desired(String keycloakId, User user) {
        return new KeycloakUser(keycloakId, username(user), user.getEmail(), user.getFirstName(),
                Objects.equals(user.getLastName(), "-") ? null : user.getLastName(),
                user.getStatus() != Status.DEACTIVATED,
                user.getEntity() == null ? null : user.getEntity().getId().toString());
    }

    /** The realm logs in with the email as username. */
    private static String username(User user) {
        return user.getEmail().trim().toLowerCase();
    }

    /** Where the invitation link lands once the password is set: the app, which signs them in. */
    private String signInUrl() {
        String base = Objects.requireNonNullElse(appConfig.getFrontendUrl(), "");
        return (base.endsWith("/") ? base.substring(0, base.length() - 1) : base) + "/login";
    }
}
