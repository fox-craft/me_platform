package com.foxcraft.meapi.messaging;

import org.junit.jupiter.api.Test;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

class EmailTemplatesTest {

    @Test
    void accessGrantedCarriesRoleAndEntity() {
        EmailTemplates.Email email = EmailTemplates.accessGranted("Amaka", "amaka@iita.org", List.of("Program Leader"),
                "Partner Org", "http://localhost:3000/login");

        assertThat(email.html()).contains("Program Leader", "Partner Org", "amaka@iita.org",
                "http://localhost:3000/login", "Amilen");
    }

    @Test
    void userValuesAreEscaped() {
        EmailTemplates.Email email = EmailTemplates.accessRequest("x@y.org", "<script>alert(1)</script>",
                "Google", "http://x/admin");

        assertThat(email.html()).doesNotContain("<script>").contains("&lt;script&gt;");
    }
}
