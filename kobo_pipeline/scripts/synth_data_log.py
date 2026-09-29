#!/usr/bin/env python3
"""Synthetic Kobo submissions -> me.data_log, for demos and testing `extract` without Kobo.

Submissions have the same shape and sample values as the data ingester's survey synth
(data_ingester/app/me_platform/synth/surveys.py): adm/rsp/kn/exp/use/per/out/eco groups,
a respondent panel per project, adoption that grows (or for some projects declines)
year over year, ~4% consent refusals and a sprinkle of reserved codes (-98/-99).
Each submission also carries a geopoint in its own group, location/loc_gps
("lat lon alt accuracy", plus Kobo's _geolocation [lat, lon]), scattered across Africa
around inland farming towns (adm_adm0 follows the point's country); ~3% have no fix.
A run writes about --total submissions (default 2000) shared across the projects.
scripts/extract_geom.py turns the geopoints into me.data_log.geom.

One data_log row is written per project asset (with the asset's ProjectKpi program_id), all of a project's assets in one
transaction, exactly like `python -m kobo_pipeline dump`. Assets are the project's
configured ProjectKpi asset_uids; a project with none gets a synthetic asset
aSYN<CODE>. Output is reproducible: each project's data derives from --seed and
its code only.

Standalone: needs only psycopg and PG_DSN (environment or ./.env).

  python scripts/synth_data_log.py                         # ~2000 submissions over every project, 2021-2025
  python scripts/synth_data_log.py --project PROSSIVA --total 2000
  python scripts/synth_data_log.py --from 2023 --to 2025 --dry-run
  python scripts/synth_data_log.py --out synth.json --dry-run   # save the submissions, write nothing
  python scripts/synth_data_log.py --wipe                  # soft delete every synthetic data_log
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
from pathlib import Path
from typing import Any

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

AUDITOR = "synth-data-log"
SEED = 20260829

# sample values, as in the data ingester's survey synth
ADMIN0 = "RWA"
DISTRICTS = {"north": ["musanze", "burera"], "south": ["huye", "nyanza"]}
# Survey points scatter across Africa around inland farming towns (country, lat, lon), with
# a gaussian jitter; anchors sit away from coasts and large lakes, so jittered points stay on land. adm_adm0 follows the
# anchor's country; adm1/adm2 keep the sample values and are not matched to the point.
ANCHORS = [
    ("NGA", 7.38, 3.93), ("NGA", 12.00, 8.52), ("NGA", 10.52, 7.44), ("NGA", 9.07, 7.40),
    ("NGA", 7.73, 8.52), ("NGA", 6.44, 7.50), ("NGA", 8.50, 4.55), ("NGA", 11.85, 13.16),
    ("NGA", 13.06, 5.24), ("NGA", 9.90, 8.86), ("BEN", 9.34, 2.63), ("BEN", 7.75, 2.18),
    ("GHA", 6.69, -1.62), ("GHA", 9.40, -0.84), ("GHA", 7.59, -1.94), ("CIV", 7.69, -5.03),
    ("CIV", 6.82, -5.28), ("CIV", 9.46, -5.63), ("BFA", 12.37, -1.52), ("BFA", 11.18, -4.30),
    ("MLI", 13.43, -6.26), ("MLI", 11.32, -5.67), ("NER", 13.50, 7.10), ("NER", 13.51, 2.11),
    ("SEN", 14.10, -15.55), ("SEN", 13.77, -13.67), ("SLE", 7.96, -11.74), ("LBR", 7.00, -9.47),
    ("TCD", 12.13, 15.06), ("CMR", 3.87, 11.52), ("CMR", 5.96, 10.15), ("CMR", 9.30, 13.40),
    ("CAF", 4.39, 18.56), ("COD", -4.32, 15.31), ("COD", 0.52, 25.19), ("COD", -2.95, 25.92),
    ("COD", -11.66, 27.48), ("COD", -5.90, 22.42), ("UGA", 0.56, 31.39), ("UGA", 2.78, 32.30),
    ("UGA", -0.61, 30.66), ("KEN", -1.29, 36.82), ("KEN", 1.02, 35.00), ("KEN", 0.51, 35.27),
    ("KEN", 0.05, 37.65), ("TZA", -3.37, 36.68), ("TZA", -6.16, 35.75), ("TZA", -6.82, 37.66),
    ("TZA", -8.90, 33.46), ("TZA", -5.02, 32.80), ("RWA", -1.30, 30.33), ("RWA", -2.60, 29.74),
    ("BDI", -3.43, 29.93), ("ETH", 9.03, 38.74), ("ETH", 7.67, 36.83), ("ETH", 10.33, 37.72),
    ("SSD", 4.85, 31.58), ("SDN", 13.18, 30.22), ("MWI", -13.96, 33.79), ("MWI", -15.79, 35.01),
    ("ZMB", -15.39, 28.32), ("ZMB", -14.45, 28.45), ("ZMB", -13.64, 32.65), ("MOZ", -15.12, 39.27),
    ("MOZ", -19.12, 33.48), ("ZWE", -17.83, 31.05), ("ZWE", -20.15, 28.58), ("AGO", -12.78, 15.74),
    ("AGO", -9.54, 16.34), ("MDG", -18.88, 47.51), ("ZAF", -23.90, 29.45),
]
JITTER_DEG = 0.3  # ~33 km standard deviation around an anchor, cut off at 2.5 sd
GPS_MISSING = 0.03  # share of submissions without a fix (Kobo then omits the question)
PRACTICES = ["debudding", "tool_disinfection", "clean_material"]
SYMPTOMS = ["yellowing", "wilting", "premature_ripening"]
TOOLS = ["app", "chatbot", "helpline"]
NONUSE = ["no_smartphone", "airtime_cost", "no_skill"]
ADOPTION_BASES = [0.46, 0.36, 0.50, 0.28]  # the ingester's four program baselines
YEARLY_GROWTH = 0.06
DECLINING_SHARE = 0.15                      # share of projects whose adoption falls


def load_dotenv(path: Path = Path(".env")) -> None:
    """Load KEY=VALUE lines from .env without overriding variables already set."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def geopoint(rng: random.Random) -> tuple[str, float, float, float, float]:
    """A GPS fix near a random anchor town: (country, lat, lon, altitude m, accuracy m)."""
    country, lat, lon = rng.choice(ANCHORS)
    jitter = lambda: max(-2.5 * JITTER_DEG, min(2.5 * JITTER_DEG, rng.gauss(0, JITTER_DEG)))
    return (country, round(lat + jitter(), 6), round(lon + jitter(), 6),
            round(rng.uniform(200, 2200), 1), round(rng.uniform(3, 15), 1))


