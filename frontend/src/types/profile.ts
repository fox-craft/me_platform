// The signed-in user's own profile (backend corev2 MyProfileResponse, GET /v2/me/profile).

import type { AccessPolicy } from "./index";
import type { Ref } from "./framework";

export interface ProfilePlace {
  id: string;
  name: string;
  abbrev?: string | null;
  type?: "PARENT" | "DONOR" | "SERVICE_UNIT" | "PARTNER" | null;
  country?: string | null;
}

export interface ProfileRole {
  name: string;
  displayName?: string | null;
  description?: string | null;
  dataScope?: AccessPolicy["scope"] | null;
}

export interface ProfilePermission {
  code: string;
  category: string;
  description: string;
}

export interface MyProfile {
  id: string;
  email: string;
  firstName?: string | null;
  lastName?: string | null;
  status?: string | null;
  signInMethods: string[];
  lastLogin?: string | null;
  dateActivated?: string | null;
  /** The organisation the user belongs to. */
  tenant?: ProfilePlace | null;
  /** The unit within it, when the user sits in a service unit. */
  department?: ProfilePlace | null;
  /** Names from the root organisation down to the user's entity. */
  hierarchy: string[];
  roles: ProfileRole[];
  /** Holds every permission; `permissions` then lists the whole catalogue. */
  allPermissions: boolean;
  permissions: ProfilePermission[];
  policy: AccessPolicy;
  /** How many programs and projects the scope reaches; null means all. */
  reach: { programs: number | null; projects: number | null };
  programs: Ref[];
  projects: Ref[];
}
