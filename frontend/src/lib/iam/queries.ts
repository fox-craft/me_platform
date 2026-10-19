"use client";

import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { iamApi, flattenTree } from "./api";
import { qk } from "@/lib/query/keys";
import { useApiMutation } from "@/lib/query/mutation";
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

/**
 * TanStack Query hooks for identity & access. Read hooks take an optional `select`; roles,
 * entities and the permission catalog change rarely, so they stay fresh for 5 minutes and
 * are shared by every admin screen and dialog.
 */

type Select<T, R> = { select?: (data: T) => R; enabled?: boolean };
const LOOKUP_STALE = 5 * 60_000;

export interface UserListParams {
  searchTerm?: string;
  entityId?: string;
  roleName?: string;
  status?: UserStatus | "";
  page?: number;
  size?: number;
}

// ---------------------------------------------------------------- lookups

export function useRoles<R = Role[]>(opts: Select<Role[], R> = {}) {
  return useQuery({ queryKey: qk.iam.roles, queryFn: iamApi.listRoles, staleTime: LOOKUP_STALE, ...opts });
}

export function usePermissionCatalog<R = PermissionCatalog>(opts: Select<PermissionCatalog, R> = {}) {
  return useQuery({ queryKey: qk.iam.permissions, queryFn: iamApi.permissions, staleTime: Infinity, ...opts });
}

/** The caller's entity tree. `select` e.g. {@link entityRows} or {@link entityNames}. */
export function useEntityTree<R = Entity[]>(opts: Select<Entity[], R> = {}) {
  return useQuery({ queryKey: qk.iam.entities, queryFn: iamApi.entityTree, staleTime: LOOKUP_STALE, ...opts });
}

/** select: the tree as indented rows, parents first. */
export const entityRows = (tree: Entity[]) => flattenTree(tree);

/** select: entity id → name. */
export const entityNames = (tree: Entity[]) =>
  Object.fromEntries(flattenTree(tree).map(({ entity }) => [entity.id, entity.name])) as Record<string, string>;

// ---------------------------------------------------------------- users

export function useUsers<R = Page<User>>(params: UserListParams, opts: Select<Page<User>, R> = {}) {
  return useQuery({
    queryKey: qk.iam.users.list(params),
    queryFn: () => iamApi.listUsers(params),
    placeholderData: keepPreviousData,
    ...opts,
  });
}

/** How many access requests are waiting (for the tab badge). */
export function useAccessRequestCount() {
  return useQuery({
    queryKey: qk.iam.users.requestCount(),
    queryFn: () => iamApi.listUsers({ status: "ACCESS_REQUEST", size: 1 }),
    select: (page) => page.totalElements,
  });
}

export function useUserAccess<R = UserAccess>(userId: string, opts: Select<UserAccess, R> = {}) {
  return useQuery({
    queryKey: qk.iam.users.access(userId),
    queryFn: () => iamApi.getAccess(userId),
    staleTime: 0,
    ...opts,
  });
}

export function useProvisioningStatus(userIds: string[]) {
  return useQuery<Record<string, ProvisioningStatus>>({
    queryKey: qk.iam.users.provisioning(userIds),
    queryFn: () => iamApi.provisioningStatus(userIds),
    enabled: userIds.length > 0,
    placeholderData: keepPreviousData,
    // the set-up runs in the background: follow it while any is still pending
    refetchInterval: (query) =>
      Object.values(query.state.data ?? {}).some((s) => s.status === "PENDING") ? 5000 : false,
  });
}

export function useCreateUser() {
  return useApiMutation({
    mutationFn: (body: CreateUserRequest) => iamApi.createUser(body),
    invalidate: [qk.iam.users.all, qk.iam.roles],
    success: (res) => res?.message ?? "User invited",
    silentError: true,
  });
}

/** Saves the user dialog: name, entity, then access (roles, overrides, assignments). */
export function useSaveUserAccess() {
  return useApiMutation({
    mutationFn: async ({
      user,
      name,
      entityId,
      access,
    }: {
      user: User;
      name?: { firstName: string; lastName: string };
      entityId?: string;
      access: UserAccessRequest;
    }) => {
      if (name) await iamApi.updateUser(user.id, name);
      if (entityId) await iamApi.moveUser(user.id, entityId);
      return iamApi.setAccess(user.id, access);
    },
    invalidate: [qk.iam.users.all, qk.iam.roles],
    success: "Access saved",
    silentError: true,
  });
}

type UserAction = "activate" | "deactivate" | "resetPassword" | "resendInvitation" | "retryProvisioning";

/** Row actions; the backend's own message is shown when it sends one. */
export function useUserAction() {
  return useApiMutation<{ action: UserAction; user: User }, unknown>({
    mutationFn: ({ action, user }): Promise<unknown> => {
      switch (action) {
        case "activate":
          return iamApi.activateUser(user.id);
        case "deactivate":
          return iamApi.deactivateUser(user.id);
        case "resetPassword":
          return iamApi.resetPassword(user.id);
        case "resendInvitation":
          return iamApi.resendInvitation(user.id);
        case "retryProvisioning":
          return iamApi.retryProvisioning(user.id);
      }
    },
    invalidate: [qk.iam.users.all],
    success: (data, { action }) =>
      (data as { message?: string } | undefined)?.message ??
      {
        activate: "User activated",
        deactivate: "User deactivated",
        resetPassword: "Password reset link sent",
        resendInvitation: "Invitation queued",
        retryProvisioning: "Retrying account set-up",
      }[action],
  });
}

// ---------------------------------------------------------------- roles

export function useSaveRole() {
  return useApiMutation({
    mutationFn: ({ id, body }: { id?: string; body: RoleRequest }) =>
      id ? iamApi.updateRole(id, body) : iamApi.createRole(body),
    // a role's permissions feed every user's effective access
    invalidate: [qk.iam.roles, qk.iam.users.all],
    success: (role: Role, { id }) => `Role ${role.displayName ?? role.name} ${id ? "updated" : "created"}`,
    silentError: true,
  });
}

export function useRoleAction() {
  return useApiMutation<{ action: "reset" | "delete"; role: Role }, unknown>({
    mutationFn: ({ action, role }): Promise<unknown> =>
      action === "reset" ? iamApi.resetRole(role.id) : iamApi.deleteRole(role.id),
    invalidate: [qk.iam.roles, qk.iam.users.all],
    success: (_, { action, role }) =>
      `${role.displayName ?? role.name} ${action === "reset" ? "reset to defaults" : "deleted"}`,
  });
}

// ---------------------------------------------------------------- entities

export function useSaveEntity() {
  return useApiMutation<{ id?: string; body: EntityRequest }, unknown>({
    mutationFn: ({ id, body }): Promise<unknown> => (id ? iamApi.updateEntity(id, body) : iamApi.createEntity(body)),
    invalidate: [qk.iam.entities],
    success: (_, { id, body }) => `${body.name} ${id ? "updated" : "created"}`,
    silentError: true,
  });
}

export function useEntityAction() {
  return useApiMutation<{ action: "activate" | "deactivate" | "delete"; entity: Entity }, unknown>({
    mutationFn: ({ action, entity }): Promise<unknown> =>
      action === "activate"
        ? iamApi.activateEntity(entity.id)
        : action === "deactivate"
          ? iamApi.deactivateEntity(entity.id)
          : iamApi.deleteEntity(entity.id),
    invalidate: [qk.iam.entities, qk.iam.users.all],
    success: (_, { action, entity }) =>
      `${entity.name} ${action === "delete" ? "deleted" : action === "activate" ? "activated" : "deactivated"}`,
  });
}
