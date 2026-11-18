package com.foxcraft.meapi.messaging;

import org.springframework.web.util.HtmlUtils;

import java.util.Collection;
import java.util.List;

/**
 * The platform's emails, in one IITA-branded HTML layout (navy header, orange accent,
 * the frontend theme's colours). Every value from users is HTML-escaped.
 */
public final class EmailTemplates {
    static final String PLATFORM = "IITA Monitoring &amp; Evaluation Platform";
    private static final String NAVY = "#07162a";
    private static final String ORANGE = "#f26522";

    public record Email(String subject, String html) {
    }

    private EmailTemplates() {
    }

    /**
     * To a user whose access an admin approved (an access request): their role(s) and
     * organisation, and where to sign in. Invited users get Keycloak's set-password email instead.
     */
    public static Email accessGranted(String firstName, String email, Collection<String> roles, String entityName,
            String signInUrl) {
        StringBuilder body = new StringBuilder();
        body.append(p("Hello " + esc(firstName) + ","));
        body.append(p("You have been given access to the " + PLATFORM + "."));
        body.append(table(List.of(
                row("Account", esc(email)),
                row("Organisation", esc(entityName == null ? "International Institute of Tropical Agriculture" : entityName)),
                row("Role", esc(roles.isEmpty() ? "-" : String.join(", ", roles))))));
        body.append(p("Sign in the same way as before, with <strong>" + esc(email) + "</strong>."));
        body.append(button("Go to the platform", signInUrl));
        body.append(small("If you were not expecting this email, you can ignore it."));
        return new Email("Your access to the IITA Data Collection and M&E Platform", layout("Welcome to the platform", body.toString()));
    }

    /** Invitation for someone whose institution signs in through its own SSO (signInName). */
    public static Email ssoInvitation(String firstName, String email, Collection<String> roles, String entityName,
            String signInName, String signInUrl) {
        StringBuilder body = new StringBuilder();
        body.append(p("Hello " + esc(firstName) + ","));
        body.append(p("You have been given access to the " + PLATFORM + "."));
        body.append(table(List.of(
                row("Account", esc(email)),
                row("Organisation", esc(entityName == null ? "International Institute of Tropical Agriculture" : entityName)),
                row("Role", esc(roles.isEmpty() ? "-" : String.join(", ", roles))))));
        body.append(p("Sign in with your organisation account (<strong>" + esc(signInName) + "</strong>): "
                + "there is no separate password for the platform."));
        body.append(button("Go to the platform", signInUrl));
        body.append(small("If you were not expecting this invitation, you can ignore this email."));
        return new Email("Your access to the IITA Data Collection and M&E Platform", layout("Welcome to the platform", body.toString()));
    }

    /**
     * To a data collector: their personal link to fill in a project form. The link carries their
     * own token (no sign-in needed), so it is for them alone.
     */
    public static Email collectorLink(String firstName, String projectName, String formName, String enketoUrl,
            String collectUrl, String formsUrl) {
        StringBuilder body = new StringBuilder();
        body.append(p("Hello " + esc(firstName) + ","));
        body.append(p("You have been assigned to collect data for <strong>" + esc(projectName) + "</strong> with the form <strong>"
                + esc(formName) + "</strong>. This is your personal link to submit responses:"));
        body.append(button("Open the form", enketoUrl));
        body.append(p("Or copy this address into your browser:<br><span style=\"word-break:break-all;font-size:13px\">"
                + esc(enketoUrl) + "</span>"));
        body.append(p("Once it has opened with a connection, the form keeps working offline on that device; "
                + "submit your responses when you are back online."));
        if (collectUrl != null && !collectUrl.isBlank()) {
            body.append(p("<strong>KoboCollect (Android):</strong> in Settings, Project management, add a project by "
                    + "<em>manual entry</em> with this server URL, no username or password:<br>"
                    + "<span style=\"word-break:break-all;font-size:13px\">" + esc(collectUrl) + "</span>"));
        }
        body.append(p("You can also see your forms and this link any time after signing in to the platform."));
        body.append(button("My forms", formsUrl));
        body.append(small("This link is personal: do not share it, because responses sent through it are recorded under your name. "
                + "If it was shared by mistake, ask your project manager for a new one."));
        return new Email("Your link to submit data: " + formName, layout("Your data collection link", body.toString()));
    }

