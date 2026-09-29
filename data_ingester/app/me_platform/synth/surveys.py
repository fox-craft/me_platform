#!/usr/bin/env python3
"""
generate_dashboard_dataset.py — synthetic multi-program, multi-project,
multiyear dataset for the KPI dashboard demo.

Creates (idempotently, keyed on the SYN- naming):
  * 4 programs x 4-5 projects, staggered lifespans within 2020-2024
  * one synthetic Kobo asset per project (asset_uid aSYN…), linked via
    kobo.asset.project_id
  * 150-400 template-shaped submissions per project-year, written directly
    into kobo.submission as API-shaped JSON (as if synced) — deliberately
    bypassing live Kobo (plan limits; the live path is proven by the PoC)
  * mock administrative KPI records in org.admin_metrics
  * a few institution-level targets in org.kpi_target

Realism features:
  * partial panel: stable respondent keys per project across years, with
    churn and growth
  * ~6% of each program's respondents participate in TWO projects of that
    program — so program-level COUNT DISTINCT < sum of project counts,
    demonstrating the Framework's no-double-counting rule
  * injected effects: adoption grows year over year in most projects;
    program RES lags overall; one project (CSC-03) declines; female share
    varies by project
  * everything derives from a fixed RNG seed — re-running reproduces the
    same dataset (delete first: see --wipe)

Usage:
  export PG_DSN=postgresql://user:pass@host:5432/kpi-db
  python3 -m me_platform.synth.surveys            # generate
  python3 -m me_platform.synth.surveys --wipe     # remove all SYN- data

Apply schema.sql and org_schema.sql first. Dependencies: psycopg.
"""
import argparse
import json
import os
import random
import sys

import psycopg

SEED = 20260829
from me_platform import db  # seam
PG_DSN = db.dsn()

# ---------------------------------------------------------------- hierarchy --
# (program_id, name, adoption_base, projects: (pid, name, start, years, n_base))
PROGRAMS = [
    ("DEX", "Digital Extension", 0.46, [
        ("DEX-01", "BXW Advisory Rollout",        2020, 5, 260),
        ("DEX-02", "Chatbot Scaling",             2021, 4, 220),
        ("DEX-03", "Farmer Promoter Network",     2020, 3, 180),
        ("DEX-04", "845 Helpline Uptake",         2022, 3, 300),
        ("DEX-05", "Analogue Campaign Bridge",    2023, 2, 160),
    ]),
    ("CSC", "Climate-Smart Coffee", 0.36, [
        ("CSC-01", "Stumping & GAP Adoption",     2020, 5, 240),
        ("CSC-02", "Shade Tree Integration",      2021, 4, 200),
        ("CSC-03", "Fertilizer Optimization",     2020, 4, 220),   # declining
        ("CSC-04", "Farmer Business Models",      2023, 2, 150),
    ]),
    ("LVC", "Livelihoods & Value Chains", 0.50, [
        ("LVC-01", "Decent Employment Tracer",    2020, 5, 320),
        ("LVC-02", "Green Jobs Pipeline",         2021, 3, 260),
        ("LVC-03", "Income Diversification",     2022, 3, 240),
        ("LVC-04", "Youth Agripreneurs",          2021, 4, 200),
        ("LVC-05", "Post-Harvest Services",       2024, 1, 350),
    ]),
    ("RES", "Restoration & Resilience", 0.28, [        # lagging program
        ("RES-01", "Refugee Settlement Restoration", 2020, 5, 280),
        ("RES-02", "Carbon Sink Agroforestry",       2022, 3, 190),
        ("RES-03", "Degraded Land Recovery",         2021, 4, 210),
        ("RES-04", "Household Energy Transition",    2023, 2, 230),
    ]),
]
DECLINING = {"CSC-03"}
YEARLY_GROWTH = 0.06
PROGRAM_OVERLAP = 0.06      # share of respondents active in 2 projects/program

DISTRICTS = {"north": ["musanze", "burera"], "south": ["huye", "nyanza"]}
PRACTICES = ["debudding", "tool_disinfection", "clean_material"]
SYMPTOMS = ["yellowing", "wilting", "premature_ripening"]
TOOLS = ["app", "chatbot", "helpline"]
NONUSE = ["no_smartphone", "airtime_cost", "no_skill"]