def make_submission(rng: random.Random, rec_id: int, uuid: str, key: str, sex: str, year: int,
                    adopt_p: float, sustain_p: float, reg_p: float, arm: str) -> dict[str, Any]:
    adm1 = rng.choice(list(DISTRICTS))
    adopter = rng.random() < adopt_p
    freq = (rng.choice([5, 6, 7]) if adopter and rng.random() < sustain_p
            else rng.choice([0, 1, 2, 3, 4]) if not adopter
            else rng.choice([2, 3, 4]))
    registered = rng.random() < reg_p
    consent_refused = rng.random() < 0.04
    d = {
        "_id": rec_id, "_uuid": uuid,
        "_submission_time": f"{year}-{rng.randint(3, 11):02d}-{rng.randint(1, 28):02d}T10:00:00",
        "__version__": "syn2026", "_status": "submitted_via_web",
        "adm/adm_enum_id": f"enum_{rng.randint(1, 6):02d}",
        "adm/adm_consent": "no" if consent_refused else "yes",
        "adm/adm_mode": "in_person",
        "adm/adm_adm0": ADMIN0,
        "adm/adm_adm1": adm1,
        "adm/adm_adm2": rng.choice(DISTRICTS[adm1]),
        "adm/adm_study_arm": arm,
    }
    if rng.random() >= GPS_MISSING:
        d["adm/adm_adm0"], lat, lon, alt, acc = geopoint(rng)
        d["location/loc_gps"] = f"{lat} {lon} {alt} {acc}"  # Kobo geopoint: "lat lon alt accuracy"
        d["_geolocation"] = [lat, lon]                       # Kobo copies the first geopoint here
    if consent_refused:
        return d
    d.update({
        "rsp/rsp_program_id": key,
        "rsp/rsp_sex": sex,
        "rsp/rsp_age": str(rng.randint(18, 70)),
        "rsp/rsp_role": rng.choice(["farmer", "farmer", "farmer", "farmer_promoter"]),
        "kn/kn_problem_seen_12m": rng.choice(["yes", "no"]),
        "kn/kn_symptoms": " ".join(rng.sample(SYMPTOMS, rng.randint(1, 3))),
        "kn/kn_tool_aware": " ".join(rng.sample(TOOLS, rng.randint(1, 3))),
        "exp/exp_registered": "yes" if registered else "no",
        "use/use_ever_own": "yes" if adopter else "no",
        "use/use_freq": str(freq),
        "per/per_useful_ext": str(min(5, max(0, int(rng.gauss(2 + 2.5 * adopt_p, 1.1))))),
        "per/per_conf_advice": str(rng.randint(1, 5)),
        "out/out_impact_production": str(min(5, max(0, int(rng.gauss(1.5 + 3 * adopt_p, 1.2))))),
        "out/out_practice_prevent": " ".join(rng.sample(PRACTICES, rng.randint(1, 3))),
        "eco/eco_rev_product_12m": str(rng.randrange(0, 400001, 500)),
        "eco/eco_share_ag_12m": str(rng.choice([1, 2, 3, 4, 5])),
    })
    if registered:
        d["exp/exp_visit_times"] = str(rng.randint(1, 10))
    if freq <= 2:
        d["use/use_nonuse_reason"] = " ".join(rng.sample(NONUSE, rng.randint(1, 2)))
    if rng.random() < 0.15:  # sprinkle reserved codes
        d["rsp/rsp_age"] = rng.choice(["-98", "-99"])
    return d


