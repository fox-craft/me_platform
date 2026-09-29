import type { Role } from "@/types/index";

/**
 * Synthetic data for the KPI Dashboard drill-down (Institution -> Program ->
 * Project), modelled on the "KPI Dashboard — UI Mockups" brief.
 *
 * This mirrors the shape a real `kpi_dashboard` database view would return:
 * every number is pre-aggregated at the level it's displayed, so components
 * never sum child rows to get a parent total (institution figures are NOT
 * the sum of program cards; program figures are NOT the sum of project
 * cards — see the "by design" notes rendered in the UI).
 *
 * Digital Extension (DEX) and DEX-01 use the exact figures from the mockup
 * screens. Climate-Smart Cropping (CSC), Livestock Value Chains (LVC) and
 * Research Support (RES) are generated deterministically below so every
 * program/project card in the app is clickable and leads to real-looking
 * data — swap `getInstitutionOverview()` / `getProgram()` / `getProject()`
 * for real API calls once the backend ships the KPI dashboard endpoints.
 */

export type KpiStatus = "on_track" | "at_risk" | "off_track";

export const STATUS_LABEL: Record<KpiStatus, string> = {
    on_track: "On track",
    at_risk: "At risk",
    off_track: "Off track",
};

export interface YearValue {
    year: number;
    value: number;
}

export interface KpiRow {
    code: string; // "KPI 6"
    label: string;
    unit: string; // "people", "papers", "ratio", "%"
    isPercent?: boolean;
    value: number;
    target?: number;
    status: KpiStatus;
    countOf?: { numerator: number; denominator: number }; // "1,200 of 2,331"
    trend: YearValue[];
    sourceType: "survey" | "admin";
    isSnapshot?: boolean; // "latest status" style KPI rather than cumulative
}

export interface ProgramCard {
    id: string; // "dex"
    code: string; // "DEX"
    name: string;
    projectsCount: number;
    peopleReached: number;
    yearsLabel: string;
    statusCounts: { onTrack: number; atRisk: number; offTrack: number };
}

export interface ProjectCard {
    id: string; // "dex-01"
    code: string; // "DEX-01"
    programId: string;
    name: string;
    yearsLabel: string;
    peopleReached: number;
    status: KpiStatus;
}

export interface CategoryGroup {
    category: string;
    kpis: KpiRow[];
}

export interface InstitutionOverview {
    programsCount: number;
    projectsCount: number;
    dataThrough: number;
    lastSynced: string;
    statusCounts: { onTrack: number; atRisk: number; offTrack: number };
    categories: CategoryGroup[];
    programs: ProgramCard[];
}

export interface ProgramView {
    id: string;
    code: string;
    name: string;
    yearsLabel: string;
    peopleReached: number;
    surveyKpis: KpiRow[];
    adminKpis: KpiRow[];
    projects: ProjectCard[];
}

export interface ProjectKpiSeries {
    code: string;
    label: string;
    unit: string;
    isPercent?: boolean;
    byYear: YearValue[];
    sinceStart: number | null;
}

export interface ProjectView {
    id: string;
    code: string;
    programId: string;
    programCode: string;
    programName: string;
    name: string;
    yearsLabel: string;
    peopleReached: number;
    interviews: number;
    formsCount: number;
    statCards: KpiRow[];
    series: ProjectKpiSeries[];
    sexSplit: { female: number; male: number };
    provenance: {
        interviewRecords: number;
        distinctPeople: number;
        formsFeedingProject: number;
        consentRefusalsExcluded: number;
        lastSync: string;
    };
    definition: { text: string; isDemoProxy: boolean };
}

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

const YEARS = [2020, 2021, 2022, 2023, 2024];
const GROWTH_STEPS = [0.51, 0.68, 0.8, 0.9, 1]; // fraction of the 2024 value, per year

function yearSeries(final: number, years: number[] = YEARS): YearValue[] {
    return years.map((year, i) => ({ year, value: Math.round(final * GROWTH_STEPS[i]) }));
}

function statusFor(value: number, target?: number): KpiStatus {
    if (!target) return "on_track";
    const ratio = value / target;
    if (ratio >= 1) return "on_track";
    if (ratio >= 0.8) return "at_risk";
    return "off_track";
}

function fmtCount(n: number): number {
    return Math.round(n);
}

