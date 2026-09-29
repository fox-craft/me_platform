package com.foxcraft.meapi.messaging;

import com.foxcraft.meapi.auth.domain.AuthProvider;
import com.foxcraft.meapi.auth.domain.User;
import com.foxcraft.meapi.config.AppConfig;
import com.foxcraft.meapi.messaging.outbox.EmailKind;
import com.foxcraft.meapi.messaging.outbox.EmailOutboxService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;

import java.util.List;
import java.util.Objects;

/**
 * The account emails (invitation, access request, password changed/reset), built from
 * EmailTemplates and queued in the outbox. Call these inside the transaction that makes the
 * change: the email is stored with it and sent after commit, with retries.
 */
@Slf4j
@Component
@RequiredArgsConstructor
public class AccountEmails {
    private final EmailOutboxService outbox;
    private final AppConfig appConfig;

    /** Role(s), organisation and sign-in instructions; tempPassword only for password sign-in. */
    public void invitation(User user, String tempPassword) {
        List<String> roles = user.getRoles().stream()
                .map(r -> r.getDisplayName() != null ? r.getDisplayName() : r.getName()).sorted().toList();
        String entityName = user.getEntity() == null ? null : user.getEntity().getName();
        var providers = user.getAuthProviders().isEmpty() ? java.util.Set.of(AuthProvider.PASSWORD)
                : user.getAuthProviders();
        outbox.enqueue(EmailKind.INVITATION, user.getId(), List.of(user.getEmail()), EmailTemplates.invitation(
                user.getFirstName(), user.getEmail(), roles, entityName, providers, tempPassword, link("/login")));
    }

    /** To the configured admin mailbox (APP_ACCESS_REQUEST_EMAILS). */
    public void accessRequest(String email, String name, AuthProvider provider) {
        List<String> recipients = appConfig.getEmailConfig().getAccessRequestRecipients();
        if (recipients == null || recipients.stream().allMatch(r -> r == null || r.isBlank())) {
            log.warn("Access request from {} but APP_ACCESS_REQUEST_EMAILS is empty; nobody is notified", email);
            return;
        }
        outbox.enqueue(EmailKind.ACCESS_REQUEST, null, recipients,
                EmailTemplates.accessRequest(email, name, provider, link("/admin/iam/users?status=ACCESS_REQUEST")));
    }

    public void passwordChanged(User user) {
        outbox.enqueue(EmailKind.PASSWORD_CHANGED, user.getId(), List.of(user.getEmail()),
                EmailTemplates.passwordChanged(user.getFirstName(), user.getEmail()));
    }

    /** signInUrl (from the caller) is only used when it points at the platform's own frontend. */
    public void passwordReset(User user, String tempPassword, String signInUrl) {
        String base = link("");
        String url = signInUrl != null && !base.isEmpty() && signInUrl.startsWith(base) ? signInUrl : link("/login");
        outbox.enqueue(EmailKind.PASSWORD_RESET, user.getId(), List.of(user.getEmail()),
                EmailTemplates.passwordReset(user.getFirstName(), tempPassword, url));
    }

    private String link(String path) {
        String base = Objects.requireNonNullElse(appConfig.getFrontendUrl(), "");
        return base.endsWith("/") ? base.substring(0, base.length() - 1) + path : base + path;
    }
}
