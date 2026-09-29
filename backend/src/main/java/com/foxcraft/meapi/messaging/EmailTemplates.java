package com.foxcraft.meapi.messaging;

import com.foxcraft.meapi.auth.domain.AuthProvider;
import org.springframework.web.util.HtmlUtils;

import java.util.ArrayList;
import java.util.Collection;
import java.util.List;
import java.util.Set;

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
     * Invitation for a user an admin set up (or approved): their role(s) and organisation,
     * and how to sign in with each provider they can use. tempPassword only for PASSWORD.
     */
    public static Email invitation(String firstName, String email, Collection<String> roles, String entityName,
            Set<AuthProvider> providers, String tempPassword, String signInUrl) {
        StringBuilder body = new StringBuilder();
        body.append(p("Hello " + esc(firstName) + ","));
        body.append(p("You have been given access to the " + PLATFORM + "."));
        body.append(table(List.of(
                row("Account", esc(email)),
                row("Organisation", esc(entityName == null ? "International Institute of Tropical Agriculture" : entityName)),
                row("Role", esc(roles.isEmpty() ? "-" : String.join(", ", roles))))));
        body.append(h("How to sign in"));
        List<String> steps = new ArrayList<>();
        if (providers.contains(AuthProvider.PASSWORD) && tempPassword != null) {
            steps.add("<strong>Email and password</strong>: sign in with <strong>" + esc(email)
                    + "</strong> and the temporary password <code style=\"font-size:15px;background:#f3f4f6;padding:2px 6px;border-radius:4px\">"
                    + esc(tempPassword) + "</code>. You will be asked to choose your own password straight away.");
        } else if (providers.contains(AuthProvider.PASSWORD)) {
            steps.add("<strong>Email and password</strong>: sign in with <strong>" + esc(email)
                    + "</strong> and your password.");
        }
        if (providers.contains(AuthProvider.GOOGLE)) {
            steps.add("<strong>Google</strong>: choose <em>Sign in with Google</em> and pick the Google account "
                    + "<strong>" + esc(email) + "</strong>.");
        }
        if (providers.contains(AuthProvider.MICROSOFT_ENTRA)) {
            steps.add("<strong>Microsoft</strong>: choose <em>Sign in with Microsoft</em> and use your organisation "
                    + "account <strong>" + esc(email) + "</strong>.");
        }
        body.append("<ul style=\"padding-left:20px;margin:0 0 16px\">");
        steps.forEach(s -> body.append("<li style=\"margin-bottom:8px\">").append(s).append("</li>"));
        body.append("</ul>");
        body.append(button("Go to the platform", signInUrl));
        body.append(small("If you were not expecting this invitation, you can ignore this email."));
        return new Email("Your access to the IITA M&E Platform", layout("Welcome to the platform", body.toString()));
    }

    /** To the admin mailbox: someone signed in with an SSO account nobody has set up. */
    public static Email accessRequest(String email, String name, AuthProvider provider, String adminUrl) {
        StringBuilder body = new StringBuilder();
        body.append(p("Someone signed in to the " + PLATFORM + " with an account that has not been set up."));
        body.append(table(List.of(
                row("Email", esc(email)),
                row("Name", esc(name == null ? "-" : name)),
                row("Signed in with", esc(provider.label())))));
        body.append(p("They could not get in. To give them access, open the user (status <em>Access request</em>), "
                + "assign an organisation and role, then activate the account. They will be emailed when you do."));
        body.append(button("Review access requests", adminUrl));
        return new Email("Access request: " + email, layout("New access request", body.toString()));
    }

    public static Email passwordReset(String firstName, String tempPassword, String signInUrl) {
        String body = p("Hello " + esc(firstName) + ",")
                + p("Your password for the " + PLATFORM + " has been reset.")
                + p("Temporary password: <code style=\"font-size:15px;background:#f3f4f6;padding:2px 6px;border-radius:4px\">"
                        + esc(tempPassword) + "</code>")
                + p("Sign in with it and you will be asked to choose a new password.")
                + button("Sign in", signInUrl)
                + small("If you did not ask for this, contact your administrator.");
        return new Email("Your IITA M&E Platform password was reset", layout("Password reset", body));
    }

    public static Email passwordChanged(String firstName, String email) {
        String body = p("Hello " + esc(firstName) + ",")
                + p("The password for <strong>" + esc(email) + "</strong> on the " + PLATFORM + " was changed.")
                + small("If you did not change it, contact your administrator immediately.");
        return new Email("Your IITA M&E Platform password was changed", layout("Password changed", body));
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

    private static String h(String text) {
        return "<h2 style=\"font-size:16px;margin:20px 0 10px;color:" + NAVY + "\">" + text + "</h2>";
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
