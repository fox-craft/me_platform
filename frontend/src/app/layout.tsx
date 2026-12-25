import type { Metadata } from "next";
import { connection } from "next/server";
import localFont from "next/font/local";
import "./globals.css";
import { Providers } from "./providers";
import { serverLauncherApps } from "@/lib/launcher/server";

// Public Sans, self-hosted (variable weight 400-700, Latin) so the build needs no access to Google Fonts
const publicSans = localFont({
  src: "./fonts/public-sans-latin.woff2",
  weight: "400 700",
  style: "normal",
  variable: "--font-public-sans",
  display: "swap",
});

export const metadata: Metadata = {
  title: { default: "Integrated Data Collection and M&E System", template: "%s · Integrated Data Collection and M&E System" },
  description: "Integrated data collection and monitoring & evaluation system",
};

export default async function RootLayout({ children }: { children: React.ReactNode }) {
  // the launcher's URLs (other subdomains) come from runtime env, not the build
  await connection();
  return (
    <html lang="en" className={publicSans.variable} suppressHydrationWarning>
      <body>
        <Providers apps={serverLauncherApps()}>{children}</Providers>
      </body>
    </html>
  );
}