def first_year_count(total: int, n_assets: int, years: range) -> int:
    """First-year submissions per asset so that all assets over all years (growing 8% a
    year) come to about `total`."""
    growth = sum(1 + 0.08 * yi for yi in range(len(years)))
    return max(1, round(total / (n_assets * growth)))


def project_submissions(code: str, asset_uid: str, years: range, per_year: int,
                        seed: int) -> list[dict[str, Any]]:
    """A project's submissions over `years`: a stable respondent panel sampled each
    year with churn and growth, adoption trending up (or down for a few projects)."""
    rng = random.Random(f"{seed}:{code}:{asset_uid}")
    pool = [f"{code}-{i:05d}" for i in range(1, int(per_year * 1.8))]
    sexes = {k: rng.choice(["female", "male"]) for k in pool}
    base_p = rng.choice(ADOPTION_BASES) + rng.uniform(-0.07, 0.07)
    growth = -0.05 if rng.random() < DECLINING_SHARE else YEARLY_GROWTH

    submissions = []
    for yi, year in enumerate(years):
        adopt_p = min(0.9, max(0.05, base_p + growth * yi))
        reg_p = min(0.95, 0.55 + 0.05 * yi)
        n_year = min(len(pool), int(per_year * (1 + 0.08 * yi) * rng.uniform(0.9, 1.1)))
        for key in rng.sample(pool, n_year):
            rec_id = len(submissions) + 1
            submissions.append(make_submission(
                rng, rec_id, f"syn-{asset_uid}-{rec_id}", key, sexes[key], year,
                adopt_p, 0.55, reg_p, rng.choice(["control", "intervention"])))
    return submissions


def project_assets(conn: psycopg.Connection, codes: list[str]) -> dict[tuple, dict[str, Any]]:
    """(project id, code) -> {asset_uid: program id} from its ProjectKpis, as dump reads them
    (the last ProjectKpi by KPI code wins). A project with none gets a synthetic asset and
    no program."""
    rows = conn.execute(
        """
        SELECT p.id, p.code, pk.asset_uid, pk.program_id
        FROM me.project p
        LEFT JOIN me.project_kpi pk ON pk.project_id = p.id AND pk.deleted_date IS NULL
                                    AND pk.asset_uid IS NOT NULL
        LEFT JOIN me.kpi k ON k.id = pk.kpi_id
        WHERE p.deleted_date IS NULL
          AND (cardinality(%(codes)s::text[]) = 0 OR p.code = ANY(%(codes)s::text[]))
        ORDER BY p.code, k.code
        """,
        {"codes": codes},
    ).fetchall()
    missing = set(codes) - {r["code"] for r in rows}
    if missing:
        sys.exit(f"unknown project code(s): {', '.join(sorted(missing))}")
    assets: dict[tuple, dict[str, Any]] = {}
    for r in rows:
        project = assets.setdefault((r["id"], r["code"]), {})
        if r["asset_uid"]:
            project[r["asset_uid"]] = r["program_id"]
    for (_, code), project in assets.items():
        if not project:
            project[f"aSYN{code.replace('-', '')}"] = None
    return assets


