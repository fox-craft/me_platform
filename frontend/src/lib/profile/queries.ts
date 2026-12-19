"use client";

import { useQuery } from "@tanstack/react-query";
import { profileApi } from "./api";
import { qk } from "@/lib/query/keys";

/** The signed-in user's profile; only fetched while something shows it. */
export function useMyProfile(enabled = true) {
  return useQuery({ queryKey: qk.profile.me(), queryFn: profileApi.me, enabled, staleTime: 60_000 });
}
