#!/usr/bin/env python3
"""Writes the KPI framework seed (src/main/resources/seed/corev2/*.csv) that CoreV2Seeder loads on first start.

Everything is explicit and linked by code: a program's KPIs, a project's KPIs (each with the Kobo block and
question it is read from), and a project's activities. Re-run after editing the tables below:

    python3 backend/scripts/build_corev2_seed.py

kpis.csv and countries.csv are inputs kept by hand. The seed holds no performance data: targets, baselines and
outcomes come from the Kobo pipeline (`python -m kobo_pipeline demo` for synthetic data). It holds no users or
organisations either: the root tenant, roles and super admin are created by the API at startup, and the IITA
service units, partners and donors are added from the platform.
"""
import csv
import os
import random
from datetime import date

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "main", "resources", "seed", "corev2")
TODAY = date(2026, 10, 1)  # activity progress is derived from the dates as of this day
rng = random.Random(2026)

PROGRAMS = [  # code, name, summary
    ("BIOTECH", "Biotechnology", "Biotechnology and genetic improvement: genome editing, transformation and virus-resistant crops."),
    ("BREED", "Breeding", "Crop breeding across IITA's mandate crops, and the platforms that connect breeding programs."),
    ("BREED-BAN", "Banana and Plantain Breeding Program", "Breeding better bananas and plantains for Africa."),
    ("BREED-CAS", "Cassava Breeding Program", "Cassava varieties with higher yield, disease resistance and farmer-preferred traits."),
    ("BREED-COW", "Cowpea Breeding Program", "Climate-resilient, market-preferred cowpea varieties."),
    ("BREED-MZE", "Maize Improvement Program", "Improved maize for the savanna and mid-altitude zones."),
    ("BREED-SOY", "Soybean Breeding Program", "Productive, rust-tolerant soybean varieties."),
    ("BREED-YAM", "Yam Improvement Program", "Yam varieties and seed systems for West Africa."),
]

# code, name, acronym, program, start, end, budget (USD), countries (names as in countries.csv), KPIs
PROJECTS = [
    ("NEXTGEN", "NextGen Cassava Breeding, Phase 2", "NextGen Cassava", "BREED-CAS", 2018, 2027, 11_500_000,
     ["NGA", "UGA", "TZA"], ["KPI 8", "KPI 9", "KPI 7", "KPI 7a", "KPI 4"]),
    ("CASSAVA-EA", "Cassava improvement at the East African Hub", "Cassava EA", "BREED-CAS", 2025, 2028, 4_200_000,
     ["UGA", "KEN", "TZA"], ["KPI 8", "KPI 9", "KPI 6", "KPI 6a", "KPI 12"]),
    ("BBB", "Breeding Better Bananas", "BBB", "BREED-BAN", 2018, 2028, 8_900_000,
     ["UGA", "TZA"], ["KPI 8", "KPI 9", "KPI 7", "KPI 7a"]),
    ("COWPEA-NG", "Fast-tracking release and commercialization of climate-resilient cowpea varieties in Nigeria",
     "Cowpea NG", "BREED-COW", 2025, 2027, 3_100_000, ["NGA"], ["KPI 8", "KPI 9", "KPI 6", "KPI 6a"]),
    ("DRYCROPS", "AVISA → Dryland Crops (IITA leads cowpea)", "Dryland Crops", "BREED-COW", 2019, 2024, 6_400_000,
     ["BFA", "ETH", "GHA", "MLI", "NGA", "TZA"], ["KPI 8", "KPI 9", "KPI 7", "KPI 7a", "KPI 11"]),
    ("SOYIMPROVE", "Strengthening soybean crop improvement in Africa", "Soybean improvement", "BREED-SOY", 2023, 2027,
     5_300_000, ["BEN", "ETH", "GHA", "KEN", "MWI", "MLI", "NGA", "TZA", "UGA", "ZMB"],
     ["KPI 8", "KPI 9", "KPI 4", "KPI 4a", "KPI 5"]),
    ("YAMCOWPEA-JP", "Advanced utilization of yam and cowpea genetic resources under unfavourable environments",
     "Yam-cowpea genetic resources", "BREED-YAM", 2021, 2026, 2_700_000, ["NGA", "BFA", "MDG"],
     ["KPI 8", "KPI 9", "KPI 5", "KPI 5a", "KPI 7"]),
    ("GI-PPP", "CGIAR Genetic Innovations Public-Private Partnership Platform", "GI PPP", "BREED", 2023, 2027, 2_000_000,
     ["NGA"], ["KPI 13", "KPI 14", "KPI 15", "KPI 16", "KPI 17", "KPI 18"]),
    ("AFPBA-CRISPR", "African Plant Breeding Academy CRISPR Course", "AfPBA CRISPR", "BIOTECH", 2023, 2026, 1_200_000,
     ["KEN"], ["KPI 7", "KPI 7a", "KPI 4", "KPI 4a", "KPI 16"]),
    ("VIRCA", "Virus Resistant Cassava for Africa Deployment", "VIRCA", "BIOTECH", 2023, 2024, 1_800_000,
     ["KEN", "RWA"], ["KPI 1", "KPI 3", "KPI 2", "KPI 15", "KPI 12"]),
]

# KPIs fed by individually identifiable beneficiary records are sensitive (individual rows masked), the output KPIs
# donors report on are donor relevant
SENSITIVE = {"KPI 4", "KPI 4a", "KPI 5", "KPI 5a", "KPI 6", "KPI 6a", "KPI 7", "KPI 7a"}
DONOR = {"KPI 1", "KPI 3", "KPI 4", "KPI 5", "KPI 6", "KPI 7", "KPI 8", "KPI 9", "KPI 11", "KPI 12"}
COUNT_BASED = {"COUNT", "DISTINCT_COUNT"}

