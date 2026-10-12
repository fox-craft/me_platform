package com.foxcraft.meapi.auth.sso;

import lombok.extern.slf4j.Slf4j;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.client.RestClientResponseException;

import java.net.URI;
import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Collection;
import java.util.HashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.Set;
import java.util.function.Supplier;

/**
 * The Keycloak Admin REST API, as the realm's meapi-admin service account (client credentials).
 * Every call is idempotent so the provisioning worker can retry it; failures are thrown as
 * {@link KeycloakAdminException}.
 */
@Slf4j
@Component
public class KeycloakAdminClient {
    /** Realm roles Keycloak manages itself; never added or removed by the platform. */
    private static final Set<String> KEYCLOAK_ROLES = Set.of("offline_access", "uma_authorization");

    private final KeycloakProperties properties;
    private final RestClient http;

    private String accessToken;
    private Instant accessTokenExpiry = Instant.EPOCH;

    public KeycloakAdminClient(KeycloakProperties properties) {
        this.properties = properties;
        // bounded waits: the provisioning worker holds a task row lock during a call
        SimpleClientHttpRequestFactory requestFactory = new SimpleClientHttpRequestFactory();
        requestFactory.setConnectTimeout(Duration.ofSeconds(5));
        requestFactory.setReadTimeout(Duration.ofSeconds(20));
        this.http = RestClient.builder().requestFactory(requestFactory).build();
    }

    /**
     * An organisation's single sign-on in the realm (keycloak/sso/configure_sso.py): the email
     * domains whose people sign in with it, and the platform roles it grants (it owns them).
     */
    public record IdentityProvider(String alias, String displayName, Set<String> emailDomains,
            Set<String> managedRoles) {
    }

    private volatile List<IdentityProvider> identityProviders;
    private volatile Instant identityProvidersRead = Instant.EPOCH;

    /** The realm's enabled identity providers; re-read at most once a minute. */
    public List<IdentityProvider> identityProviders() {
        if (identityProviders == null || Instant.now().isAfter(identityProvidersRead.plusSeconds(60))) {
            identityProviders = call(() -> {
                List<?> list = http.get().uri(properties.adminUrl() + "/identity-provider/instances")
                        .header("Authorization", bearer()).retrieve().body(List.class);
                List<IdentityProvider> result = new ArrayList<>();
                if (list != null) {
                    for (Object o : list) {
                        Map<?, ?> idp = (Map<?, ?>) o;
                        if (!Boolean.TRUE.equals(idp.get("enabled")))
                            continue;
                        Map<?, ?> config = idp.get("config") instanceof Map<?, ?> c ? c : Map.of();
                        result.add(new IdentityProvider(str(idp.get("alias")),
                                Objects.toString(idp.get("displayName"), str(idp.get("alias"))),
                                csv(config.get("platformEmailDomains"), true), csv(config.get("platformManagedRoles"), false)));
                    }
                }
                return result;
            }, "list identity providers");
            identityProvidersRead = Instant.now();
        }
        return identityProviders;
    }

    /** The identity providers the user has signed in with (their federated identities). */
    public Set<String> linkedProviders(String userId) {
        return call(() -> {
            List<?> links = http.get().uri(properties.adminUrl() + "/users/{id}/federated-identity", userId)
                    .header("Authorization", bearer()).retrieve().body(List.class);
            Set<String> aliases = new LinkedHashSet<>();
            if (links != null) {
                links.forEach(l -> aliases.add(str(((Map<?, ?>) l).get("identityProvider"))));
            }
            return aliases;
        }, "read the sign-in links of " + userId);
    }

    private static Set<String> csv(Object value, boolean lowerCase) {
        Set<String> result = new LinkedHashSet<>();
        if (value != null) {
            for (String part : String.valueOf(value).split(",")) {
                String v = part.trim();
                if (!v.isEmpty())
                    result.add(lowerCase ? v.toLowerCase() : v);
            }
        }
        return result;
    }

