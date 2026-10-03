package com.foxcraft.meapi.auth.sso;

import lombok.Data;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.context.annotation.Configuration;

import java.time.Duration;

/** The Keycloak realm the API trusts and provisions users in (app.keycloak.*). */
@Data
@Configuration
@ConfigurationProperties(prefix = "app.keycloak")
public class KeycloakProperties {
    /** Base URL the API calls Keycloak on, e.g. http://keycloak:8080 inside Docker. */
    private String url;
    private String realm = "iita";
    private String adminClientId = "meapi-admin";
    private String adminClientSecret;
    /** The app's OIDC client; invitation links return to it once the password is set. */
    private String webClientId = "me-web";
    private Duration invitationLifespan = Duration.ofDays(3);

    public String realmUrl() {
        return trimSlash(url) + "/realms/" + realm;
    }

    public String adminUrl() {
        return trimSlash(url) + "/admin/realms/" + realm;
    }

    private static String trimSlash(String value) {
        return value != null && value.endsWith("/") ? value.substring(0, value.length() - 1) : value;
    }
}
