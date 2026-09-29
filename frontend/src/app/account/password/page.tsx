import type { Metadata } from "next";
import { ChangePasswordView } from "@/components/auth/ChangePasswordView";

export const metadata: Metadata = {
  title: "Password · IITA M&E Platform",
};

export default async function PasswordPage({ searchParams }: { searchParams: Promise<{ callbackUrl?: string }> }) {
  const { callbackUrl } = await searchParams;
  // only same-site paths, so the page can't be used as an open redirect
  const target = callbackUrl?.startsWith("/") && !callbackUrl.startsWith("//") ? callbackUrl : "/dashboard";
  return <ChangePasswordView callbackUrl={target} />;
}
