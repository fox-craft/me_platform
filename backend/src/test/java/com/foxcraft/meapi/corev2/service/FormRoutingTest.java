package com.foxcraft.meapi.corev2.service;

import com.foxcraft.meapi.corev2.dto.request.FormRoutingRequest;
import org.junit.jupiter.api.Test;

import java.util.Arrays;
import java.util.List;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class FormRoutingTest {

    @Test
    void aRuleIsTrimmedAndDeduplicated() {
        assertThat(ProjectFormService.routing(new FormRoutingRequest(" evt/evt_project ",
                Arrays.asList("aid_i_moz", " aid_i_moz", "", null))))
                .isEqualTo(Map.of("field", "evt/evt_project", "values", List.of("aid_i_moz")));
    }

    @Test
    void emptyClearsTheRule() {
        assertThat(ProjectFormService.routing(new FormRoutingRequest("", List.of()))).isNull();
        assertThat(ProjectFormService.routing(new FormRoutingRequest(null, null))).isNull();
    }

    @Test
    void halfARuleIsRefused() {
        assertThatThrownBy(() -> ProjectFormService.routing(new FormRoutingRequest("evt/evt_project", List.of())))
                .hasMessageContaining("both");
        assertThatThrownBy(() -> ProjectFormService.routing(new FormRoutingRequest(null, List.of("x"))))
                .hasMessageContaining("both");
    }
}
