package com.foxcraft.meapi.corev2.service;

import com.foxcraft.meapi.corev2.dto.request.FormRoutingRequest;
import com.foxcraft.meapi.auth.access.AccessService;
import com.foxcraft.meapi.auth.access.EffectiveAccess;
import com.foxcraft.meapi.auth.access.PermissionMatcher;
import com.foxcraft.meapi.auth.domain.User;
import com.foxcraft.meapi.auth.domain.UserPrincipal;
import com.foxcraft.meapi.auth.provisioning.ProvisioningAction;
import com.foxcraft.meapi.auth.provisioning.ProvisioningService;
import com.foxcraft.meapi.auth.provisioning.ProvisioningTarget;
import com.foxcraft.meapi.auth.repository.UserRepository;
import com.foxcraft.meapi.auth.service.CurrentUserService;
import com.foxcraft.meapi.corev2.dto.request.FormCollectorsRequest;
import com.foxcraft.meapi.corev2.dto.request.LinkFormRequest;
import com.foxcraft.meapi.corev2.dto.response.FormCollectorResponse;
import com.foxcraft.meapi.corev2.dto.response.KoboFormOption;
import com.foxcraft.meapi.corev2.dto.response.MinimalRef;
import com.foxcraft.meapi.corev2.dto.response.MinimalUser;
import com.foxcraft.meapi.corev2.dto.response.ProjectFormResponse;
import com.foxcraft.meapi.corev2.dto.response.ProjectFormsResponse;
import com.foxcraft.meapi.corev2.model.CollectorStatus;
import com.foxcraft.meapi.messaging.AccountEmails;
import com.foxcraft.meapi.corev2.model.FormCollector;
import com.foxcraft.meapi.corev2.model.Project;
import com.foxcraft.meapi.corev2.model.ProjectForm;
import com.foxcraft.meapi.corev2.repository.FormCollectorRepository;
import com.foxcraft.meapi.corev2.repository.ProjectFormRepository;
import com.foxcraft.meapi.corev2.repository.ProjectKpiRepository;
import com.foxcraft.meapi.kobo.KoboClient;
import com.foxcraft.meapi.kobo.KoboException;
import com.foxcraft.meapi.kobo.KoboForms;
import com.foxcraft.meapi.kobo.KoboProperties;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.UUID;
import java.util.function.Function;
import java.util.stream.Collectors;

/**
 * Data collection forms: FormBuilder (KoboToolbox KPI) surveys linked to projects, their
 * structure (for mapping indicators to survey blocks and questions), and the users assigned to
 * fill them in as data collectors. A form's creator links it from the forms they can edit in
 * KPI; who sees a form follows project access (forms:view), plus the forms a user is assigned
 * to collect with. Collectors are created in KPI by the provisioning worker (KOBO target).
 */
