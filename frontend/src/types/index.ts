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
  /** The user's tenant (entityId); type PARENT is the root tenant (Amilen). */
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

export interface MenuItem {
  id: string;
  label: string;
  href?: string;
  icon?: string;
  /** Permission required to see this item. Omit for always-visible items. */
  permission?: Permission | Permission[];
  /** Shows individual records (e.g. the map): hidden from aggregates-only roles. */
  individualData?: boolean;
  children?: MenuItem[];
}

