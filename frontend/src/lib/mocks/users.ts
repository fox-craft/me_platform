import type { Role, Permission } from "@/types/index";

/**
 * Role -> permission grants.
 * In production this table lives in the Spring Boot backend and is embedded
 * as claims on the JWT the backend issues. It is mirrored here only so the
 * mock backend (src/lib/mocks/backend.ts) can hand back a realistic payload.
 */
export const ROLE_PERMISSIONS: Record<Role, Permission[]> = {
  SUPER_ADMIN: ["*"],
  PROGRAM_ADMIN: [
    "dashboard:*",
    "programs:*",
    "projects:*",
    "reports:*",
    "admin:framework:*",
  ],
  ME_OFFICER: [
    "dashboard:view",
    "dashboard:institutional-kpis:view",
    "dashboard:program-kpis:view",
    "programs:view",
    "projects:view",
    "reports:view",
  ],
  PARTICIPANT: ["dashboard:view", "projects:view"],
};

export interface MockUserRecord {
  id: string;
  name: string;
  email?: string;
  uniqueId?: string; // phone or national ID, used by the OTP flow
  password?: string;
  image?: string;
  role: Role;
}

/** Seed users for the password and OTP sign-in flows. */
export const MOCK_USERS: MockUserRecord[] = [
  {
    id: "u-001",
    name: "Amaka Okafor",
    email: "admin@iita.org",
    password: "Passw0rd!",
    role: "SUPER_ADMIN",
    image: "https://i.pravatar.cc/150?img=47",
  },
  {
    id: "u-002",
    name: "Grace Mwangi",
    email: "program.admin@iita.org",
    password: "Passw0rd!",
    role: "PROGRAM_ADMIN",
    image: "https://i.pravatar.cc/150?img=32",
  },
  {
    id: "u-003",
    name: "Samuel Owino",
    email: "me.officer@iita.org",
    password: "Passw0rd!",
    role: "ME_OFFICER",
    image: "https://i.pravatar.cc/150?img=12",
  },
  {
    id: "u-010",
    name: "Chinedu Eze",
    uniqueId: "254712345678",
    role: "PARTICIPANT",
    image: "https://i.pravatar.cc/150?img=68",
  },
  {
    id: "u-011",
    name: "Fatou Diallo",
    uniqueId: "A0123456NG",
    role: "PARTICIPANT",
    image: "https://i.pravatar.cc/150?img=25",
  },
];

export function findUserByEmail(email: string) {
  return MOCK_USERS.find((u) => u.email?.toLowerCase() === email.toLowerCase());
}

export function findUserByUniqueId(uniqueId: string) {
  return MOCK_USERS.find((u) => u.uniqueId === uniqueId);
}

export function toBackendUser(record: MockUserRecord) {
  return {
    id: record.id,
    name: record.name,
    email: record.email ?? "",
    image: record.image,
    roles: [record.role] as Role[],
    permissions: ROLE_PERMISSIONS[record.role],
  };
}
