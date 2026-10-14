import { redirect } from "next/navigation";
import type { Metadata } from "next";
import { auth } from "@/auth";
import { homeFor, visibleApps } from "@/lib/launcher/home";
import { serverLauncherApps } from "@/lib/launcher/server";
import { AppsHome } from "@/components/layout/AppsHome";

export const metadata: Metadata = {
  title: "IITA Data Collection and M&E Platform",
};

/**
 * Where sign-in lands: the app launcher picks the user's home from their roles and tenant
 * (lib/launcher/home.ts) and sends them there. Users with no single home (no dashboard or
 * admin access) choose from the apps they may open.
 */
export default async function RootPage() {
  const session = await auth();
  if (!session?.user || session.error) redirect("/login");

  const apps = serverLauncherApps();
  const home = homeFor(session.user, apps);
  if (home) redirect(home);

  return <AppsHome apps={visibleApps(session.user, apps)} name={session.user.name ?? null} />;
}
