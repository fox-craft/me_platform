package com.foxcraft.meapi.messaging;

import com.foxcraft.meapi.auth.domain.AuthProvider;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Set;

import static org.assertj.core.api.Assertions.assertThat;

class EmailTemplatesTest {

    @Test
    void passwordInvitationCarriesRoleEntityAndTemporaryPassword() {
        EmailTemplates.Email email = EmailTemplates.invitation("Amaka", "amaka@iita.org", List.of("Program Leader"),
                "Partner Org", Set.of(AuthProvider.PASSWORD), "Xy12ab34", "http://localhost:3000/login");

        assertThat(email.html()).contains("Program Leader", "Partner Org", "Xy12ab34", "http://localhost:3000/login",
                "IITA");
        assertThat(email.html()).doesNotContain("Sign in with Google");
    }

    @Test
    void ssoInvitationHasNoPassword() {
        EmailTemplates.Email email = EmailTemplates.invitation("Amaka", "amaka@iita.org", List.of("Donor"), "Donor Org",
                Set.of(AuthProvider.GOOGLE, AuthProvider.MICROSOFT_ENTRA), null, "http://x/login");

        assertThat(email.html()).contains("Sign in with Google", "Sign in with Microsoft")
                .doesNotContain("temporary password");
    }

    @Test
    void userValuesAreEscaped() {
        EmailTemplates.Email email = EmailTemplates.accessRequest("x@y.org", "<script>alert(1)</script>",
                AuthProvider.GOOGLE, "http://x/admin");

        assertThat(email.html()).doesNotContain("<script>").contains("&lt;script&gt;");
    }
}
