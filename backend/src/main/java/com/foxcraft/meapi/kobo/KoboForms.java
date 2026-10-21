package com.foxcraft.meapi.kobo;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import com.fasterxml.jackson.annotation.JsonProperty;

import java.util.List;

/** What KPI's private API returns (kobo/iita_kpi/api.py), in the API's own shape. */
public final class KoboForms {
    private KoboForms() {
    }

    /** A survey form in KPI. */
    @JsonIgnoreProperties(ignoreUnknown = true)
    public record Form(
            String uid,
            String name,
            String owner,
            @JsonProperty("deployment_status") String deploymentStatus,
            @JsonProperty("date_modified") String dateModified,
            @JsonProperty("date_deployed") String dateDeployed,
            @JsonProperty("submission_count") Integer submissionCount,
            @JsonProperty("formbuilder_url") String formbuilderUrl) {
    }

    /** The forms a user can edit in KPI; kpiUser is false until they first open the FormBuilder. */
    @JsonIgnoreProperties(ignoreUnknown = true)
    public record FormList(@JsonProperty("kpi_user") boolean kpiUser, List<Form> forms) {
    }

    /** A survey group or repeat: a ProjectKpi's block is one of these (by name). */
    @JsonIgnoreProperties(ignoreUnknown = true)
    public record Group(String name, String path, String label, boolean repeat, List<String> parents) {
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    public record Choice(String name, String label) {
    }

    /** A question; path is how it appears in submissions, groups its enclosing groups (innermost last). */
    @JsonIgnoreProperties(ignoreUnknown = true)
    public record Question(String name, String path, String type, String label, List<String> groups,
            List<Choice> choices) {
    }

    /** A form with its structure, from its deployed version (else its draft). */
    @JsonIgnoreProperties(ignoreUnknown = true)
    public record Structure(
            String uid,
            String name,
            String owner,
            @JsonProperty("deployment_status") String deploymentStatus,
            @JsonProperty("submission_count") Integer submissionCount,
            @JsonProperty("formbuilder_url") String formbuilderUrl,
            List<Group> groups,
            List<Question> questions) {
    }

    /** A KPI data collector: its token is in both links; it can only submit to its form. */
    @JsonIgnoreProperties(ignoreUnknown = true)
    public record Collector(
            String uid,
            String name,
            @JsonProperty("asset_uid") String assetUid,
            @JsonProperty("collect_url") String collectUrl,
            @JsonProperty("enketo_url") String enketoUrl) {
    }

    /**
     * What a platform user may do in KPI (PUT /iita-api/users/): sign in (active), see every form
     * (allForms: a KPI superuser) or only formUids, the forms of the projects in their data
     * scope. managedUids are all the forms linked to projects: those not in formUids are
     * taken away from the user, other forms are left to KPI's own sharing.
     */
    public record UserAccess(
            String email,
            @JsonProperty("first_name") String firstName,
            @JsonProperty("last_name") String lastName,
            boolean active,
            @JsonProperty("all_forms") boolean allForms,
            boolean staff,
            @JsonProperty("form_uids") java.util.List<String> formUids,
            @JsonProperty("managed_uids") java.util.List<String> managedUids) {
    }
}
