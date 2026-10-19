import type { Metadata } from "next";
import { KpisView } from "@/components/framework/KpisView";

export const metadata: Metadata = {
  title: "KPIs",
  description:
    "Manage the KPI catalogue and see each KPI's latest institution value and status.",
};

export default function AdminKpisPage() {
  return <KpisView />;
}