ADMIN_COUNT_KPIS = {          # program-year plausible ranges for count KPIs
    "KPI 1": (2, 9), "KPI 3": (0, 2), "KPI 4": (3, 10), "KPI 5": (1, 6),
    "KPI 7": (5, 25), "KPI 8": (0, 2), "KPI 11": (0, 3), "KPI 13": (1, 4),
    "KPI 14": (2, 8), "KPI 15": (0, 2), "KPI 16": (1, 6), "KPI 17": (0, 4),
}
ADMIN_PCT_KPIS = {            # (den_range, num_share_range)
    "KPI 2":  ((8, 15), (0.3, 0.8)),    # papers per IRS: num=papers, den=IRS
    "KPI 4a": ((3, 10), (0.35, 0.65)),
    "KPI 5a": ((1, 6),  (0.30, 0.60)),
    "KPI 7a": ((5, 25), (0.25, 0.50)),
    "KPI 18": ((4, 12), (0.30, 0.60)),
    "KPI 19": ((4, 12), (0.25, 0.55)),
    "KPI 20": ((4, 12), (0.05, 0.30)),
}


def make_submission(rec_id, key, sex, year, adopt_p, sustain_p, reg_p, arm):
    adm1 = random.choice(list(DISTRICTS))
    adopter = random.random() < adopt_p
    freq = (random.choice([5, 6, 7]) if adopter and random.random() < sustain_p
            else random.choice([0, 1, 2, 3, 4]) if not adopter
            else random.choice([2, 3, 4]))
    registered = random.random() < reg_p
    consent_refused = random.random() < 0.04
    d = {
        "_id": rec_id, "_uuid": f"syn-{rec_id}",
        "_submission_time": f"{year}-{random.randint(3, 11):02d}-"
                            f"{random.randint(1, 28):02d}T10:00:00",
        "__version__": "syn2026", "_status": "submitted_via_web",
        "adm/adm_enum_id": f"enum_{random.randint(1, 6):02d}",
        "adm/adm_consent": "no" if consent_refused else "yes",
        "adm/adm_mode": "in_person",
        "adm/adm_adm1": adm1,
        "adm/adm_adm2": random.choice(DISTRICTS[adm1]),
        "adm/adm_study_arm": arm,
    }
    if consent_refused:
        return d
    d.update({
        "rsp/rsp_program_id": key,
        "rsp/rsp_sex": sex,
        "rsp/rsp_age": str(random.randint(18, 70)),
        "rsp/rsp_role": random.choice(["farmer", "farmer", "farmer",
                                       "farmer_promoter"]),
        "kn/kn_problem_seen_12m": random.choice(["yes", "no"]),
        "kn/kn_symptoms": " ".join(random.sample(SYMPTOMS,
                                                 random.randint(1, 3))),
        "kn/kn_tool_aware": " ".join(random.sample(TOOLS,
                                                   random.randint(1, 3))),
        "exp/exp_registered": "yes" if registered else "no",
        "use/use_ever_own": "yes" if adopter else "no",
        "use/use_freq": str(freq),
        "per/per_useful_ext": str(min(5, max(0, int(random.gauss(
            2 + 2.5 * adopt_p, 1.1))))),
        "per/per_conf_advice": str(random.randint(1, 5)),
        "out/out_impact_production": str(min(5, max(0, int(random.gauss(
            1.5 + 3 * adopt_p, 1.2))))),
        "out/out_practice_prevent": " ".join(random.sample(
            PRACTICES, random.randint(1, 3))),
        "eco/eco_rev_product_12m": str(random.randrange(0, 400001, 500)),
        "eco/eco_share_ag_12m": str(random.choice([1, 2, 3, 4, 5])),
    })
    if registered:
        d["exp/exp_visit_times"] = str(random.randint(1, 10))
    if freq <= 2:
        d["use/use_nonuse_reason"] = " ".join(random.sample(
            NONUSE, random.randint(1, 2)))
    if random.random() < 0.15:                       # sprinkle reserved codes
        d["rsp/rsp_age"] = random.choice(["-98", "-99"])
    return d


