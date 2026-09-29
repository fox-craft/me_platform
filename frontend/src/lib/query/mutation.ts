"use client";

import { useMutation, useQueryClient, type QueryKey } from "@tanstack/react-query";
import { errorMessage, useNotify } from "@/lib/notify";

/**
 * useMutation with the app's conventions: on success it invalidates the given query
 * branches (so lists and details refetch) and shows `success` as a toast; on failure it
 * shows the backend's message unless `silentError` (e.g. a dialog shows it inline).
 */
export function useApiMutation<TVariables, TData = unknown>({
  mutationFn,
  invalidate = [],
  success,
  silentError = false,
}: {
  mutationFn: (variables: TVariables) => Promise<TData>;
  invalidate?: QueryKey[];
  success?: string | ((data: TData, variables: TVariables) => string | undefined);
  silentError?: boolean;
}) {
  const queryClient = useQueryClient();
  const notify = useNotify();
  return useMutation({
    mutationFn,
    onSuccess: async (data, variables) => {
      await Promise.all(invalidate.map((queryKey) => queryClient.invalidateQueries({ queryKey })));
      const message = typeof success === "function" ? success(data, variables) : success;
      if (message) notify(message);
    },
    onError: (error) => {
      if (!silentError) notify(errorMessage(error), "error");
    },
  });
}
