package com.foxcraft.meapi.kobo;

import lombok.Data;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.context.annotation.Configuration;

/**
 * KoboToolbox's KPI (the FormBuilder) as the API reaches it: its public URL (through the gateway)
 * and the service token of its private API (kobo/iita_kpi/api.py). Without a URL, form linking
 * and data collectors are off.
 */
@Data
@Configuration
@ConfigurationProperties(prefix = "app.kobo")
public class KoboProperties {
    /** e.g. http://formbuilder.me.test */
    private String url;
    private String serviceToken;

    public boolean enabled() {
        return url != null && !url.isBlank() && serviceToken != null && !serviceToken.isBlank();
    }

    public String baseUrl() {
        return url.endsWith("/") ? url.substring(0, url.length() - 1) : url;
    }
}