@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class ProjectFormService {
    private final ProjectFormRepository forms;
    private final FormCollectorRepository collectors;
    private final AccountEmails emails;
    private final ProjectKpiRepository projectKpis;
    private final ProjectService projectService;
    private final UserRepository users;
    private final AccessService access;
    private final CurrentUserService currentUser;
    private final ProvisioningService provisioning;
    private final KoboClient kobo;
    private final KoboProperties koboProperties;

    // ---------------------------------------------------------------- the FormBuilder

    /** The FormBuilder forms the caller can edit, with the visible projects each is linked to. */
    public List<KoboFormOption> editableForms() {
        KoboForms.FormList list = kpi(() -> kobo.forms(caller().getEmail()));
        Map<String, List<MinimalRef>> linked = new LinkedHashMap<>();
        forms.findAllWithProject().stream()
                .filter(f -> access.scope().canSeeProject(f.getProject().getId()))
                .forEach(f -> linked.computeIfAbsent(f.getAssetUid(), k -> new ArrayList<>()).add(ref(f.getProject())));
        return list.forms().stream().map(f -> new KoboFormOption(f.uid(), f.name(), f.owner(), f.deploymentStatus(),
                f.dateModified(), f.submissionCount(), f.formbuilderUrl(), linked.getOrDefault(f.uid(), List.of())))
                .toList();
    }

    /**
     * A form's groups and questions, to map a ProjectKpi to a block, value question,
     * disaggregators and filters. Only forms linked to a project the caller sees, or that they
     * can edit in the FormBuilder.
     */
    public KoboForms.Structure structure(String assetUid) {
        boolean linkedToVisible = forms.findAllWithProject().stream().anyMatch(
                f -> f.getAssetUid().equals(assetUid) && access.scope().canSeeProject(f.getProject().getId()));
        if (!linkedToVisible && kpi(() -> kobo.forms(caller().getEmail())).forms().stream()
                .noneMatch(f -> f.uid().equals(assetUid))) {
            throw new AccessDeniedException("This form is not linked to a project you can access");
        }
        return kpi(() -> kobo.form(assetUid));
    }

    // ---------------------------------------------------------------- a project's forms

    public List<ProjectFormResponse> projectForms(UUID projectId) {
        access.requireProject(projectId);
        UUID me = caller().getId();
        return forms.findByProjectId(projectId).stream().map(f -> toResponse(f, me)).toList();
    }

    /** Links one of the caller's FormBuilder forms to the project. */
    @Transactional
    public ProjectFormResponse link(UUID projectId, LinkFormRequest request) {
        access.requireProject(projectId);
        Project project = projectService.find(projectId);
        if (forms.existsByProjectIdAndAssetUid(projectId, request.assetUid())) {
            throw CoreV2Errors.conflict("This form is already linked to " + project.getName());
        }
        KoboForms.Form form = kpi(() -> kobo.forms(caller().getEmail())).forms().stream()
                .filter(f -> f.uid().equals(request.assetUid())).findFirst()
                .orElseThrow(() -> CoreV2Errors.badRequest(
                        "You can only link forms you can edit in the FormBuilder; open it there first"));
        ProjectForm entity = new ProjectForm();
        entity.setProject(project);
        entity.setAssetUid(form.uid());
        entity.setName(form.name());
        entity.setOwner(form.owner());
        return toResponse(forms.saveAndFlush(entity), caller().getId());
    }

    /**
     * Unlinks a form: refused while indicators map its blocks; its data collectors are removed
     * from KPI first (so their links stop working), which needs the FormBuilder up.
     */
    @Transactional
    public void unlink(UUID projectId, UUID formId) {
        access.requireProject(projectId);
        ProjectForm form = find(projectId, formId);
        long mapped = projectKpis.countByProjectIdAndAssetUid(projectId, form.getAssetUid());
        if (mapped > 0) {
            throw CoreV2Errors.conflict("Unmap the form from this project's " + mapped
                    + " indicator(s) before unlinking it");
        }
        List<FormCollector> assigned = collectors.findByFormId(formId);
        for (FormCollector collector : assigned) {
            if (collector.getKpiCollectorUid() != null) {
                kpi(() -> {
                    kobo.deleteCollector(collector.getKpiCollectorUid());
                    return null;
                });
            }
        }
        collectors.deleteAll(assigned);
        forms.delete(form);
    }

    /**
     * Sets which of a shared form's submissions are the project's (see ProjectForm.routing). It
     * applies from the pipeline's next dump; earlier dumps keep what they hold.
     */
    @Transactional
    public ProjectFormResponse setRouting(UUID projectId, UUID formId, FormRoutingRequest request) {
        access.requireProject(projectId);
        ProjectForm form = find(projectId, formId);
        form.setRouting(routing(request));
        return toResponse(forms.save(form), caller().getId());
    }

    static Map<String, Object> routing(FormRoutingRequest request) {
        String field = request.field() == null ? "" : request.field().strip();
        List<String> values = request.values() == null ? List.of() : request.values().stream()
                .filter(v -> v != null && !v.isBlank()).map(String::strip).distinct().toList();
        if (field.isEmpty() && values.isEmpty()) {
            return null;
        }
        if (field.isEmpty() || values.isEmpty()) {
            throw CoreV2Errors.badRequest("A routing rule needs both the question and the answers meaning this project");
        }
        return Map.of("field", field, "values", values);
    }

    // ---------------------------------------------------------------- data collectors

    public List<FormCollectorResponse> collectors(UUID projectId, UUID formId) {
        access.requireProject(projectId);
        find(projectId, formId);
        return collectors.findByFormId(formId).stream()
                .filter(c -> c.getStatus() != CollectorStatus.REVOKING)
                .map(ProjectFormService::toResponse).toList();
    }

    /**
     * Replaces the form's data collectors. Each new one must be in the caller's tenants and
     * have forms:collect (e.g. the Enumerator role); KPI gets the change from the
     * provisioning worker, which creates their personal links or revokes them.
     */
    @Transactional
    public List<FormCollectorResponse> setCollectors(UUID projectId, UUID formId, FormCollectorsRequest request) {
        access.requireProject(projectId);
        ProjectForm form = find(projectId, formId);
        Set<UUID> desired = new HashSet<>(request.userIds());
        Map<UUID, FormCollector> current = collectors.findByFormId(formId).stream()
                .collect(Collectors.toMap(c -> c.getUser().getId(), Function.identity()));
        Set<UUID> changed = new HashSet<>();

        for (UUID userId : desired) {
            FormCollector existing = current.get(userId);
            if (existing != null) {
                if (existing.getStatus() == CollectorStatus.REVOKING) {
                    existing.setStatus(CollectorStatus.PENDING);
                    changed.add(userId);
                }
                continue;
            }
            User user = users.findById(userId).orElseThrow(() -> CoreV2Errors.notFound("User", userId));
            access.requireTenant(user.getEntity() == null ? null : user.getEntity().getId());
            if (!PermissionMatcher.has(EffectiveAccess.permissions(user), "forms:collect")) {
                throw CoreV2Errors.badRequest(user.getEmail()
                        + " can't collect data: give them the Enumerator role (or the forms:collect permission) first");
            }
            FormCollector collector = new FormCollector();
            collector.setForm(form);
            collector.setUser(user);
            collectors.save(collector);
            changed.add(userId);
        }
        for (FormCollector collector : current.values()) {
            if (!desired.contains(collector.getUser().getId()) && collector.getStatus() != CollectorStatus.REVOKING) {
                collector.setStatus(CollectorStatus.REVOKING);
                changed.add(collector.getUser().getId());
            }
        }
        collectors.flush();
        changed.forEach(userId -> provisioning.enqueue(userId, ProvisioningAction.SYNC, ProvisioningTarget.KOBO));
        return collectors(projectId, formId);
    }

    /** New token for a collector (e.g. their link was shared): the old links stop working. */
    @Transactional
    public FormCollectorResponse rotate(UUID projectId, UUID formId, UUID collectorId) {
        access.requireProject(projectId);
        find(projectId, formId);
        FormCollector collector = collectors.findById(collectorId)
                .filter(c -> c.getForm().getId().equals(formId))
                .orElseThrow(() -> CoreV2Errors.notFound("Data collector", collectorId));
        if (collector.getKpiCollectorUid() == null) {
            throw CoreV2Errors.conflict("This data collector's link isn't ready yet");
        }
        KoboForms.Collector rotated = kpi(() -> kobo.rotateCollector(collector.getKpiCollectorUid()));
        collector.setEnketoUrl(rotated.enketoUrl());
        collector.setCollectUrl(rotated.collectUrl());
        emails.collectorLink(collector);                    // the old link stopped working: send the new one
        return toResponse(collectors.save(collector));
    }

    /** Emails the collector their current link again (e.g. they lost the first email). */
    @Transactional
    public FormCollectorResponse sendLink(UUID projectId, UUID formId, UUID collectorId) {
        access.requireProject(projectId);
        find(projectId, formId);
        FormCollector collector = collectors.findById(collectorId)
                .filter(c -> c.getForm().getId().equals(formId))
                .orElseThrow(() -> CoreV2Errors.notFound("Data collector", collectorId));
        if (collector.getStatus() != CollectorStatus.ACTIVE || collector.getEnketoUrl() == null) {
            throw CoreV2Errors.conflict("This data collector's link isn't ready yet");
        }
        emails.collectorLink(collector);
        return toResponse(collectors.save(collector));
    }

    // ---------------------------------------------------------------- the caller's forms

    /**
     * The Forms page: per project, the forms the caller sees. With forms:view, all forms of the
     * projects they can access; besides, every form they are assigned to collect with, with
     * their personal link.
     */
    public List<ProjectFormsResponse> myForms() {
        UUID me = caller().getId();
        Set<UUID> mine = collectors.findByUserId(me).stream()
                .filter(c -> c.getStatus() != CollectorStatus.REVOKING)
                .map(c -> c.getForm().getId()).collect(Collectors.toSet());
        boolean viewer = access.has("forms:view");
        Map<UUID, ProjectFormsResponse> byProject = new LinkedHashMap<>();
        for (ProjectForm form : forms.findAllWithProject()) {
            boolean visible = viewer && access.scope().canSeeProject(form.getProject().getId());
            if (!visible && !mine.contains(form.getId())) {
                continue;
            }
            byProject.computeIfAbsent(form.getProject().getId(),
                    id -> new ProjectFormsResponse(ref(form.getProject()), new ArrayList<>()))
                    .forms().add(toResponse(form, me));
        }
        return List.copyOf(byProject.values());
    }

    /** One form as the caller sees it (with their link): e.g. the page that embeds Enketo. */
    public ProjectFormResponse myForm(UUID formId) {
        ProjectForm form = forms.findById(formId).orElseThrow(() -> CoreV2Errors.notFound("Form", formId));
        UUID me = caller().getId();
        boolean assigned = collectors.findByFormId(formId).stream()
                .anyMatch(c -> c.getUser().getId().equals(me) && c.getStatus() != CollectorStatus.REVOKING);
        if (!assigned && !(access.has("forms:view") && access.scope().canSeeProject(form.getProject().getId()))) {
            throw new AccessDeniedException("You don't have access to this form");
        }
        return toResponse(form, me);
    }

    // ---------------------------------------------------------------- helpers

    private ProjectFormResponse toResponse(ProjectForm form, UUID me) {
        List<FormCollector> assigned = collectors.findByFormId(form.getId()).stream()
                .filter(c -> c.getStatus() != CollectorStatus.REVOKING).toList();
        ProjectFormResponse.MyCollector mine = assigned.stream().filter(c -> c.getUser().getId().equals(me))
                .findFirst().map(c -> new ProjectFormResponse.MyCollector(c.getId(), c.getStatus(), c.getEnketoUrl(),
                        c.getCollectUrl()))
                .orElse(null);
        return new ProjectFormResponse(form.getId(), ref(form.getProject()), form.getAssetUid(), form.getName(),
                form.getOwner(), formbuilderUrl(form.getAssetUid()), koboLink(form.getAssetUid(), "data"),
                projectKpis.countByProjectIdAndAssetUid(form.getProject().getId(), form.getAssetUid()),
                assigned.size(), mine, form.getRouting());
    }

    private static FormCollectorResponse toResponse(FormCollector c) {
        User u = c.getUser();
        String name = (Objects.toString(u.getFirstName(), "") + " "
                + ("-".equals(u.getLastName()) ? "" : Objects.toString(u.getLastName(), ""))).trim();
        return new FormCollectorResponse(c.getId(), new MinimalUser(u.getId(), name.isEmpty() ? u.getEmail() : name),
                u.getEmail(), c.getStatus(), c.getLastError());
    }

    private String formbuilderUrl(String assetUid) {
        return koboLink(assetUid, "summary");
    }

    /** A tab of the form in the FormBuilder ("summary", "data", …); null when KoboToolbox isn't connected. */
    private String koboLink(String assetUid, String tab) {
        return koboProperties.enabled() ? koboProperties.baseUrl() + "/#/forms/" + assetUid + "/" + tab : null;
    }

    private static MinimalRef ref(Project p) {
        return new MinimalRef(p.getId(), p.getCode(), p.getName());
    }

    private ProjectForm find(UUID projectId, UUID formId) {
        return forms.findByIdAndProjectId(formId, projectId).orElseThrow(() -> CoreV2Errors.notFound("Form", formId));
    }

    private UserPrincipal caller() {
        UserPrincipal principal = currentUser.getUserPrincipal();
        if (principal == null) {
            throw new AccessDeniedException("Not signed in");
        }
        return principal;
    }

    /** A FormBuilder call; its failures become 502/503 for the client. */
    private static <T> T kpi(java.util.function.Supplier<T> call) {
        try {
            return call.get();
        } catch (KoboException e) {
            HttpStatus status = e.status() == 0 ? HttpStatus.SERVICE_UNAVAILABLE : HttpStatus.BAD_GATEWAY;
            throw new ResponseStatusException(status, e.getMessage(), e);
        }
    }
}
