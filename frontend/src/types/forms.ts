// Data collection forms: FormBuilder (KoboToolbox KPI) surveys linked to projects, mirroring
// the backend's corev2 ProjectForm DTOs and kobo/KoboForms.

import type { MinimalUser, Ref } from "./framework";

export type CollectorStatus = "PENDING" | "ACTIVE" | "REVOKING" | "FAILED";

/** The caller's personal data collector links for a form (status ACTIVE once ready). */
export interface MyCollector {
  id: string;
  status: CollectorStatus;
  enketoUrl?: string | null;
  collectUrl?: string | null;
}

export interface ProjectForm {
  id: string;
  project: Ref;
  assetUid: string;
  name: string;
  owner?: string | null;
  /** The form in the FormBuilder (KPI); null when KoboToolbox isn't connected. */
  formbuilderUrl?: string | null;
  /** The form's Data tab (its submissions) in the FormBuilder. */
  dataUrl?: string | null;
  indicatorCount: number;
  collectorCount: number;
  myCollector?: MyCollector | null;
  /** Which of a shared form's submissions are this project's; null: all of them. */
  routing?: FormRouting | null;
}

export interface FormRouting {
  field: string;
  values: string[];
}

/** A project and the forms the caller sees in it (the Forms page). */
export interface ProjectForms {
  project: Ref;
  forms: ProjectForm[];
}

export interface FormCollector {
  id: string;
  user: MinimalUser;
  email: string;
  status: CollectorStatus;
  lastError?: string | null;
}

/** A FormBuilder form the caller can edit, offered for linking. */
export interface KoboFormOption {
  uid: string;
  name: string;
  owner?: string | null;
  deploymentStatus: "deployed" | "draft" | "archived" | string;
  dateModified?: string | null;
  submissionCount?: number | null;
  formbuilderUrl?: string | null;
  linkedProjects: Ref[];
}

/** A survey group or repeat: an indicator's block. */
export interface FormGroup {
  name: string;
  path: string;
  label?: string | null;
  repeat: boolean;
  parents: string[];
}

export interface FormQuestion {
  name: string;
  /** As in submissions: group/subgroup/question. */
  path: string;
  type: string;
  label?: string | null;
  /** Enclosing group names, innermost last. */
  groups: string[];
  choices: { name: string; label?: string | null }[];
}

export interface FormStructure {
  uid: string;
  name: string;
  owner?: string | null;
  deploymentStatus: string;
  submissionCount?: number | null;
  formbuilderUrl?: string | null;
  groups: FormGroup[];
  questions: FormQuestion[];
}

export const COLLECTOR_STATUS_LABELS: Record<CollectorStatus, string> = {
  PENDING: "Preparing link",
  ACTIVE: "Link ready",
  REVOKING: "Removing",
  FAILED: "Set-up failed",
};

/** Question types that hold a number (value questions for sums and averages). */
export const NUMERIC_TYPES = ["integer", "decimal", "range", "calculate"];
