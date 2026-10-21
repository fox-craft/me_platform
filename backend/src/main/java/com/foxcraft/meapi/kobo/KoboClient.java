package com.foxcraft.meapi.kobo;

import org.springframework.http.MediaType;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.client.RestClientResponseException;

import java.time.Duration;
import java.util.Map;
import java.util.function.Supplier;

/**
 * KPI's private API for the platform (kobo/iita_kpi/api.py): the forms a user can edit, a
 * form's structure, and data collectors. Failures are thrown as {@link KoboException}.
 */
@Component
public class KoboClient {
    private final KoboProperties properties;
    private final RestClient http;

    public KoboClient(KoboProperties properties) {
        this.properties = properties;
        SimpleClientHttpRequestFactory requestFactory = new SimpleClientHttpRequestFactory();
        requestFactory.setConnectTimeout(Duration.ofSeconds(5));
        requestFactory.setReadTimeout(Duration.ofSeconds(30));
        this.http = RestClient.builder().requestFactory(requestFactory).build();
    }

    public boolean enabled() {
        return properties.enabled();
    }

    /** The survey forms the KPI user with this email can edit. */
    public KoboForms.FormList forms(String email) {
        return call(() -> http.get().uri(api("/forms/?email={email}"), email).header("Authorization", bearer())
                .retrieve().body(KoboForms.FormList.class), "list the forms of " + email);
    }

    public KoboForms.Structure form(String assetUid) {
        return call(() -> http.get().uri(api("/forms/{uid}/"), assetUid).header("Authorization", bearer())
                .retrieve().body(KoboForms.Structure.class), "read form " + assetUid);
    }

    public KoboForms.Collector createCollector(String assetUid, String name) {
        return call(() -> http.post().uri(api("/collectors/")).header("Authorization", bearer())
                .contentType(MediaType.APPLICATION_JSON).body(Map.of("asset_uid", assetUid, "name", name))
                .retrieve().body(KoboForms.Collector.class), "create a data collector for " + assetUid);
    }

    public KoboForms.Collector collector(String collectorUid) {
        return call(() -> http.get().uri(api("/collectors/{uid}/"), collectorUid).header("Authorization", bearer())
                .retrieve().body(KoboForms.Collector.class), "read data collector " + collectorUid);
    }

    public KoboForms.Collector rotateCollector(String collectorUid) {
        return call(() -> http.post().uri(api("/collectors/{uid}/rotate/"), collectorUid)
                .header("Authorization", bearer()).retrieve().body(KoboForms.Collector.class),
                "rotate data collector " + collectorUid);
    }

    /** Revokes the collector's links; a collector KPI no longer has counts as revoked. */
    public void deleteCollector(String collectorUid) {
        call(() -> {
            try {
                http.delete().uri(api("/collectors/{uid}/"), collectorUid).header("Authorization", bearer())
                        .retrieve().toBodilessEntity();
            } catch (RestClientResponseException e) {
                if (e.getStatusCode().value() != 404)
                    throw e;
            }
            return null;
        }, "delete data collector " + collectorUid);
    }

    /** Makes the user's KPI account match their platform access (see {@link KoboForms.UserAccess}). */
    public void syncUser(KoboForms.UserAccess access) {
        call(() -> {
            http.put().uri(api("/users/")).header("Authorization", bearer()).contentType(MediaType.APPLICATION_JSON)
                    .body(access).retrieve().toBodilessEntity();
            return null;
        }, "sync the FormBuilder access of " + access.email());
    }

    private String api(String path) {
        if (!enabled()) {
            throw new KoboException(0, "KoboToolbox is not connected (KOBO_URL / KOBO_SERVICE_TOKEN)", null);
        }
        return properties.baseUrl() + "/iita-api" + path;
    }

    private String bearer() {
        return "Bearer " + properties.getServiceToken();
    }

    private <T> T call(Supplier<T> action, String what) {
        try {
            return action.get();
        } catch (KoboException e) {
            throw e;
        } catch (RestClientResponseException e) {
            throw new KoboException(e.getStatusCode().value(), "The FormBuilder refused to " + what + ": "
                    + e.getStatusCode().value() + " " + e.getResponseBodyAsString(), e);
        } catch (RestClientException e) {
            throw new KoboException(0, "The FormBuilder can't be reached (" + what + "): " + e.getMessage(), e);
        }
    }
}
