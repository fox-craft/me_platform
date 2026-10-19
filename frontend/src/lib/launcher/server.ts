// Server code only: reads server env.
import { keycloakAccountUrl } from "@/lib/auth/keycloak";
import { launcherApps } from "./apps";

/** The platform's apps with this deployment's URLs (KOBO_URL, Keycloak's account console). */
export function serverLauncherApps() {
  return launcherApps({ accountUrl: keycloakAccountUrl(), koboUrl: process.env.KOBO_URL || null });
}