// ---------------------------------------------------------------------------
// Digital Extension (DEX) — figures taken directly from the mockups
// ---------------------------------------------------------------------------

const DEX_PROJECT_CARDS: ProjectCard[] = [
    { id: "dex-01", code: "DEX-01", programId: "dex", name: "Cassava Seed Systems Scale-up", yearsLabel: "2020–2024", peopleReached: 530, status: "on_track" },
    { id: "dex-02", code: "DEX-02", programId: "dex", name: "e-Advisory for Maize Growers", yearsLabel: "2021–2024", peopleReached: 447, status: "on_track" },
    { id: "dex-03", code: "DEX-03", programId: "dex", name: "Radio + SMS Extension Pilots", yearsLabel: "2020–2023", peopleReached: 402, status: "at_risk" },
    { id: "dex-04", code: "DEX-04", programId: "dex", name: "Youth Agripreneur Platforms", yearsLabel: "2022–2024", peopleReached: 331, status: "on_track" },
    { id: "dex-05", code: "DEX-05", programId: "dex", name: "Digital Village Demonstrations", yearsLabel: "2023–2024", peopleReached: 289, status: "off_track" },
];

function buildDexProject(card: ProjectCard): ProjectView {
    if (card.id === "dex-01") {
        // Exact figures from the "DEX-01 · Cassava Seed Systems Scale-up" mockup.
        const kpi6: ProjectKpiSeries = {
            code: "KPI 6",
            label: "Delivery partners trained",
            unit: "people",
            byYear: [
                { year: 2020, value: 96 },
                { year: 2021, value: 158 },
                { year: 2022, value: 171 },
                { year: 2023, value: 176 },
                { year: 2024, value: 188 },
            ],
            sinceStart: 412,
        };
        const kpi6a: ProjectKpiSeries = {
            code: "KPI 6a",
            label: "% trained who are female",
            unit: "%",
            isPercent: true,
            byYear: [
                { year: 2020, value: 49.0 },
                { year: 2021, value: 51.9 },
                { year: 2022, value: 53.2 },
                { year: 2023, value: 55.1 },
                { year: 2024, value: 57.6 },
            ],
            sinceStart: 54.4,
        };
        const kpi12: ProjectKpiSeries = {
            code: "KPI 12",
            label: "Innovations taken on",
            unit: "people",
            byYear: [
                { year: 2020, value: 58 },
                { year: 2021, value: 94 },
                { year: 2022, value: 121 },
                { year: 2023, value: 137 },
                { year: 2024, value: 142 },
            ],
            sinceStart: 297,
        };
        const kpi12s: ProjectKpiSeries = {
            code: "KPI 12s",
            label: "Sustained users",
            unit: "people",
            byYear: [
                { year: 2021, value: 31 },
                { year: 2022, value: 44 },
                { year: 2023, value: 55 },
                { year: 2024, value: 61 },
            ],
            sinceStart: null,
        };

        return {
            id: card.id,
            code: card.code,
            programId: "dex",
            programCode: "DEX",
            programName: "Digital Extension",
            name: card.name,
            yearsLabel: card.yearsLabel,
            peopleReached: 530,
            interviews: 1442,
            formsCount: 3,
            statCards: [
                { code: "KPI 6", label: "Delivery partners trained", unit: "people", value: 188, target: 180, status: "on_track", trend: kpi6.byYear, sourceType: "survey" },
                { code: "KPI 6a", label: "% trained who are female", unit: "%", isPercent: true, value: 57.6, target: 50, status: "on_track", countOf: { numerator: 108, denominator: 188 }, trend: kpi6a.byYear, sourceType: "survey" },
                { code: "KPI 12", label: "Innovations taken on", unit: "people", value: 142, target: 160, status: "at_risk", trend: kpi12.byYear, sourceType: "survey" },
                { code: "KPI 12s", label: "Sustained users", unit: "people", value: 61, status: "on_track", trend: kpi12s.byYear, sourceType: "survey" },
            ],
            series: [kpi6, kpi6a, kpi12, kpi12s],
            sexSplit: { female: 108, male: 80 },
            provenance: {
                interviewRecords: 1442,
                distinctPeople: 530,
                formsFeedingProject: 3,
                consentRefusalsExcluded: 21,
                lastSync: "3 Sep 2026, 06:00",
            },
            definition: {
                text: "KPI 6 counts distinct respondents registered for the extension service, deduplicated on their respondent key across forms and years.",
                isDemoProxy: true,
            },
        };
    }

    // DEX-02..05: generated, but shaped identically to DEX-01 so the UI never breaks.
    const kpi6Final = fmtCount(card.peopleReached * 0.42);
    const kpi6aPct = 44 + (card.peopleReached % 13); // varies 44–56% across projects
    const kpi12Final = fmtCount(kpi6Final * 0.78);
    const kpi12sFinal = fmtCount(kpi12Final * 0.42);
    const kpi6Series = yearSeries(kpi6Final);
    const kpi6aSeries = yearSeries(kpi6aPct).map((p, i) => ({ ...p, value: Math.round(kpi6aPct * (0.85 + i * 0.04) * 10) / 10 }));
    const kpi12Series = yearSeries(kpi12Final);
    const kpi12sSeries = yearSeries(kpi12sFinal).slice(1);
    const female = fmtCount((kpi6Final * kpi6aPct) / 100);

    return {
        id: card.id,
        code: card.code,
        programId: "dex",
        programCode: "DEX",
        programName: "Digital Extension",
        name: card.name,
        yearsLabel: card.yearsLabel,
        peopleReached: card.peopleReached,
        interviews: fmtCount(card.peopleReached * 2.6),
        formsCount: 2,
        statCards: [
            { code: "KPI 6", label: "Delivery partners trained", unit: "people", value: kpi6Final, target: fmtCount(kpi6Final * 0.94), status: statusFor(kpi6Final, fmtCount(kpi6Final * 0.94)), trend: kpi6Series, sourceType: "survey" },
            { code: "KPI 6a", label: "% trained who are female", unit: "%", isPercent: true, value: kpi6aPct, target: 50, status: statusFor(kpi6aPct, 50), countOf: { numerator: female, denominator: kpi6Final }, trend: kpi6aSeries, sourceType: "survey" },
            { code: "KPI 12", label: "Innovations taken on", unit: "people", value: kpi12Final, target: fmtCount(kpi12Final * 1.08), status: statusFor(kpi12Final, fmtCount(kpi12Final * 1.08)), trend: kpi12Series, sourceType: "survey" },
            { code: "KPI 12s", label: "Sustained users", unit: "people", value: kpi12sFinal, status: "on_track", trend: kpi12sSeries, sourceType: "survey" },
        ],
        series: [
            { code: "KPI 6", label: "Delivery partners trained", unit: "people", byYear: kpi6Series, sinceStart: Math.round(kpi6Final * 2.15) },
            { code: "KPI 6a", label: "% trained who are female", unit: "%", isPercent: true, byYear: kpi6aSeries, sinceStart: Math.round((kpi6aSeries.reduce((s, p) => s + p.value, 0) / kpi6aSeries.length) * 10) / 10 },
            { code: "KPI 12", label: "Innovations taken on", unit: "people", byYear: kpi12Series, sinceStart: Math.round(kpi12Final * 2.05) },
            { code: "KPI 12s", label: "Sustained users", unit: "people", byYear: kpi12sSeries, sinceStart: null },
        ],
        sexSplit: { female, male: kpi6Final - female },
        provenance: {
            interviewRecords: fmtCount(card.peopleReached * 2.6),
            distinctPeople: card.peopleReached,
            formsFeedingProject: 2,
            consentRefusalsExcluded: fmtCount(card.peopleReached * 0.035),
            lastSync: "3 Sep 2026, 06:00",
        },
        definition: {
            text: "KPI 6 counts distinct respondents registered for the extension service, deduplicated on their respondent key across forms and years.",
            isDemoProxy: true,
        },
    };
}