    /** A Keycloak user as the platform sets it: identity fields plus the tenant attribute. */
    public record KeycloakUser(String id, String username, String email, String firstName, String lastName,
            boolean enabled, String tenantId) {
    }

    // ---------------------------------------------------------------- users

    public Optional<KeycloakUser> findUser(String id) {
        return call(() -> {
            try {
                Map<?, ?> user = http.get().uri(properties.adminUrl() + "/users/{id}", id)
                        .header("Authorization", bearer()).retrieve().body(Map.class);
                return Optional.ofNullable(user).map(KeycloakAdminClient::toUser);
            } catch (RestClientResponseException e) {
                if (e.getStatusCode().value() == 404)
                    return Optional.empty();
                throw e;
            }
        }, "read user " + id);
    }

    public Optional<KeycloakUser> findUserByUsername(String username) {
        return call(() -> {
            List<?> users = http.get()
                    .uri(properties.adminUrl() + "/users?username={u}&exact=true", username)
                    .header("Authorization", bearer()).retrieve().body(List.class);
            return users == null ? Optional.<KeycloakUser>empty()
                    : users.stream().map(u -> toUser((Map<?, ?>) u)).findFirst();
        }, "find user " + username);
    }

    /**
     * Creates the user, or adopts the existing one with the same username (a retry after a
     * timeout, or an account made in the Keycloak console). Returns the Keycloak user id.
     */
    public String createUser(KeycloakUser user) {
        return call(() -> {
            try {
                URI location = http.post().uri(properties.adminUrl() + "/users")
                        .header("Authorization", bearer()).contentType(MediaType.APPLICATION_JSON)
                        .body(representation(user, Map.of())).retrieve().toBodilessEntity()
                        .getHeaders().getLocation();
                if (location == null)
                    throw new KeycloakAdminException(0, "Keycloak created the user but returned no id", null);
                String path = location.getPath();
                return path.substring(path.lastIndexOf('/') + 1);
            } catch (RestClientResponseException e) {
                if (e.getStatusCode().value() == HttpStatus.CONFLICT.value()) {
                    return findUserByUsername(user.username()).map(KeycloakUser::id)
                            .orElseThrow(() -> new KeycloakAdminException(409,
                                    "A Keycloak account with the email " + user.email()
                                            + " exists under another username", e));
                }
                throw e;
            }
        }, "create user " + user.username());
    }

    /** Updates names, email, enabled and tenant; other attributes the user has are kept. */
    public void updateUser(KeycloakUser user) {
        call(() -> {
            Map<?, ?> current = http.get().uri(properties.adminUrl() + "/users/{id}", user.id())
                    .header("Authorization", bearer()).retrieve().body(Map.class);
            Map<String, Object> attributes = new HashMap<>();
            if (current != null && current.get("attributes") instanceof Map<?, ?> existing) {
                existing.forEach((k, v) -> attributes.put(String.valueOf(k), v));
            }
            http.put().uri(properties.adminUrl() + "/users/{id}", user.id())
                    .header("Authorization", bearer()).contentType(MediaType.APPLICATION_JSON)
                    .body(representation(user, attributes)).retrieve().toBodilessEntity();
            return null;
        }, "update user " + user.id());
    }

    public boolean hasPassword(String userId) {
        return call(() -> {
            List<?> credentials = http.get().uri(properties.adminUrl() + "/users/{id}/credentials", userId)
                    .header("Authorization", bearer()).retrieve().body(List.class);
            return credentials != null && credentials.stream()
                    .anyMatch(c -> "password".equals(((Map<?, ?>) c).get("type")));
        }, "read credentials of " + userId);
    }

