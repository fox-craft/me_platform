import type { Metadata } from "next";
import { InstitutionKpiOverview } from "@/components/kpi/InstitutionKpiOverview";

export const metadata: Metadata = {
  title: "Institutional KPIs",
  description:
    "the organisation's KPIs at institution level: values, targets, trends and status.",
};

export default function InstitutionalKpisPage() {
  return (
    <InstitutionKpiOverview />
  );
}