// ---------------------------------------------------------------------------
// Generated programs: Climate-Smart Cropping, Livestock Value Chains,
// Research Support — same shape as DEX, plausible synthetic figures.
// ---------------------------------------------------------------------------

interface ProgramSeed {
    id: string;
    code: string;
    name: string;
    yearsLabel: string;
    kpi6Total: number;
    kpi6Target: number;
    kpi6aPct: number;
    statusCounts: { onTrack: number; atRisk: number; offTrack: number };
    projects: { id: string; code: string; name: string; yearsLabel: string; people: number; status: KpiStatus }[];
}

const GENERATED_PROGRAM_SEEDS: ProgramSeed[] = [
    {
        id: "csc",
        code: "CSC",
        name: "Climate-Smart Cropping",
        yearsLabel: "2020–2024",
        kpi6Total: 401,
        kpi6Target: 420,
        kpi6aPct: 49.5,
        statusCounts: { onTrack: 5, atRisk: 4, offTrack: 3 },
        projects: [
            { id: "csc-01", code: "CSC-01", name: "Drought-Tolerant Maize Trials", yearsLabel: "2021–2024", people: 402, status: "on_track" },
            { id: "csc-02", code: "CSC-02", name: "Conservation Agriculture Extension", yearsLabel: "2020–2024", people: 388, status: "at_risk" },
            { id: "csc-03", code: "CSC-03", name: "Soil Carbon Monitoring Pilot", yearsLabel: "2022–2024", people: 322, status: "on_track" },
            { id: "csc-04", code: "CSC-04", name: "Climate-Smart Seed Bank", yearsLabel: "2020–2023", people: 270, status: "off_track" },
            { id: "csc-05", code: "CSC-05", name: "Farmer Advisory SMS Service", yearsLabel: "2023–2024", people: 230, status: "at_risk" },
        ],
    },
    {
        id: "lvc",
        code: "LVC",
        name: "Livestock Value Chains",
        yearsLabel: "2020–2024",
        kpi6Total: 455,
        kpi6Target: 450,
        kpi6aPct: 46.8,
        statusCounts: { onTrack: 8, atRisk: 3, offTrack: 1 },
        projects: [
            { id: "lvc-01", code: "LVC-01", name: "Poultry Value Chain Upgrading", yearsLabel: "2020–2024", people: 421, status: "on_track" },
            { id: "lvc-02", code: "LVC-02", name: "Dairy Cooperative Strengthening", yearsLabel: "2021–2024", people: 388, status: "on_track" },
            { id: "lvc-03", code: "LVC-03", name: "Livestock Feed Innovation Hub", yearsLabel: "2022–2024", people: 312, status: "at_risk" },
            { id: "lvc-04", code: "LVC-04", name: "Animal Health Extension Network", yearsLabel: "2020–2023", people: 267, status: "on_track" },
        ],
    },
    {
        id: "res",
        code: "RES",
        name: "Research Support",
        yearsLabel: "2020–2024",
        kpi6Total: 270,
        kpi6Target: 300,
        kpi6aPct: 50.4,
        statusCounts: { onTrack: 4, atRisk: 5, offTrack: 2 },
        projects: [
            { id: "res-01", code: "RES-01", name: "Central Analytical Laboratory", yearsLabel: "2020–2024", people: 340, status: "on_track" },
            { id: "res-02", code: "RES-02", name: "Genebank Digitization", yearsLabel: "2021–2024", people: 289, status: "at_risk" },
            { id: "res-03", code: "RES-03", name: "Data Science Fellowship Program", yearsLabel: "2022–2024", people: 231, status: "off_track" },
            { id: "res-04", code: "RES-04", name: "Regional Trial Network", yearsLabel: "2020–2024", people: 181, status: "at_risk" },
        ],
    },
];

