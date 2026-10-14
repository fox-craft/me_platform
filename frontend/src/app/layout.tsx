import type { Metadata } from "next";
import { connection } from "next/server";
import { Public_Sans } from "next/font/google";
import "./globals.css";
import { Providers } from "./providers";
import { serverLauncherApps } from "@/lib/launcher/server";

const publicSans = Public_Sans({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-public-sans",
  display: "swap",
});

export const metadata: Metadata = {
  title: { default: "IITA Data Collection and M&E Platform", template: "%s · IITA Data Collection and M&E Platform" },
  description: "Monitoring & Evaluation platform for the International Institute of Tropical Agriculture",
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
