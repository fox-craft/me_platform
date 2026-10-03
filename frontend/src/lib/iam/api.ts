import { apiGet, apiMutate, query } from "@/lib/api-client";
import type {
  CreateUserRequest,
  ProvisioningStatus,
  Entity,
  EntityRequest,
  Page,
  PermissionCatalog,
  Role,
  RoleRequest,
  User,
  UserAccess,
  UserAccessRequest,
  UserStatus,
} from "@/types/iam";

/** Identity & access endpoints of the Spring Boot API (auth/web/*Controller), via the BFF. */
export const iamApi = {
  // ---- users ----
  listUsers: (params: {
    searchTerm?: string;
    entityId?: string;
    roleName?: string;
    status?: UserStatus | "";
    page?: number;
    size?: number;
  }) => apiGet<Page<User>>(`/users/pages${query({ ...params, sort: "firstName,asc" })}`),
  getUser: (id: string) => apiGet<User>(`/users/${id}`),
  createUser: (body: CreateUserRequest) => apiMutate<{ message: string; data: User }>("POST", "/users", body),
  updateUser: (id: string, body: { firstName: string; lastName: string }) =>
    apiMutate<User>("PUT", `/users/${id}`, body),
  deactivateUser: (id: string) => apiMutate<void>("DELETE", `/users/${id}`),
  activateUser: (id: string) => apiMutate<User>("PUT", `/users/${id}/activate`),
  setUserRoles: (id: string, roles: string[]) => apiMutate<User>("PUT", `/users/${id}/roles`, roles),
  moveUser: (id: string, entityId: string) => apiMutate<User>("PUT", `/users/${id}/entity/${entityId}`),
  resetPassword: (id: string) => apiMutate<{ message: string }>("POST", "/users/reset-password", id),
  resendInvitation: (id: string) =>
    apiMutate<{ message: string; data: User }>("POST", `/users/${id}/resend-invitation`),
  /** Each user's account set-up in Keycloak (users never provisioned are absent). */
  provisioningStatus: (ids: string[]) =>
    ids.length
      ? apiGet<Record<string, ProvisioningStatus>>(`/users/provisioning-status?ids=${ids.join(",")}`)
      : Promise.resolve<Record<string, ProvisioningStatus>>({}),
  retryProvisioning: (id: string) =>
    apiMutate<{ message: string; data: number }>("POST", `/users/${id}/provisioning/retry`),
  getAccess: (id: string) => apiGet<UserAccess>(`/users/${id}/access`),
  setAccess: (id: string, body: UserAccessRequest) => apiMutate<UserAccess>("PUT", `/users/${id}/access`, body),

  // ---- roles & permissions ----
  listRoles: () => apiGet<Role[]>("/roles"),
  createRole: (body: RoleRequest) => apiMutate<Role>("POST", "/roles", body),
  updateRole: (id: string, body: RoleRequest) => apiMutate<Role>("PUT", `/roles/${id}`, body),
  resetRole: (id: string) => apiMutate<Role>("POST", `/roles/${id}/reset`),
  deleteRole: (id: string) => apiMutate<void>("DELETE", `/roles/${id}`),
  permissions: () => apiGet<PermissionCatalog>("/permissions"),

  // ---- tenants (entities) ----
  entityTree: () => apiGet<Entity[]>("/entities/tree"),
  listEntities: () => apiGet<Entity[]>("/entities"),
  createEntity: (body: EntityRequest) => apiMutate<{ data: Entity }>("POST", "/entities", body),
  updateEntity: (id: string, body: EntityRequest) => apiMutate<Entity>("PUT", `/entities/${id}`, body),
  activateEntity: (id: string) => apiMutate<Entity>("PUT", `/entities/${id}/activate`),
  deactivateEntity: (id: string) => apiMutate<Entity>("PUT", `/entities/${id}/deactivate`),
  deleteEntity: (id: string) => apiMutate<void>("DELETE", `/entities/${id}`),
  entityUsers: (id: string) => apiGet<User[]>(`/entities/${id}/users`),

  // ---- account ----
  changePassword: (oldPassword: string, newPassword: string) =>
    apiMutate<{ message: string }>("POST", "/auth/change-password", { oldPassword, newPassword }),
};

/** "Grace Mwangi" from a user, ignoring the "-" placeholder for unknown last names. */
export function fullName(user: Pick<User, "firstName" | "lastName" | "email">): string {
  const name = [user.firstName, user.lastName].filter((p) => p && p !== "-").join(" ");
  return name || user.email;
}

/** Flattens an entity tree into (entity, depth) rows, parents before children. */
export function flattenTree(nodes: Entity[], depth = 0): { entity: Entity; depth: number }[] {
  return nodes.flatMap((node) => [{ entity: node, depth }, ...flattenTree(node.children ?? [], depth + 1)]);
}