function buildGeneratedProject(seed: ProgramSeed, p: ProgramSeed["projects"][number]): ProjectView {
    const kpi6Final = fmtCount(p.people * 0.4);
    const kpi6aPct = Math.round((seed.kpi6aPct + ((p.people % 9) - 4)) * 10) / 10;
    const kpi12Final = fmtCount(kpi6Final * 0.74);
    const kpi12sFinal = fmtCount(kpi12Final * 0.4);
    const female = fmtCount((kpi6Final * kpi6aPct) / 100);
    const kpi6Series = yearSeries(kpi6Final);
    const kpi6aSeries = yearSeries(kpi6aPct).map((pt, i) => ({ ...pt, value: Math.round(kpi6aPct * (0.86 + i * 0.035) * 10) / 10 }));
    const kpi12Series = yearSeries(kpi12Final);
    const kpi12sSeries = yearSeries(kpi12sFinal).slice(1);
    const kpi6Target = fmtCount(kpi6Final * 0.93);
    const kpi12Target = fmtCount(kpi12Final * 1.1);

    return {
        id: p.id,
        code: p.code,
        programId: seed.id,
        programCode: seed.code,
        programName: seed.name,
        name: p.name,
        yearsLabel: p.yearsLabel,
        peopleReached: p.people,
        interviews: fmtCount(p.people * 2.5),
        formsCount: 2,
        statCards: [
            { code: "KPI 6", label: "Delivery partners trained", unit: "people", value: kpi6Final, target: kpi6Target, status: statusFor(kpi6Final, kpi6Target), trend: kpi6Series, sourceType: "survey" },
            { code: "KPI 6a", label: "% trained who are female", unit: "%", isPercent: true, value: kpi6aPct, target: 50, status: statusFor(kpi6aPct, 50), countOf: { numerator: female, denominator: kpi6Final }, trend: kpi6aSeries, sourceType: "survey" },
            { code: "KPI 12", label: "Innovations taken on", unit: "people", value: kpi12Final, target: kpi12Target, status: statusFor(kpi12Final, kpi12Target), trend: kpi12Series, sourceType: "survey" },
            { code: "KPI 12s", label: "Sustained users", unit: "people", value: kpi12sFinal, status: "on_track", trend: kpi12sSeries, sourceType: "survey" },
        ],
        series: [
            { code: "KPI 6", label: "Delivery partners trained", unit: "people", byYear: kpi6Series, sinceStart: Math.round(kpi6Final * 2.1) },
            { code: "KPI 6a", label: "% trained who are female", unit: "%", isPercent: true, byYear: kpi6aSeries, sinceStart: Math.round((kpi6aSeries.reduce((s, pt) => s + pt.value, 0) / kpi6aSeries.length) * 10) / 10 },
            { code: "KPI 12", label: "Innovations taken on", unit: "people", byYear: kpi12Series, sinceStart: Math.round(kpi12Final * 2) },
            { code: "KPI 12s", label: "Sustained users", unit: "people", byYear: kpi12sSeries, sinceStart: null },
        ],
        sexSplit: { female, male: kpi6Final - female },
        provenance: {
            interviewRecords: fmtCount(p.people * 2.5),
            distinctPeople: p.people,
            formsFeedingProject: 2,
            consentRefusalsExcluded: fmtCount(p.people * 0.03),
            lastSync: "3 Sep 2026, 06:00",
        },
        definition: {
            text: "KPI 6 counts distinct respondents registered for the programme's field service, deduplicated on their respondent key across forms and years.",
            isDemoProxy: true,
        },
    };
}