    /** To the admin mailbox: someone signed in with an SSO account nobody has set up. */
    public static Email accessRequest(String email, String name, String signedInWith, String adminUrl) {
        StringBuilder body = new StringBuilder();
        body.append(p("Someone signed in to the " + PLATFORM + " with an account that has not been set up."));
        body.append(table(List.of(
                row("Email", esc(email)),
                row("Name", esc(name == null ? "-" : name)),
                row("Signed in with", esc(signedInWith)))));
        body.append(p("They could not get in. To give them access, open the user (status <em>Access request</em>), "
                + "assign an organisation and role, then activate the account. They will be emailed when you do."));
        body.append(button("Review access requests", adminUrl));
        return new Email("Access request: " + email, layout("New access request", body.toString()));
    }

    // ---------------------------------------------------------------- layout

    static String layout(String heading, String content) {
        return """
                <!doctype html><html><body style="margin:0;padding:0;background:#f4f6f9;font-family:Arial,Helvetica,sans-serif;color:#1f2937">
                <table role="presentation" width="100%%" cellpadding="0" cellspacing="0" style="background:#f4f6f9;padding:24px 0">
                <tr><td align="center">
                <table role="presentation" width="600" cellpadding="0" cellspacing="0" style="max-width:600px;width:100%%;background:#ffffff;border-radius:8px;overflow:hidden">
                <tr><td style="background:%s;padding:20px 28px;color:#ffffff">
                  <div style="font-size:20px;font-weight:bold;letter-spacing:.5px">IITA</div>
                  <div style="font-size:13px;opacity:.85">%s</div>
                </td></tr>
                <tr><td style="height:4px;background:%s"></td></tr>
                <tr><td style="padding:28px">
                  <h1 style="font-size:20px;margin:0 0 16px;color:%s">%s</h1>
                  %s
                </td></tr>
                <tr><td style="padding:16px 28px;background:#f9fafb;font-size:12px;color:#6b7280">
                  International Institute of Tropical Agriculture &middot; %s<br>This is an automated message; please do not reply.
                </td></tr>
                </table></td></tr></table></body></html>"""
                .formatted(NAVY, PLATFORM, ORANGE, NAVY, heading, content, PLATFORM);
    }

    private static String p(String html) {
        return "<p style=\"margin:0 0 14px;line-height:1.5\">" + html + "</p>";
    }

    private static String small(String html) {
        return "<p style=\"margin:20px 0 0;font-size:12px;color:#6b7280\">" + html + "</p>";
    }

    private static String button(String label, String url) {
        if (url == null || url.isBlank())
            return "";
        return "<p style=\"margin:20px 0\"><a href=\"" + esc(url) + "\" style=\"background:" + ORANGE
                + ";color:#ffffff;text-decoration:none;padding:12px 22px;border-radius:6px;font-weight:bold;display:inline-block\">"
                + label + "</a></p>";
    }

    private static String table(List<String> rows) {
        return "<table role=\"presentation\" cellpadding=\"0\" cellspacing=\"0\" style=\"margin:0 0 16px;font-size:14px\">"
                + String.join("", rows) + "</table>";
    }

    private static String row(String label, String valueHtml) {
        return "<tr><td style=\"padding:4px 16px 4px 0;color:#6b7280\">" + label
                + "</td><td style=\"padding:4px 0;font-weight:bold\">" + valueHtml + "</td></tr>";
    }

    static String esc(String value) {
        return value == null ? "" : HtmlUtils.htmlEscape(value);
    }
}