ACTIVITIES = {  # name, share of the budget, description; breeding projects and biotechnology differ in the 2nd
    "breeding": [
        ("Project inception and planning", 0.08, "Work plans, partner agreements and the M&E plan."),
        ("Multi-location variety trials", 0.38, "Evaluation of advanced lines across target environments."),
        ("Training and capacity building", 0.20, "Courses and degree training for national scientists and students."),
        ("Data collection and M&E", 0.14, "Survey data collection, quality assurance and reporting."),
        ("Dissemination and policy engagement", 0.20, "Variety release, seed delivery and engagement with decision makers."),
    ],
    "biotech": [
        ("Project inception and planning", 0.08, "Work plans, partner agreements and the M&E plan."),
        ("Laboratory and screenhouse evaluation", 0.38, "Transformation, editing and screening of lines."),
        ("Training and capacity building", 0.20, "Courses and degree training for scientists and students."),
        ("Data collection and M&E", 0.14, "Data collection, quality assurance and reporting."),
        ("Dissemination and policy engagement", 0.20, "Publication, regulatory engagement and outreach."),
    ],
}


def write(name, header, rows):
    with open(os.path.join(HERE, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def read(name):
    with open(os.path.join(HERE, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def kobo_uid():
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
    return "a" + "".join(rng.choice(alphabet) for _ in range(21))


def main():
    kpis = {r["code"]: r for r in read("kpis.csv")}
    countries = {r["country_code"]: r for r in read("countries.csv")}

    # kpis: keep the hand-kept columns, add the flags
    write("kpis.csv", ["code", "name", "category", "unit", "aggregation_method", "donor_relevant", "sensitive", "details"],
          [(k, r["name"], r["category"], r["unit"], r["aggregation_method"], str(k in DONOR).lower(),
            str(k in SENSITIVE).lower(), r["details"]) for k, r in kpis.items()])

    by_program = {}
    for p in PROJECTS:
        by_program.setdefault(p[3], []).extend(p[8])

    write("programs.csv", ["code", "name", "summary", "currency", "start_year", "end_year", "status"],
          [(c, n, s, "USD", min([p[4] for p in PROJECTS if p[3] == c], default=""),
            max([p[5] for p in PROJECTS if p[3] == c], default=""), "ACTIVE") for c, n, s in PROGRAMS])
    write("program_kpis.csv", ["program", "kpi"],
          [(c, k) for c, _, _ in PROGRAMS for k in sorted(set(by_program.get(c, [])), key=list(kpis).index)])

    proj_rows, pk_rows, act_rows = [], [], []
    for code, name, acr, prog, start, end, budget, ccs, kpi_codes in PROJECTS:
        regions = sorted({countries[c]["region"] for c in ccs})
        status = "COMPLETED" if end < TODAY.year else "ACTIVE"
        proj_rows.append((code, name, f"{acr} ({start}–{end})", "USD", start, end, budget, status,
                          ";".join(regions), ";".join(countries[c]["name"] for c in ccs)))
        asset = kobo_uid()
        for k in kpi_codes:
            method = kpis[k]["aggregation_method"]
            block = k.lower().replace(" ", "_")
            pk_rows.append((code, prog, k, asset, block, "" if method in COUNT_BASED else f"{block}_value",
                            "sex=rsp_sex" if method == "SUM" or method in COUNT_BASED else "",
                            f"{kpis[k]['name']} ({code})"))
        kind = "biotech" if prog == "BIOTECH" else "breeding"
        span = (end - start + 1) * 365
        offset = 0
        for i, (an, share, desc) in enumerate(ACTIVITIES[kind], 1):
            length = int(span * (0.12 if i == 1 else 0.88 / 4 + (0.1 if i in (2, 3) else 0)))
            a_start = date(start, 1, 1).toordinal() + min(offset, span - 30)
            a_end = min(a_start + length, date(end, 12, 31).toordinal())
            offset += length - (30 if i > 1 else 0)
            s, e = date.fromordinal(a_start), date.fromordinal(a_end)
            budget_a = round(budget * share, -2)
            if e < TODAY:
                st, prog_pct = "COMPLETED", 100
            elif s > TODAY:
                st, prog_pct = "PLANNED", 0
            else:
                st, prog_pct = "IN_PROGRESS", round(100 * (TODAY - s).days / max((e - s).days, 1))
            spent = 0 if st == "PLANNED" else round(budget_a * (prog_pct / 100) * rng.uniform(0.92, 1.08), -2)
            act_rows.append((code, f"{code}-A{i}", an, desc, "Project manager", s.isoformat(), e.isoformat(),
                             int(budget_a), int(spent), prog_pct, st))
    write("projects.csv", ["code", "name", "summary", "currency", "start_year", "end_year", "budget", "status",
                           "regions", "countries"], proj_rows)
    write("project_kpis.csv", ["project", "program", "kpi", "asset_uid", "block_key", "value_question",
                               "disaggregators", "local_indicator"], pk_rows)
    write("activities.csv", ["project", "code", "name", "description", "lead", "start_date", "end_date", "budget",
                             "spent", "progress", "status"], act_rows)
    print(f"{len(kpis)} KPIs, {len(PROGRAMS)} programs, {len(PROJECTS)} projects, {len(pk_rows)} project KPIs, "
          f"{len(act_rows)} activities")


if __name__ == "__main__":
    main()
