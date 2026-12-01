package com.foxcraft.meapi.corev2.api;

import com.foxcraft.meapi.corev2.dto.request.FormRoutingRequest;
import com.foxcraft.meapi.corev2.dto.request.FormCollectorsRequest;
import com.foxcraft.meapi.corev2.dto.request.LinkFormRequest;
import com.foxcraft.meapi.corev2.dto.response.FormCollectorResponse;
import com.foxcraft.meapi.corev2.dto.response.KoboFormOption;
import com.foxcraft.meapi.corev2.dto.response.ProjectFormResponse;
import com.foxcraft.meapi.corev2.dto.response.ProjectFormsResponse;
import com.foxcraft.meapi.corev2.service.ProjectFormService;
import com.foxcraft.meapi.kobo.KoboForms;
import io.swagger.v3.oas.annotations.Operation;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.UUID;

/** Data collection forms: FormBuilder (KoboToolbox) forms linked to projects, and their data collectors. */
@RestController
@RequiredArgsConstructor
public class ProjectFormController {
    private final ProjectFormService service;

    @GetMapping("/v2/forms")
    @Operation(summary = "The caller's forms per project: those of projects they access (forms:view) and those they collect with")
    @PreAuthorize("@access.hasAny('forms:view', 'forms:collect')")
    public List<ProjectFormsResponse> myForms() {
        return service.myForms();
    }

    @GetMapping("/v2/forms/{formId}")
    @Operation(summary = "One form with the caller's own data collector link")
    @PreAuthorize("@access.hasAny('forms:view', 'forms:collect')")
    public ProjectFormResponse myForm(@PathVariable UUID formId) {
        return service.myForm(formId);
    }

    @GetMapping("/v2/kobo/forms")
    @Operation(summary = "The FormBuilder forms the caller can edit, offered for linking to a project")
    @PreAuthorize("@access.has('forms:link')")
    public List<KoboFormOption> editableForms() {
        return service.editableForms();
    }

    @GetMapping("/v2/kobo/forms/{assetUid}/structure")
    @Operation(summary = "A form's groups (blocks) and questions, for mapping indicators")
    @PreAuthorize("@access.hasAny('forms:link', 'mappings:view')")
    public KoboForms.Structure structure(@PathVariable String assetUid) {
        return service.structure(assetUid);
    }

    @GetMapping("/v2/projects/{projectId}/forms")
    @PreAuthorize("@access.hasAny('forms:view', 'forms:link', 'mappings:view')")
    public List<ProjectFormResponse> projectForms(@PathVariable UUID projectId) {
        return service.projectForms(projectId);
    }

    @PostMapping("/v2/projects/{projectId}/forms")
    @ResponseStatus(HttpStatus.CREATED)
    @Operation(summary = "Link one of the caller's FormBuilder forms to the project")
    @PreAuthorize("@access.has('forms:link')")
    public ProjectFormResponse link(@PathVariable UUID projectId, @Valid @RequestBody LinkFormRequest request) {
        return service.link(projectId, request);
    }

    @PutMapping("/v2/projects/{projectId}/forms/{formId}/routing")
    @Operation(summary = "Which of a shared form's submissions are the project's; empty: all of them")
    @PreAuthorize("@access.has('forms:link')")
    public ProjectFormResponse routing(@PathVariable UUID projectId, @PathVariable UUID formId,
            @RequestBody FormRoutingRequest request) {
        return service.setRouting(projectId, formId, request);
    }

    @DeleteMapping("/v2/projects/{projectId}/forms/{formId}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    @Operation(summary = "Unlink a form (not while indicators map it); revokes its data collectors' links")
    @PreAuthorize("@access.has('forms:link')")
    public void unlink(@PathVariable UUID projectId, @PathVariable UUID formId) {
        service.unlink(projectId, formId);
    }

    @GetMapping("/v2/projects/{projectId}/forms/{formId}/collectors")
    @PreAuthorize("@access.has('forms:link')")
    public List<FormCollectorResponse> collectors(@PathVariable UUID projectId, @PathVariable UUID formId) {
        return service.collectors(projectId, formId);
    }

    @PutMapping("/v2/projects/{projectId}/forms/{formId}/collectors")
    @Operation(summary = "Replace the form's data collectors (users with forms:collect); their links follow in KoboToolbox")
    @PreAuthorize("@access.has('forms:link')")
    public List<FormCollectorResponse> setCollectors(@PathVariable UUID projectId, @PathVariable UUID formId,
            @Valid @RequestBody FormCollectorsRequest request) {
        return service.setCollectors(projectId, formId, request);
    }

    @PostMapping("/v2/projects/{projectId}/forms/{formId}/collectors/{collectorId}/rotate")
    @Operation(summary = "New link for a data collector; the old one stops working")
    @PreAuthorize("@access.has('forms:link')")
    public FormCollectorResponse rotate(@PathVariable UUID projectId, @PathVariable UUID formId,
            @PathVariable UUID collectorId) {
        return service.rotate(projectId, formId, collectorId);
    }

    @PostMapping("/v2/projects/{projectId}/forms/{formId}/collectors/{collectorId}/send-link")
    @Operation(summary = "Email the data collector their personal link again")
    @PreAuthorize("@access.has('forms:link')")
    public FormCollectorResponse sendLink(@PathVariable UUID projectId, @PathVariable UUID formId,
            @PathVariable UUID collectorId) {
        return service.sendLink(projectId, formId, collectorId);
    }
}
