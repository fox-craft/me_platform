import { apiGet } from "@/lib/api-client";
import type { MyProfile } from "@/types/profile";

/** The caller's own profile (backend corev2 MyProfileController). */
export const profileApi = {
  me: () => apiGet<MyProfile>("/v2/me/profile"),
};
