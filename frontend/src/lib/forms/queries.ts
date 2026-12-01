"use client";

import { useQuery } from "@tanstack/react-query";
import { formsApi } from "./api";
import { qk } from "@/lib/query/keys";
import { useApiMutation } from "@/lib/query/mutation";
import type { FormCollector, FormRouting, ProjectForm } from "@/types/forms";

/** The caller's forms per project; refreshes while a personal link is being prepared. */
export function useMyForms() {
  return useQuery({
    queryKey: qk.forms.mine(),
    queryFn: formsApi.myForms,
    refetchInterval: (query) =>
      (query.state.data ?? []).some((p) => p.forms.some((f) => f.myCollector?.status === "PENDING")) ? 5000 : false,
  });
}

export function useMyForm(formId: string) {
  return useQuery({
    queryKey: qk.forms.myForm(formId),
    queryFn: () => formsApi.myForm(formId),
    refetchInterval: (query) => (query.state.data?.myCollector?.status === "PENDING" ? 5000 : false),
  });
}

export function useProjectForms(projectId: string, opts: { enabled?: boolean } = {}) {
  return useQuery({
    queryKey: qk.forms.byProject(projectId),
    queryFn: () => formsApi.projectForms(projectId),
    ...opts,
  });
}

/** The FormBuilder forms the caller can edit (for linking); only fetched when asked for. */
export function useEditableForms(enabled: boolean) {
  return useQuery({ queryKey: qk.forms.editable(), queryFn: formsApi.editableForms, enabled, staleTime: 0 });
}

/** A form's groups and questions, for mapping an indicator. */
export function useFormStructure(assetUid: string | null | undefined) {
  return useQuery({
    queryKey: qk.forms.structure(assetUid ?? ""),
    queryFn: () => formsApi.structure(assetUid!),
    enabled: !!assetUid,
    staleTime: 60_000,
    retry: false,
  });
}

export function useLinkForm(projectId: string) {
  return useApiMutation({
    mutationFn: (assetUid: string) => formsApi.link(projectId, assetUid),
    invalidate: [qk.forms.all],
    success: (form: ProjectForm) => `Linked ${form.name}`,
    silentError: true,
  });
}

export function useFormRouting(projectId: string) {
  return useApiMutation({
    mutationFn: ({ formId, routing }: { formId: string; routing: FormRouting | null }) =>
      formsApi.routing(projectId, formId, routing ?? { field: "", values: [] }),
    invalidate: [qk.forms.all],
    success: () => "Routing saved; it applies from the next pipeline run",
    silentError: true,
  });
}

export function useUnlinkForm(projectId: string) {
  return useApiMutation({
    mutationFn: (form: ProjectForm) => formsApi.unlink(projectId, form.id),
    invalidate: [qk.forms.all],
    success: (_: void, form: ProjectForm) => `Unlinked ${form.name}`,
  });
}

/** The form's data collectors; refreshes while links are being prepared or removed. */
export function useFormCollectors(projectId: string, formId: string) {
  return useQuery({
    queryKey: qk.forms.collectors(formId),
    queryFn: () => formsApi.collectors(projectId, formId),
    refetchInterval: (query) =>
      (query.state.data ?? []).some((c) => c.status === "PENDING" || c.status === "REVOKING") ? 3000 : false,
  });
}

export function useSetCollectors(projectId: string, formId: string) {
  return useApiMutation({
    mutationFn: (userIds: string[]) => formsApi.setCollectors(projectId, formId, userIds),
    invalidate: [qk.forms.all],
    success: "Data collectors saved; their links are being prepared",
    silentError: true,
  });
}

export function useRotateCollector(projectId: string, formId: string) {
  return useApiMutation({
    mutationFn: (collector: FormCollector) => formsApi.rotate(projectId, formId, collector.id),
    invalidate: [qk.forms.all],
    success: (_: FormCollector, c: FormCollector) => `New link for ${c.user.name}; the old one no longer works`,
  });
}