def insert_data_log(conn: psycopg.Connection, project_id, program_id, asset_uid: str,
                    submissions: list[dict[str, Any]]):
    # id is generated here: the backend generates ids in Hibernate, so there is no DB default
    return conn.execute(
        """
        INSERT INTO me.data_log (id, project_id, program_id, asset_uid, submission_count, data, deleted,
                                 created_by, created_date, last_modified_by, last_modified_date)
        VALUES (uuidv7(), %s, %s, %s, %s, %s, false, %s, now(), %s, now())
        RETURNING id
        """,
        (project_id, program_id, asset_uid, len(submissions), Jsonb(submissions), AUDITOR, AUDITOR),
    ).fetchone()["id"]


def wipe(conn: psycopg.Connection) -> None:
    """Soft delete, as the backend does: outcomes may still point at these dataset ids."""
    n = conn.execute(
        """
        UPDATE me.data_log SET deleted = true, deleted_date = now(),
                               last_modified_by = %s, last_modified_date = now()
        WHERE created_by = %s AND deleted_date IS NULL
        """,
        (AUDITOR, AUDITOR),
    ).rowcount
    print(f"wipe: {n} synthetic data_log rows soft deleted")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", action="append", dest="projects", default=[], metavar="CODE",
                    help="limit to this project (repeatable); default every project")
    ap.add_argument("--from", dest="year_from", type=int, default=2021, metavar="YEAR")
    ap.add_argument("--to", dest="year_to", type=int, default=2025, metavar="YEAR")
    ap.add_argument("--total", type=int, default=2000,
                    help="about how many submissions to write in all, shared across projects and assets "
                         "(default 2000)")
    ap.add_argument("--per-year", type=int,
                    help="instead of --total: submissions per asset in the first year, before growth")
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--dry-run", action="store_true", help="generate and report, write nothing")
    ap.add_argument("--out", metavar="FILE", help="also save the submissions as JSON {code: {asset: [...]}}")
    ap.add_argument("--wipe", action="store_true", help=f"soft delete every data_log created by {AUDITOR}")
    args = ap.parse_args(argv)
    if args.year_from > args.year_to:
        ap.error("--from is after --to")
    if args.total < 1 or (args.per_year is not None and args.per_year < 1):
        ap.error("--total and --per-year must be at least 1")

    load_dotenv()
    dsn = os.environ.get("PG_DSN")
    if not dsn:
        sys.exit("PG_DSN is not set (environment or .env)")

    with psycopg.connect(dsn, autocommit=True, row_factory=dict_row) as conn:
        if args.wipe:
            wipe(conn)
            return 0

        years = range(args.year_from, args.year_to + 1)
        generated: dict[str, dict[str, list]] = {}
        projects = project_assets(conn, args.projects)
        per_year = args.per_year or first_year_count(args.total, sum(map(len, projects.values())), years)
        for (project_id, code), assets in projects.items():
            fetched = {a: project_submissions(code, a, years, per_year, args.seed) for a in assets}
            generated[code] = fetched
            if args.dry_run:
                for asset_uid, subs in fetched.items():
                    print(f"{code}: asset {asset_uid}, {len(subs)} submissions (dry run)")
                continue
            with conn.transaction():  # a project gets all its assets or none
                for asset_uid, subs in fetched.items():
                    dataset_id = insert_data_log(conn, project_id, assets[asset_uid], asset_uid, subs)
                    print(f"{code}: asset {asset_uid} -> data_log {dataset_id} ({len(subs)} submissions)")

    if args.out:
        Path(args.out).write_text(json.dumps(generated, indent=1))
        print(f"submissions saved to {args.out}")
    total = sum(len(s) for assets in generated.values() for s in assets.values())
    verb = "generated (dry run, nothing written)" if args.dry_run else "stored"
    print(f"{len(generated)} projects, {total} synthetic submissions {verb}, {args.year_from}-{args.year_to}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
