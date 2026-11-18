package com.foxcraft.meapi.messaging;

import com.foxcraft.meapi.auth.domain.User;
import com.foxcraft.meapi.config.AppConfig;
import com.foxcraft.meapi.corev2.model.FormCollector;
import com.foxcraft.meapi.corev2.model.ProjectForm;
import com.foxcraft.meapi.messaging.outbox.EmailKind;
import com.foxcraft.meapi.messaging.outbox.EmailOutboxService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Objects;

/**
 * The account emails (access granted, access request), built from
 * EmailTemplates and queued in the outbox. Call these inside the transaction that makes the
 * change: the email is stored with it and sent after commit, with retries.
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class AccountEmails {
    private final EmailOutboxService outbox;
    private final AppConfig appConfig;

    /** To a user whose access request an admin approved (invited users get Keycloak's set-password email). */
    public void accessGranted(User user) {
        List<String> roles = user.getRoles().stream()
                .map(r -> r.getDisplayName() != null ? r.getDisplayName() : r.getName()).sorted().toList();
        String entityName = user.getEntity() == null ? null : user.getEntity().getName();
        outbox.enqueue(EmailKind.INVITATION, user.getId(), List.of(user.getEmail()), EmailTemplates.accessGranted(
                user.getFirstName(), user.getEmail(), roles, entityName, link("/")));
    }

    /** Invitation for someone whose institution signs in through its own SSO: no password to set. */
    public void ssoInvitation(User user, String signInName) {
        List<String> roles = user.getRoles().stream()
                .map(r -> r.getDisplayName() != null ? r.getDisplayName() : r.getName()).sorted().toList();
        String entityName = user.getEntity() == null ? null : user.getEntity().getName();
        outbox.enqueue(EmailKind.INVITATION, user.getId(), List.of(user.getEmail()), EmailTemplates.ssoInvitation(
                user.getFirstName(), user.getEmail(), roles, entityName, signInName, link("/")));
    }

    /**
     * To a data collector: their personal submission link for a project form (recorded on the assignment,
     * so the same link isn't emailed twice). Call it inside the transaction that sets the link.
     */
    public void collectorLink(FormCollector collector) {
        User user = collector.getUser();
        if (collector.getEnketoUrl() == null || user.getEmail() == null) {
            return;
        }
        ProjectForm form = collector.getForm();
        outbox.enqueue(EmailKind.COLLECTOR_LINK, user.getId(), List.of(user.getEmail()), EmailTemplates.collectorLink(
                user.getFirstName(), form.getProject().getName(), form.getName() != null ? form.getName() : form.getAssetUid(),
                collector.getEnketoUrl(), collector.getCollectUrl(), link("/forms")));
        collector.setEmailedEnketoUrl(collector.getEnketoUrl());
        collector.setLinkEmailedAt(LocalDateTime.now());
    }

    /** To the configured admin mailbox (APP_ACCESS_REQUEST_EMAILS). */
    public void accessRequest(String email, String name, String signedInWith) {
        List<String> recipients = appConfig.getEmailConfig().getAccessRequestRecipients();
        if (recipients == null || recipients.stream().allMatch(r -> r == null || r.isBlank())) {
            log.warn("Access request from {} but APP_ACCESS_REQUEST_EMAILS is empty; nobody is notified", email);
            return;
        }
        outbox.enqueue(EmailKind.ACCESS_REQUEST, null, recipients,
                EmailTemplates.accessRequest(email, name, signedInWith, link("/admin/iam/users?status=ACCESS_REQUEST")));
    }

    private String link(String path) {
        String base = Objects.requireNonNullElse(appConfig.getFrontendUrl(), "");
        return base.endsWith("/") ? base.substring(0, base.length() - 1) + path : base + path;
    }
}
