package com.foxcraft.meapi.kobo;

import com.foxcraft.meapi.auth.domain.Status;
import com.foxcraft.meapi.auth.domain.User;
import com.foxcraft.meapi.auth.provisioning.ProvisioningAction;
import com.foxcraft.meapi.auth.provisioning.ProvisioningHandler;
import com.foxcraft.meapi.auth.provisioning.ProvisioningTarget;
import com.foxcraft.meapi.corev2.model.CollectorStatus;
import com.foxcraft.meapi.corev2.model.FormCollector;
import com.foxcraft.meapi.corev2.repository.FormCollectorRepository;
import com.foxcraft.meapi.messaging.AccountEmails;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.List;

/**
 * Makes the user's FormBuilder access ({@link KoboAccessSync}) match the platform, and their data
 * collectors in KPI match their FormCollector assignments: creates the
 * missing ones (and stores their links), removes revoked ones, and takes them all out of KPI
 * while the user is deactivated (the assignments stay, and come back on reactivation). Every
 * run reconciles all of the user's assignments, so retries are safe; a user without any costs
 * no call to KPI.
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class KoboCollectorProvisioner implements ProvisioningHandler {
    private final KoboClient kobo;
    private final FormCollectorRepository collectors;
    private final KoboAccessSync accessSync;
    private final AccountEmails emails;

    @Override
    public ProvisioningTarget target() {
        return ProvisioningTarget.KOBO;
    }

    @Override
    public boolean enabled() {
        return kobo.enabled();
    }

    @Override
    public void handle(ProvisioningAction action, User user) {
        // their FormBuilder account and the forms they reach follow their platform access
        accessSync.sync(user);
        List<FormCollector> assigned = collectors.findByUserId(user.getId());
        if (assigned.isEmpty()) {
            return;
        }
        boolean active = user.getStatus() == Status.ACTIVE || user.getStatus() == Status.PENDING_ACTIVATION;
        List<String> errors = new ArrayList<>();
        for (FormCollector collector : assigned) {
            try {
                if (collector.getStatus() == CollectorStatus.REVOKING) {
                    revoke(collector);
                    collectors.delete(collector);
                } else if (!active) {
                    revoke(collector);
                    collector.setStatus(CollectorStatus.PENDING);
                    collectors.save(collector);
                } else {
                    // collectors active before emails existed were given their link in the app: don't mail them all now
                    boolean legacy = collector.getStatus() == CollectorStatus.ACTIVE && collector.getEmailedEnketoUrl() == null;
                    ensure(collector, user);
                    if (!legacy && !collector.getEnketoUrl().equals(collector.getEmailedEnketoUrl())) {
                        emails.collectorLink(collector);   // new or changed link: tell the collector
                    }
                    collectors.save(collector);
                }
            } catch (KoboException e) {
                collector.setStatus(CollectorStatus.FAILED);
                collector.setLastError(e.getMessage());
                collectors.save(collector);
                errors.add(e.getMessage());
            }
        }
        if (!errors.isEmpty()) {
            throw new KoboException(0, String.join("; ", errors), null);
        }
    }

    private void ensure(FormCollector collector, User user) {
        String assetUid = collector.getForm().getAssetUid();
        KoboForms.Collector kpi = null;
        if (collector.getKpiCollectorUid() != null) {
            try {
                kpi = kobo.collector(collector.getKpiCollectorUid());
            } catch (KoboException e) {
                if (e.status() != 404)
                    throw e;
            }
            // a collector that doesn't reach its form (e.g. left in another group) is replaced
            if (kpi != null && !assetUid.equals(kpi.assetUid())) {
                log.warn("Data collector {} of {} doesn't reach form {}; replacing it", kpi.uid(), user.getEmail(),
                        assetUid);
                kobo.deleteCollector(kpi.uid());
                kpi = null;
            }
        }
        if (kpi == null) {
            kpi = kobo.createCollector(assetUid, collectorName(user));
            log.info("Created data collector {} for {} on form {}", kpi.uid(), user.getEmail(), assetUid);
        }
        collector.setKpiCollectorUid(kpi.uid());
        collector.setEnketoUrl(kpi.enketoUrl());
        collector.setCollectUrl(kpi.collectUrl());
        collector.setStatus(CollectorStatus.ACTIVE);
        collector.setLastError(null);
    }

    private void revoke(FormCollector collector) {
        if (collector.getKpiCollectorUid() != null) {
            kobo.deleteCollector(collector.getKpiCollectorUid());
            log.info("Removed data collector {} ({})", collector.getKpiCollectorUid(), collector.getUser().getEmail());
        }
        collector.setKpiCollectorUid(null);
        collector.setEnketoUrl(null);
        collector.setCollectUrl(null);
    }

    /** How KPI's project history names this collector's submissions. */
    static String collectorName(User user) {
        String name = (nonBlank(user.getFirstName()) + " " + nonBlank(user.getLastName())).trim();
        String label = name.isEmpty() || name.equals("-") ? user.getEmail() : name + " <" + user.getEmail() + ">";
        label = label + " · " + user.getId();
        return label.length() > 200 ? label.substring(0, 200) : label;
    }

    private static String nonBlank(String value) {
        return value == null || value.equals("-") ? "" : value;
    }
}