    public void setPassword(String userId, String password, boolean temporary) {
        call(() -> http.put().uri(properties.adminUrl() + "/users/{id}/reset-password", userId)
                .header("Authorization", bearer()).contentType(MediaType.APPLICATION_JSON)
                .body(Map.of("type", "password", "value", password, "temporary", temporary))
                .retrieve().toBodilessEntity(), "set password of " + userId);
    }

    /**
     * Keycloak's "execute actions" email (e.g. UPDATE_PASSWORD): the invitation, branded by the
     * realm's email theme. After the actions the link returns to redirectUri via the app's client.
     */
    public void sendActionsEmail(String userId, Collection<String> actions, String redirectUri) {
        call(() -> http.put()
                .uri(properties.adminUrl() + "/users/{id}/execute-actions-email?client_id={c}&redirect_uri={r}&lifespan={l}",
                        userId, properties.getWebClientId(), redirectUri,
                        properties.getInvitationLifespan().toSeconds())
                .header("Authorization", bearer()).contentType(MediaType.APPLICATION_JSON)
                .body(List.copyOf(actions)).retrieve().toBodilessEntity(), "email actions " + actions + " to " + userId);
    }

    /** Ends all the user's sessions (e.g. on deactivation). */
    public void logout(String userId) {
        call(() -> http.post().uri(properties.adminUrl() + "/users/{id}/logout", userId)
                .header("Authorization", bearer()).retrieve().toBodilessEntity(), "log out " + userId);
    }

    // ---------------------------------------------------------------- realm roles

    /**
     * Makes the user's realm roles among platformRoles exactly desired: missing ones are added
     * (created in the realm first when new), extra platform roles removed. Roles outside
     * platformRoles (Keycloak's own, or ones another system manages) are left alone.
     */
    public void syncRealmRoles(String userId, Set<String> desired, Set<String> platformRoles) {
        call(() -> {
            List<?> current = http.get().uri(properties.adminUrl() + "/users/{id}/role-mappings/realm", userId)
                    .header("Authorization", bearer()).retrieve().body(List.class);
            Set<String> have = new LinkedHashSet<>();
            List<Map<String, Object>> remove = new ArrayList<>();
            if (current != null) {
                for (Object o : current) {
                    Map<?, ?> role = (Map<?, ?>) o;
                    String name = String.valueOf(role.get("name"));
                    have.add(name);
                    if (platformRoles.contains(name) && !desired.contains(name) && !KEYCLOAK_ROLES.contains(name)) {
                        remove.add(Map.of("id", role.get("id"), "name", name));
                    }
                }
            }
            List<Map<String, Object>> add = desired.stream().filter(name -> !have.contains(name))
                    .map(this::realmRole).map(r -> Map.<String, Object>of("id", r.get("id"), "name", r.get("name")))
                    .toList();
            if (!add.isEmpty()) {
                http.post().uri(properties.adminUrl() + "/users/{id}/role-mappings/realm", userId)
                        .header("Authorization", bearer()).contentType(MediaType.APPLICATION_JSON)
                        .body(add).retrieve().toBodilessEntity();
            }
            if (!remove.isEmpty()) {
                http.method(HttpMethod.DELETE)
                        .uri(properties.adminUrl() + "/users/{id}/role-mappings/realm", userId)
                        .header("Authorization", bearer()).contentType(MediaType.APPLICATION_JSON)
                        .body(remove).retrieve().toBodilessEntity();
            }
            return null;
        }, "sync realm roles of " + userId);
    }

    /** The realm role, created first when the platform has a role Keycloak doesn't know yet. */
    private Map<?, ?> realmRole(String name) {
        try {
            return http.get().uri(properties.adminUrl() + "/roles/{name}", name)
                    .header("Authorization", bearer()).retrieve().body(Map.class);
        } catch (RestClientResponseException e) {
            if (e.getStatusCode().value() != 404)
                throw e;
        }
        http.post().uri(properties.adminUrl() + "/roles").header("Authorization", bearer())
                .contentType(MediaType.APPLICATION_JSON)
                .body(Map.of("name", name, "description", "M&E platform role")).retrieve().toBodilessEntity();
        log.info("Created realm role {} in Keycloak", name);
        return http.get().uri(properties.adminUrl() + "/roles/{name}", name)
                .header("Authorization", bearer()).retrieve().body(Map.class);
    }

