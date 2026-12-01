import { apiGet, apiMutate } from "@/lib/api-client";
import type { FormCollector, FormRouting, FormStructure, KoboFormOption, ProjectForm, ProjectForms } from "@/types/forms";

/** Data collection forms (backend corev2 ProjectFormController). */
export const formsApi = {
  /** The caller's forms per project (the Forms page). */
  myForms: () => apiGet<ProjectForms[]>("/v2/forms"),
  myForm: (formId: string) => apiGet<ProjectForm>(`/v2/forms/${formId}`),

  /** FormBuilder forms the caller can edit (to link). */
  editableForms: () => apiGet<KoboFormOption[]>("/v2/kobo/forms"),
  structure: (assetUid: string) => apiGet<FormStructure>(`/v2/kobo/forms/${assetUid}/structure`),

  projectForms: (projectId: string) => apiGet<ProjectForm[]>(`/v2/projects/${projectId}/forms`),
  link: (projectId: string, assetUid: string) =>
    apiMutate<ProjectForm>("POST", `/v2/projects/${projectId}/forms`, { assetUid }),
  unlink: (projectId: string, formId: string) => apiMutate<void>("DELETE", `/v2/projects/${projectId}/forms/${formId}`),

  routing: (projectId: string, formId: string, routing: FormRouting | { field: ""; values: [] }) =>
    apiMutate<ProjectForm>("PUT", `/v2/projects/${projectId}/forms/${formId}/routing`, routing),

  collectors: (projectId: string, formId: string) =>
    apiGet<FormCollector[]>(`/v2/projects/${projectId}/forms/${formId}/collectors`),
  setCollectors: (projectId: string, formId: string, userIds: string[]) =>
    apiMutate<FormCollector[]>("PUT", `/v2/projects/${projectId}/forms/${formId}/collectors`, { userIds }),
  rotate: (projectId: string, formId: string, collectorId: string) =>
    apiMutate<FormCollector>("POST", `/v2/projects/${projectId}/forms/${formId}/collectors/${collectorId}/rotate`),
};