// ---------------------------------------------------------------------------
// Institution-level KPI rows (Screen 1)
// ---------------------------------------------------------------------------

const INSTITUTION_CATEGORIES: CategoryGroup[] = [
    {
        category: "Research outputs",
        kpis: [
            { code: "KPI 1", label: "Papers in Thomson-indexed journals", unit: "papers", value: 418, target: 400, status: "on_track", trend: yearSeries(418), sourceType: "survey" },
            { code: "KPI 2", label: "Papers per Internationally Recruited Staff", unit: "ratio", value: 2.6, target: 3.0, status: "at_risk", trend: [{ year: 2020, value: 2.1 }, { year: 2021, value: 2.3 }, { year: 2022, value: 2.4 }, { year: 2023, value: 2.5 }, { year: 2024, value: 2.6 }], sourceType: "admin" },
            { code: "KPI 3", label: "Open-access datasets published", unit: "datasets", value: 57, target: 50, status: "on_track", trend: yearSeries(57), sourceType: "admin" },
        ],
    },
    {
        category: "Training and capacity building",
        kpis: [
            { code: "KPI 4", label: "PhD and MSc students enrolled", unit: "students", value: 243, target: 220, status: "on_track", trend: yearSeries(243), sourceType: "admin" },
            { code: "KPI 4a", label: "% enrolled students who are female", unit: "%", isPercent: true, value: 48.1, target: 45, status: "on_track", countOf: { numerator: 117, denominator: 243 }, trend: [{ year: 2020, value: 40 }, { year: 2021, value: 43 }, { year: 2022, value: 45 }, { year: 2023, value: 47 }, { year: 2024, value: 48.1 }], sourceType: "admin" },
            { code: "KPI 6", label: "Delivery partners trained", unit: "people", value: 2331, target: 2200, status: "on_track", countOf: { numerator: 1200, denominator: 2331 }, trend: yearSeries(2331), sourceType: "survey" },
            { code: "KPI 6a", label: "% delivery partners trained who are female", unit: "%", isPercent: true, value: 51.5, target: 50, status: "on_track", countOf: { numerator: 1200, denominator: 2331 }, trend: [{ year: 2020, value: 47 }, { year: 2021, value: 48.5 }, { year: 2022, value: 49.5 }, { year: 2023, value: 50.6 }, { year: 2024, value: 51.5 }], sourceType: "survey" },
        ],
    },
    {
        category: "Product development",
        kpis: [
            { code: "KPI 10", label: "Crop Trust performance compliance rate", unit: "%", isPercent: true, value: 93, target: 95, status: "at_risk", isSnapshot: true, trend: [{ year: 2020, value: 88 }, { year: 2021, value: 90 }, { year: 2022, value: 91 }, { year: 2023, value: 92 }, { year: 2024, value: 93 }], sourceType: "admin" },
            { code: "KPI 12", label: "Innovations taken on by scaling partners", unit: "people", value: 1684, target: 2000, status: "off_track", trend: yearSeries(1684), sourceType: "survey" },
            { code: "KPI 12s", label: "— of whom sustained users", unit: "people", value: 709, status: "on_track", trend: yearSeries(709).slice(1), sourceType: "survey" },
        ],
    },
    {
        category: "Recognition and reputation",
        kpis: [
            { code: "KPI 14", label: "Active collaborations with scaling partners", unit: "collaborations", value: 57, status: "on_track", trend: yearSeries(57), sourceType: "admin" },
        ],
    },
];