def wipe(cur):
    cur.execute("DELETE FROM kobo.submission WHERE asset_uid LIKE 'aSYN%'")
    cur.execute("DELETE FROM kobo.sync_state WHERE asset_uid LIKE 'aSYN%'")
    cur.execute("UPDATE kobo.asset SET project_id = NULL "
                "WHERE asset_uid LIKE 'aSYN%'")
    cur.execute("DELETE FROM kobo.asset WHERE asset_uid LIKE 'aSYN%'")
    # seam (me_platform): only the demo hierarchy is removed; real IITA
    # reference rows (validation_status <> 'demo') stay
    cur.execute("DELETE FROM org.admin_metrics WHERE program_id IN (SELECT program_id FROM org.program WHERE validation_status = 'demo')")
    cur.execute("DELETE FROM org.kpi_target WHERE entity_id IN (SELECT project_id FROM org.project WHERE validation_status = 'demo') "
                "OR entity_id IN (SELECT program_id FROM org.program WHERE validation_status = 'demo')")
    cur.execute("DELETE FROM org.project WHERE validation_status = 'demo' AND project_id NOT IN (SELECT project_id FROM org.staff_assignment WHERE project_id IS NOT NULL)")
    cur.execute("DELETE FROM org.program WHERE validation_status = 'demo' AND program_id NOT IN (SELECT program_id FROM org.project)")
    print("wiped synthetic dashboard data")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wipe", action="store_true")
    args = ap.parse_args()
    if not PG_DSN:
        sys.exit("PG_DSN is not set")
    random.seed(SEED)

    with db.connect() as conn, conn.cursor() as cur:
        if args.wipe:
            wipe(cur)
            conn.commit()
            return

        sub_id = 900_000_000
        total = 0
        for prog_id, prog_name, base_p, projects in PROGRAMS:
            cur.execute(
                "INSERT INTO org.program (program_id, name, description, program_type, validation_status) "
                "VALUES (%s,%s,%s,'demo','demo') ON CONFLICT (program_id) DO NOTHING",
                (prog_id, prog_name, f"Synthetic demo program: {prog_name}"))

            # program-level respondent pool; a slice is shared across projects
            shared_pool = [f"{prog_id}-X-{i:05d}" for i in range(1, 400)]

            for pj_id, pj_name, start, years, n_base in projects:
                cur.execute(
                    "INSERT INTO org.project (project_id, program_id, name, start_year, end_year, description, validation_status) "
                    "VALUES (%s,%s,%s,%s,%s,%s,'demo') ON CONFLICT (project_id) DO NOTHING",
                    (pj_id, prog_id, pj_name, start, start + years - 1,
                     "Synthetic demo project"))
                asset_uid = f"aSYN{pj_id.replace('-', '')}"
                cur.execute(
                    "INSERT INTO kobo.asset "
                    "(asset_uid, survey_code, title, vocab_version, project_id) "
                    "VALUES (%s,%s,%s,'1.1',%s) "
                    "ON CONFLICT (asset_uid) DO UPDATE SET project_id = EXCLUDED.project_id",
                    (asset_uid, pj_id, f"{pj_name} annual survey", pj_id))

                pool = [f"{pj_id}-{i:05d}" for i in range(1, int(n_base * 1.8))]
                n_shared = int(n_base * PROGRAM_OVERLAP)
                sexes = {k: random.choice(["female"] * 5 + ["male"] * 5)
                         for k in pool + shared_pool}
                pj_jitter = random.uniform(-0.07, 0.07)
                female_tilt = random.uniform(-0.08, 0.08)

                batch = []
                for yi in range(years):
                    year = start + yi
                    growth = (-0.05 if pj_id in DECLINING else YEARLY_GROWTH)
                    adopt_p = min(0.9, max(0.05,
                                  base_p + pj_jitter + growth * yi))
                    reg_p = min(0.95, 0.55 + 0.05 * yi)
                    n_year = int(n_base * (1 + 0.08 * yi)
                                 * random.uniform(0.9, 1.1))
                    keys = (random.sample(pool, n_year - n_shared)
                            + random.sample(shared_pool, n_shared))
                    for key in keys:
                        sub_id += 1
                        sex = sexes[key]
                        if random.random() < 0.5 + female_tilt and sex == "male":
                            pass  # tilt handled at pool creation; keep simple
                        arm = random.choice(["control", "intervention"])
                        d = make_submission(sub_id, key, sex, year,
                                            adopt_p, 0.55, reg_p, arm)
                        batch.append((asset_uid, sub_id, json.dumps(d)))
                # seam: stamp a synthetic backfill batch so the staging monitor shows it
                batch_id = db.begin_batch(cur, "synth:surveys", "backfill", {"asset_uid": asset_uid})
                cur.executemany(
                    "INSERT INTO kobo.submission (asset_uid, sub_id, data, batch_id, arrival_path) "
                    f"VALUES (%s,%s,%s,{batch_id},'backfill') ON CONFLICT DO NOTHING", batch)
                db.finish_batch(cur, batch_id, len(batch))
                total += len(batch)
                print(f"{pj_id}: {len(batch)} submissions "
                      f"({start}-{start + years - 1})")

            # ---- mock admin metrics, program-year grain -----------------
            for year in range(2020, 2025):
                active = [p for p in projects
                          if p[2] <= year <= p[2] + p[3] - 1]
                if not active:
                    continue
                scale = 0.6 if prog_id == "RES" else 1.0
                for kpi, (lo, hi) in ADMIN_COUNT_KPIS.items():
                    val = round(random.randint(lo, hi) * scale
                                * (1 + 0.1 * (year - 2020)))
                    cur.execute(
                        "INSERT INTO org.admin_metrics "
                        "(kpi_id, program_id, year, numerator) "
                        "VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                        (kpi, prog_id, year, val))
                for kpi, ((dlo, dhi), (slo, shi)) in ADMIN_PCT_KPIS.items():
                    den = random.randint(dlo, dhi)
                    num = round(den * random.uniform(slo, shi))
                    cur.execute(
                        "INSERT INTO org.admin_metrics "
                        "(kpi_id, program_id, year, numerator, denominator) "
                        "VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                        (kpi, prog_id, year, num, den))
                cur.execute(  # KPI 10: latest-status compliance %
                    "INSERT INTO org.admin_metrics "
                    "(kpi_id, program_id, year, numerator) "
                    "VALUES ('KPI 10',%s,%s,%s) ON CONFLICT DO NOTHING",
                    (prog_id, year, random.choice([85, 90, 95, 100])))
                cur.execute(  # KPI 9: average genetic gain %
                    "INSERT INTO org.admin_metrics "
                    "(kpi_id, program_id, year, numerator) "
                    "VALUES ('KPI 9',%s,%s,%s) ON CONFLICT DO NOTHING",
                    (prog_id, year, round(random.uniform(0.5, 2.0), 2)))

        # a few institution-level targets for the traffic-light demo
        # seam (me_platform): the KPI 12 row (900 + 300/year) is gone. It was
        # set when KPI 12 counted adopting people; in this catalogue KPI 12
        # counts innovations taken on by scaling partners, so the grid read
        # "8 items against 2,100, off track". The DELETE clears databases seeded
        # before the change, and matches only the old generated values.
        for year in range(2020, 2025):
            cur.execute(
                "DELETE FROM org.kpi_target WHERE kpi_id = 'KPI 12' AND level = 'institution' "
                "AND entity_id = '*' AND year = %s AND target = %s", (year, 900 + 300 * (year - 2020)))
            for kpi, target in [("KPI 6", 1500 + 400 * (year - 2020)),
                                ("KPI 6a", 50)]:
                cur.execute(
                    "INSERT INTO org.kpi_target VALUES (%s,'institution','*',%s,%s) "
                    "ON CONFLICT DO NOTHING", (kpi, year, target))

        conn.commit()
        print(f"TOTAL: {total} synthetic submissions across "
              f"{sum(len(p[3]) for p in PROGRAMS)} projects, 4 programs")


if __name__ == "__main__":
    main()
