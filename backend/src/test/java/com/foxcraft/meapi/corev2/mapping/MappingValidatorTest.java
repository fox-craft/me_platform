package com.foxcraft.meapi.corev2.mapping;

import org.junit.jupiter.api.Test;
import tools.jackson.databind.ObjectMapper;

import java.util.Map;

import static org.assertj.core.api.Assertions.assertThatCode;
import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

/** The same rules as kobo_pipeline/tests/test_engine.py#test_invalid_mappings_are_refused. */
class MappingValidatorTest {

    private static final String VALID = """
            {"schemaVersion": 2,
             "unit": {"level": "repeat", "path": "evt/evt_participants"},
             "filters": {"all": [{"field": "evt/evt_project", "op": "eq", "value": "aid_i_moz"},
                                 {"any": [{"field": "a", "op": "filled"}, {"field": "b", "op": "between", "value": [1, 2]}]}]},
             "measure": {"type": "distinct_count", "scope": "year", "onMissing": "exclude",
                         "identity": [{"fields": [{"field": "evt/evt_participants/rsp_program_id", "clean": "id_or_phone"}]}]},
             "period": {"date": "evt/evt_start", "grain": "quarter"},
             "geography": {"country": "evt/evt_loc/evt_country", "defaultCountry": "Nigeria",
                           "labels": {"admin1": {"kaduna": "Kaduna"}}},
             "dimensions": [{"name": "sex", "field": "evt/evt_participants/rsp_sex", "type": "person"},
                            {"name": "age_group", "fields": ["x"], "bands": [{"min": 15, "max": 35, "label": "youth"}]}],
             "combinations": [["sex"], ["sex", "age_group"]]}
            """;

    @SuppressWarnings("unchecked")
    private static Map<String, Object> mapping(String json) {
        return new ObjectMapper().readValue(json, Map.class);
    }

    private static void refused(String from, String to, String message) {
        assertThat(VALID).contains(from);
        assertThatThrownBy(() -> MappingValidator.validate(mapping(VALID.replace(from, to))))
                .isInstanceOf(MappingValidator.InvalidMappingException.class)
                .hasMessageContaining(message);
    }

    @Test
    void aCompleteMappingIsAccepted() {
        assertThatCode(() -> MappingValidator.validate(mapping(VALID))).doesNotThrowAnyException();
    }

    @Test
    void invalidMappingsAreRefused() {
        refused("\"schemaVersion\": 2", "\"schemaVersion\": 1", "schemaVersion");
        refused(", \"path\": \"evt/evt_participants\"}", "}", "unit.path");
        refused("\"scope\": \"year\", ", "", "scope");
        refused("\"identity\":", "\"ignored\":", "identity");
        refused("\"op\": \"filled\"", "\"op\": \"like\"", "op");
        refused("\"value\": [1, 2]", "\"value\": [1]", "between");
        refused("\"name\": \"sex\"", "\"name\": \"Sex Group\"", "lower case");
        refused("[\"sex\", \"age_group\"]", "[\"height\"]", "defined dimensions");
        refused("\"min\": 15", "\"min\": 50", "min is above");
        refused("\"admin1\": {\"kaduna\": \"Kaduna\"}", "\"admin2\": {\"kaduna\": \"Kaduna\"}",
                "not country, admin1 or region");
        refused("{\"kaduna\": \"Kaduna\"}", "{\"kaduna\": 7}", "must be text");
    }

    @Test
    void aParentValueCannotBeSummedPerRepeatEntry() {
        refused("\"type\": \"distinct_count\"",
                "\"type\": \"sum\", \"field\": \"evt/evt_part/evt_attendance_n\"", "repeated for every entry");
    }

    @Test
    void aLatestValueKpiNeedsOneRowPerDistinctWindow() {
        assertThatThrownBy(() -> MappingValidator.validateForLatest(mapping(VALID))) // per year, quarterly rows
                .hasMessageContaining("latest period only");
        assertThatCode(() -> MappingValidator.validateForLatest(
                mapping(VALID.replace("\"grain\": \"quarter\"", "\"grain\": \"year\""))))
                .doesNotThrowAnyException();
    }

    @Test
    void sourcesWithOtherQuestionPathsShareASignatureButOtherRulesDoNot() {
        String signature = MappingValidator.signature(mapping(VALID));
        assertThat(MappingValidator.signature(mapping(VALID.replace("evt/evt_participants", "people"))))
                .isEqualTo(signature);
        assertThat(MappingValidator.signature(mapping(VALID.replace("\"scope\": \"year\"", "\"scope\": \"project\""))))
                .isNotEqualTo(signature);
    }
}