// ---------------------------------------------------------------------------
// Public API
// ---------------------------------------------------------------------------

export function getInstitutionOverview(): InstitutionOverview {
    const statusCounts = INSTITUTION_CATEGORIES.flatMap((c) => c.kpis).reduce(
        (acc, kpi) => {
            if (kpi.status === "on_track") acc.onTrack += 1;
            else if (kpi.status === "at_risk") acc.atRisk += 1;
            else acc.offTrack += 1;
            return acc;
        },
        { onTrack: 0, atRisk: 0, offTrack: 0 }
    );

    const programs: ProgramCard[] = [
        { id: "dex", code: "DEX", name: "Digital Extension", projectsCount: DEX_PROJECT_CARDS.length, peopleReached: 1999, yearsLabel: "since 2020", statusCounts: { onTrack: 9, atRisk: 2, offTrack: 1 } },
        ...GENERATED_PROGRAM_SEEDS.map((seed) => ({
            id: seed.id,
            code: seed.code,
            name: seed.name,
            projectsCount: seed.projects.length,
            peopleReached: seed.projects.reduce((s, p) => s + p.people, 0),
            yearsLabel: "since 2020",
            statusCounts: seed.statusCounts,
        })),
    ];

    return {
        programsCount: programs.length,
        projectsCount: programs.reduce((s, p) => s + p.projectsCount, 0),
        dataThrough: 2024,
        lastSynced: "3 Sep 2026",
        statusCounts,
        categories: INSTITUTION_CATEGORIES,
        programs,
    };
}

