// Identity & access types, mirroring the Spring Boot DTOs (backend/.../auth/dto).

import type { AccessPolicy } from "./index";

export type DataScope = AccessPolicy["scope"];
export type UserStatus = "ACCESS_REQUEST" | "PENDING" | "ACTIVE" | "DEACTIVATED";
export type AuthProvider = "PASSWORD" | "GOOGLE" | "MICROSOFT_ENTRA" | "OTP";
export type EntityType = "PARENT" | "DONOR" | "MEMBER" | "PARTNER";

export interface Audit {
  createdBy?: string | null;
  createdDate?: string | null;
  lastModifiedBy?: string | null;
  lastModifiedDate?: string | null;
}

export interface MinimalEntity {
  id: string;
  name: string;
  type: EntityType;
  status: UserStatus;
}

export interface User {
  id: string;
  status: UserStatus;
  email: string;
  firstName: string;
  lastName: string;
  imageUrl?: string | null;
  authProviders: AuthProvider[];
  roleNames: string[];
  permissions: string[];
  policy: AccessPolicy;
  programIds: string[];
  projectIds: string[];
  dateActivated?: string | null;
  dateDeactivated?: string | null;
  lastLogin?: string | null;
  setPassword: boolean;
  entity?: MinimalEntity | null;
  audit?: Audit;
}

export interface CreateUserRequest {
  email: string;
  firstName: string;
  lastName: string;
  roleNames: string[];
  entityId?: string | null;
  authProviders: AuthProvider[];
  grantedPermissions?: string[];
  revokedPermissions?: string[];
  dataScope?: DataScope | null;
  publishedOnly?: boolean | null;
  donorKpisOnly?: boolean | null;
  aggregatesOnly?: boolean | null;
  programIds?: string[];
  projectIds?: string[];
}

/** PUT /users/{id}/access: replaces everything; null overrides mean "inherit from roles". */
export interface UserAccessRequest {
  roleNames?: string[] | null;
  grantedPermissions: string[];
  revokedPermissions: string[];
  dataScope: DataScope | null;
  publishedOnly: boolean | null;
  donorKpisOnly: boolean | null;
  aggregatesOnly: boolean | null;
  programIds: string[];
  projectIds: string[];
}

export interface UserAccess {
  userId: string;
  entity?: MinimalEntity | null;
  roleNames: string[];
  rolePermissions: Record<string, string[]>;
  grantedPermissions: string[];
  revokedPermissions: string[];
  dataScopeOverride: DataScope | null;
  publishedOnlyOverride: boolean | null;
  donorKpisOnlyOverride: boolean | null;
  aggregatesOnlyOverride: boolean | null;
  programIds: string[];
  projectIds: string[];
  effectivePermissions: string[];
  effectivePolicy: AccessPolicy;
}

export interface Role {
  id: string;
  name: string;
  displayName: string;
  description?: string | null;
  system: boolean;
  dataScope: DataScope;
  publishedOnly: boolean;
  donorKpisOnly: boolean;
  aggregatesOnly: boolean;
  permissions: string[];
  userCount?: number | null;
}

export interface RoleRequest {
  name: string;
  displayName: string;
  description?: string;
  dataScope: DataScope;
  publishedOnly: boolean;
  donorKpisOnly: boolean;
  aggregatesOnly: boolean;
  permissions: string[];
}

export interface Permission {
  id: string;
  code: string;
  category: string;
  description: string;
}

export type PermissionCatalog = Record<string, Permission[]>;

export interface Entity {
  id: string;
  name: string;
  abbrev?: string | null;
  type: EntityType;
  status: UserStatus;
  parentId?: string | null;
  description?: string | null;
  contactEmail?: string | null;
  country?: string | null;
  children?: Entity[] | null;
  audit?: Audit;
}

export interface EntityRequest {
  name: string;
  abbrev?: string;
  type: EntityType;
  parentId?: string | null;
  description?: string;
  contactEmail?: string;
  country?: string;
}

/** Delivery state of a queued platform email (backend app_email_outbox). */
export interface EmailStatus {
  kind: "INVITATION" | "ACCESS_REQUEST" | "PASSWORD_CHANGED" | "PASSWORD_RESET";
  status: "PENDING" | "SENT" | "FAILED";
  attempts: number;
  lastError?: string | null;
  queuedDate?: string | null;
  nextAttemptAt?: string | null;
  sentAt?: string | null;
}

/** Spring Data page. */
export interface Page<T> {
  content: T[];
  totalElements: number;
  totalPages: number;
  number: number;
  size: number;
}

/** corev2 program/project reference, for assignments. */
export interface FrameworkRef {
  id: string;
  code: string;
  name: string;
}

export const DATA_SCOPE_LABELS: Record<DataScope, string> = {
  GLOBAL: "Global (all tenants)",
  TENANT: "Own organisation",
  PROGRAM: "Assigned programs",
  PROJECT: "Assigned projects",
};

export const USER_STATUS_LABELS: Record<UserStatus, string> = {
  ACCESS_REQUEST: "Access request",
  PENDING: "Pending",
  ACTIVE: "Active",
  DEACTIVATED: "Deactivated",
};

export const AUTH_PROVIDER_LABELS: Record<AuthProvider, string> = {
  PASSWORD: "Email & password",
  GOOGLE: "Google",
  MICROSOFT_ENTRA: "Microsoft",
  OTP: "ID + OTP",
};

export const ENTITY_TYPE_LABELS: Record<EntityType, string> = {
  PARENT: "Parent (IITA)",
  MEMBER: "Member / office",
  PARTNER: "Partner",
  DONOR: "Donor",
};
