// Core domain types shared across the app.

/** Role names come from the backend (GET /roles), e.g. "SUPER_ADMIN", "PROGRAM_LEADER";
 *  admins can create new ones, so this is not a closed union. */
export type Role = string;

/** Permission strings use a "resource:action" or "resource:subresource:action" shape.
 *  A trailing ":*" is a namespace wildcard, e.g. "admin:*" grants every "admin:…" permission.
 *  A bare "*" grants everything.
 */
export type Permission = string;

/** How far a user's permissions reach and which privacy restrictions apply (backend AccessPolicy). */
export interface AccessPolicy {
  scope: "GLOBAL" | "TENANT" | "PROGRAM" | "PROJECT";
  publishedOnly: boolean;
  donorKpisOnly: boolean;
  aggregatesOnly: boolean;
}

export interface SessionUser {
  id: string;
  name?: string | null;
  email?: string | null;
  image?: string | null;
  roles: Role[];
  permissions: Permission[];
  authProvider?: string;
  /** The user's tenant (entityId); type PARENT is the root tenant (IITA). */
  entity?: TenantRef | null;
  policy?: AccessPolicy | null;
}

/** The signed-in user's profile as kept in the session. */
export interface BackendUserProfile {
  id: string;
  name: string;
  email: string;
  image?: string;
  roles: Role[];
  permissions: Permission[];
  entity?: TenantRef | null;
  policy?: AccessPolicy | null;
}

/** A user's tenant as carried in the session. */
export interface TenantRef {
  id: string;
  name: string;
  type?: "PARENT" | "DONOR" | "MEMBER" | "PARTNER";
}

/** Shape returned by every backend auth endpoint (real or mocked), after backend-client mapping. */
export interface BackendAuthResult {
  user: BackendUserProfile;
  accessToken: string;
  refreshToken: string;
  /** seconds until the access token expires */
  expiresIn: number;
}

export interface MenuItem {
  id: string;
  label: string;
  href?: string;
  icon?: string;
  /** Permission required to see this item. Omit for always-visible items. */
  permission?: Permission | Permission[];
  children?: MenuItem[];
}

export interface KpiSummary {
  id: string;
  label: string;
  value: string;
  delta?: string;
  trend?: "up" | "down" | "flat";
  target?: string;
}

export interface ProgramSummary {
  id: string;
  name: string;
  region: string;
  status: "On track" | "At risk" | "Delayed" | "Completed";
  progress: number;
  budgetUtilization: number;
  lead: string;
  projectsCount: number;
}

export interface ProjectSummary {
  id: string;
  programId: string;
  name: string;
  country: string;
  status: "On track" | "At risk" | "Delayed" | "Completed";
  progress: number;
  startDate: string;
  endDate: string;
}

export interface NotificationItem {
  id: string;
  title: string;
  description: string;
  timestamp: string;
  read: boolean;
}