export function getProgram(programId: string): ProgramView | null {
    if (programId === "dex") {
        return {
            id: "dex",
            code: "DEX",
            name: "Digital Extension",
            yearsLabel: "2020–2024",
            peopleReached: 1999,
            projects: DEX_PROJECT_CARDS,
            surveyKpis: [
                { code: "KPI 6", label: "Delivery partners trained", unit: "people", value: 632, target: 600, status: "on_track", trend: [{ year: 2020, value: 480 }, { year: 2021, value: 640 }, { year: 2022, value: 610 }, { year: 2023, value: 655 }, { year: 2024, value: 632 }], sourceType: "survey" },
                { code: "KPI 6a", label: "% delivery partners trained who are female", unit: "%", isPercent: true, value: 51.5, target: 50, status: "on_track", countOf: { numerator: 326, denominator: 632 }, trend: [{ year: 2020, value: 46 }, { year: 2021, value: 48 }, { year: 2022, value: 49.5 }, { year: 2023, value: 50.6 }, { year: 2024, value: 51.5 }], sourceType: "survey" },
                { code: "KPI 12", label: "Innovations taken on by scaling partners", unit: "people", value: 498, target: 550, status: "at_risk", trend: [{ year: 2020, value: 260 }, { year: 2021, value: 360 }, { year: 2022, value: 420 }, { year: 2023, value: 470 }, { year: 2024, value: 498 }], sourceType: "survey" },
                { code: "KPI 12s", label: "— of whom sustained users", unit: "people", value: 214, status: "on_track", trend: [{ year: 2021, value: 120 }, { year: 2022, value: 160 }, { year: 2023, value: 190 }, { year: 2024, value: 214 }], sourceType: "survey" },
            ],
            adminKpis: [
                { code: "KPI 3", label: "Open-access datasets published", unit: "datasets", value: 14, target: 12, status: "on_track", trend: yearSeries(14), sourceType: "admin" },
                { code: "KPI 14", label: "Active collaborations with scaling partners", unit: "collaborations", value: 18, status: "on_track", trend: yearSeries(18), sourceType: "admin" },
            ],
        };
    }

    const seed = GENERATED_PROGRAM_SEEDS.find((s) => s.id === programId);
    if (!seed) return null;

    const kpi6Series = yearSeries(seed.kpi6Total);
    const kpi6aSeries = yearSeries(seed.kpi6aPct).map((p, i) => ({ ...p, value: Math.round(seed.kpi6aPct * (0.87 + i * 0.03) * 10) / 10 }));
    const female = fmtCount((seed.kpi6Total * seed.kpi6aPct) / 100);
    const kpi12Total = fmtCount(seed.kpi6Total * 0.76);
    const kpi12Target = fmtCount(kpi12Total * 1.08);
    const kpi12sTotal = fmtCount(kpi12Total * 0.41);

    return {
        id: seed.id,
        code: seed.code,
        name: seed.name,
        yearsLabel: seed.yearsLabel,
        peopleReached: seed.projects.reduce((s, p) => s + p.people, 0),
        projects: seed.projects.map((p) => ({ id: p.id, code: p.code, programId: seed.id, name: p.name, yearsLabel: p.yearsLabel, peopleReached: p.people, status: p.status })),
        surveyKpis: [
            { code: "KPI 6", label: "Delivery partners trained", unit: "people", value: seed.kpi6Total, target: seed.kpi6Target, status: statusFor(seed.kpi6Total, seed.kpi6Target), trend: kpi6Series, sourceType: "survey" },
            { code: "KPI 6a", label: "% delivery partners trained who are female", unit: "%", isPercent: true, value: seed.kpi6aPct, target: 50, status: statusFor(seed.kpi6aPct, 50), countOf: { numerator: female, denominator: seed.kpi6Total }, trend: kpi6aSeries, sourceType: "survey" },
            { code: "KPI 12", label: "Innovations taken on by scaling partners", unit: "people", value: kpi12Total, target: kpi12Target, status: statusFor(kpi12Total, kpi12Target), trend: yearSeries(kpi12Total), sourceType: "survey" },
            { code: "KPI 12s", label: "— of whom sustained users", unit: "people", value: kpi12sTotal, status: "on_track", trend: yearSeries(kpi12sTotal).slice(1), sourceType: "survey" },
        ],
        adminKpis: [
            { code: "KPI 3", label: "Open-access datasets published", unit: "datasets", value: 6 + seed.projects.length, target: 8, status: statusFor(6 + seed.projects.length, 8), trend: yearSeries(6 + seed.projects.length), sourceType: "admin" },
        ],
    };
}

export function getProject(programId: string, projectId: string): ProjectView | null {
    if (programId === "dex") {
        const card = DEX_PROJECT_CARDS.find((p) => p.id === projectId);
        return card ? buildDexProject(card) : null;
    }
    const seed = GENERATED_PROGRAM_SEEDS.find((s) => s.id === programId);
    if (!seed) return null;
    const p = seed.projects.find((pr) => pr.id === projectId);
    return p ? buildGeneratedProject(seed, p) : null;
}

/** Roles allowed to see the KPI dashboard drill-down; wire into <Can> as needed. */
export const KPI_DASHBOARD_ROLES: Role[] = ["SUPER_ADMIN", "PROGRAM_ADMIN", "ME_OFFICER", "PARTICIPANT"];