import type { Metadata } from "next";
import { LoginView } from "@/components/auth/LoginView";
import { ENTRA_CLIENT_ID, ENTRA_CLIENT_SECRET } from "@/auth";
import { USE_MOCKS } from "@/lib/backend/backend-client";

export const metadata: Metadata = {
  title: "Sign in · IITA M&E Platform",
};

export default async function LoginPage({
  searchParams,
}: {
  searchParams: Promise<{ callbackUrl?: string; error?: string }>;
}) {
  const { callbackUrl, error } = await searchParams;
  const hasEntra = Boolean(ENTRA_CLIENT_ID && ENTRA_CLIENT_SECRET);
  const hasGoogle = Boolean(process.env.GOOGLE_CLIENT_ID && process.env.GOOGLE_CLIENT_SECRET);
  const mockAuthEnabled = process.env.NEXT_PUBLIC_ENABLE_MOCK_AUTH === "true";

  return (
    <LoginView
      callbackUrl={callbackUrl || "/dashboard"}
      hasEntra={hasEntra}
      hasGoogle={hasGoogle}
      mockAuthEnabled={mockAuthEnabled}
      mocksEnabled={USE_MOCKS}
      error={error}
    />
  );
}
