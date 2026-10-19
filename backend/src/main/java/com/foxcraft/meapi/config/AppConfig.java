package com.foxcraft.meapi.config;

import lombok.Data;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.context.annotation.Configuration;

import java.time.Duration;
import java.util.ArrayList;
import java.util.List;

@Data
@Configuration
@ConfigurationProperties(prefix = "app")
public class AppConfig {
    private EmailConfig emailConfig;
    private Security security;
    private Urls urls;
    private ParentEntity parentEntity;
    /** The frontend's base URL, for links in emails (sign in, admin pages). */
    private String frontendUrl;

    @Data
    public static class EmailConfig {
        private String entity;
        private String origin;
        /** Who is emailed when someone signs in through Keycloak without an account here. */
        private List<String> accessRequestRecipients = new ArrayList<>();
        /** How often queued emails (app_email_outbox) are retried; read by EmailOutboxWorker's @Scheduled. */
        private Duration outboxPollInterval = Duration.ofSeconds(30);
    }

    @Data
    public static class Security {
        private SuperAdmin superAdmin;
    }
    @Data
    public static class SuperAdmin {
        private String username;
        private String password;
    }
    @Data
    public static class Urls {
        private String dev;
        private String prod;
    }

    @Data
    public static class ParentEntity {
        private String name;
        private String abbrev;
    }
}