    // ---------------------------------------------------------------- plumbing

    private static Map<String, Object> representation(KeycloakUser user, Map<String, Object> attributes) {
        Map<String, Object> rep = new HashMap<>();
        rep.put("username", user.username());
        rep.put("email", user.email());
        // the platform vouches for the address it invited, and links SSO sign-ins to it by email
        rep.put("emailVerified", true);
        rep.put("firstName", user.firstName());
        rep.put("lastName", user.lastName());
        rep.put("enabled", user.enabled());
        Map<String, Object> attrs = new HashMap<>(attributes);
        if (user.tenantId() != null) {
            attrs.put("tenant_id", List.of(user.tenantId()));
        } else {
            attrs.remove("tenant_id");
        }
        rep.put("attributes", attrs);
        return rep;
    }

    private static KeycloakUser toUser(Map<?, ?> rep) {
        String tenant = null;
        if (rep.get("attributes") instanceof Map<?, ?> attrs && attrs.get("tenant_id") instanceof List<?> values
                && !values.isEmpty()) {
            tenant = String.valueOf(values.getFirst());
        }
        return new KeycloakUser(str(rep.get("id")), str(rep.get("username")), str(rep.get("email")),
                str(rep.get("firstName")), str(rep.get("lastName")), Boolean.TRUE.equals(rep.get("enabled")), tenant);
    }

    private static String str(Object value) {
        return value == null ? null : String.valueOf(value);
    }

    /** A cached service-account token, renewed shortly before it expires. */
    private synchronized String bearer() {
        if (accessToken == null || Instant.now().isAfter(accessTokenExpiry.minusSeconds(30))) {
            if (properties.getAdminClientSecret() == null || properties.getAdminClientSecret().isBlank()) {
                throw new KeycloakAdminException(0,
                        "KEYCLOAK_ADMIN_CLIENT_SECRET is not set; the API can't provision users in Keycloak", null);
            }
            LinkedMultiValueMap<String, String> form = new LinkedMultiValueMap<>();
            form.add("grant_type", "client_credentials");
            form.add("client_id", properties.getAdminClientId());
            form.add("client_secret", properties.getAdminClientSecret());
            Map<?, ?> token = http.post().uri(properties.realmUrl() + "/protocol/openid-connect/token")
                    .contentType(MediaType.APPLICATION_FORM_URLENCODED).body(form).retrieve().body(Map.class);
            if (token == null || token.get("access_token") == null) {
                throw new KeycloakAdminException(0, "Keycloak returned no service-account token", null);
            }
            accessToken = String.valueOf(token.get("access_token"));
            long expiresIn = token.get("expires_in") instanceof Number n ? n.longValue() : 60;
            accessTokenExpiry = Instant.now().plusSeconds(expiresIn);
        }
        return "Bearer " + accessToken;
    }

    private synchronized void forgetToken() {
        accessToken = null;
    }

    private <T> T call(Supplier<T> action, String what) {
        try {
            return action.get();
        } catch (KeycloakAdminException e) {
            throw e;
        } catch (RestClientResponseException e) {
            if (e.getStatusCode().value() == 401) {
                forgetToken(); // revoked or rotated: fetch a new one on the next attempt
            }
            throw new KeycloakAdminException(e.getStatusCode().value(), "Keycloak refused to " + what + ": "
                    + e.getStatusCode().value() + " " + e.getResponseBodyAsString(), e);
        } catch (RestClientException e) {
            throw new KeycloakAdminException(0, "Keycloak unreachable (" + what + "): " + e.getMessage(), e);
        }
    }
}
