import type { KpiSummary, ProgramSummary, ProjectSummary, NotificationItem } from "@/types/index";

export const INSTITUTIONAL_KPIS: KpiSummary[] = [
  { id: "kpi-1", label: "Farmers reached", value: "2.4M", delta: "+6.1%", trend: "up", target: "2.6M" },
  { id: "kpi-2", label: "Hectares under improved practice", value: "918K", delta: "+3.4%", trend: "up", target: "1.0M" },
  { id: "kpi-3", label: "Active programs", value: "34", delta: "+2", trend: "up" },
  { id: "kpi-4", label: "Budget utilization", value: "71%", delta: "-2.1%", trend: "down", target: "80%" },
];

export const PROGRAM_KPIS: KpiSummary[] = [
  { id: "pkpi-1", label: "Yield improvement (avg)", value: "18%", delta: "+1.8%", trend: "up" },
  { id: "pkpi-2", label: "Women participation", value: "46%", delta: "+4%", trend: "up", target: "50%" },
  { id: "pkpi-3", label: "Youth participation", value: "31%", delta: "0%", trend: "flat", target: "35%" },
];

export const PROGRAMS: ProgramSummary[] = [
  { id: "prg-001", name: "Cassava Seed Systems", region: "West Africa", status: "On track", progress: 72, budgetUtilization: 65, lead: "Grace Mwangi", projectsCount: 8 },
  { id: "prg-002", name: "Maize Value Chain Resilience", region: "East Africa", status: "At risk", progress: 41, budgetUtilization: 58, lead: "Samuel Owino", projectsCount: 5 },
  { id: "prg-003", name: "Soil Health & Fertility", region: "Central Africa", status: "On track", progress: 66, budgetUtilization: 60, lead: "Fatou Diallo", projectsCount: 6 },
  { id: "prg-004", name: "Youth in Agribusiness", region: "West Africa", status: "Delayed", progress: 28, budgetUtilization: 33, lead: "Chinedu Eze", projectsCount: 4 },
  { id: "prg-005", name: "Aflatoxin Control", region: "Southern Africa", status: "On track", progress: 84, budgetUtilization: 79, lead: "Amaka Okafor", projectsCount: 3 },
];

export const PROJECTS: ProjectSummary[] = [
  { id: "prj-101", programId: "prg-001", name: "Improved Cassava Cuttings Distribution", country: "Nigeria", status: "On track", progress: 80, startDate: "2025-02-01", endDate: "2026-12-31" },
  { id: "prj-102", programId: "prg-001", name: "Cassava Processing Hubs", country: "Benin", status: "On track", progress: 55, startDate: "2025-04-01", endDate: "2027-03-31" },
  { id: "prj-201", programId: "prg-002", name: "Drought-Tolerant Maize Trials", country: "Kenya", status: "At risk", progress: 38, startDate: "2024-09-01", endDate: "2026-08-31" },
  { id: "prj-202", programId: "prg-002", name: "Farmer Field Schools", country: "Tanzania", status: "On track", progress: 62, startDate: "2025-01-15", endDate: "2026-06-30" },
  { id: "prj-301", programId: "prg-003", name: "Soil Testing Lab Network", country: "DR Congo", status: "On track", progress: 70, startDate: "2024-11-01", endDate: "2026-10-31" },
  { id: "prj-401", programId: "prg-004", name: "Agripreneur Incubator", country: "Ghana", status: "Delayed", progress: 22, startDate: "2025-03-01", endDate: "2026-02-28" },
];

export const NOTIFICATIONS: NotificationItem[] = [
  { id: "n-1", title: "KPI threshold breached", description: "Maize Value Chain Resilience yield KPI fell below target for Q3.", timestamp: "2026-09-15T08:30:00Z", read: false },
  { id: "n-2", title: "New project submitted for review", description: "Agripreneur Incubator (Ghana) submitted its Q3 milestone report.", timestamp: "2026-09-14T14:05:00Z", read: false },
  { id: "n-3", title: "Data upload completed", description: "Cassava Seed Systems field data for August has been ingested.", timestamp: "2026-09-12T09:15:00Z", read: true },
];

export const COUNTRIES = [
  "All countries",
  "Nigeria",
  "Kenya",
  "Tanzania",
  "DR Congo",
  "Benin",
  "Ghana",
  "Uganda",
  "Zambia",
];

export const DATE_RANGE_PRESETS = ["Last 7 days", "Last 30 days", "This quarter", "This year", "All time"];

/**
 * Extremely small router used only while `USE_MOCKS=true`. Keys are matched
 * as `METHOD path`; extend this as new read endpoints are needed.
 */
export function getMockApiResponse(path: string, method: string): unknown {
  const key = `${method} ${path}`;
  const table: Record<string, unknown> = {
    "GET /dashboard/institutional-kpis": INSTITUTIONAL_KPIS,
    "GET /dashboard/program-kpis": PROGRAM_KPIS,
    "GET /programs": PROGRAMS,
    "GET /projects": PROJECTS,
    "GET /notifications": NOTIFICATIONS,
  };
  return table[key];
}
