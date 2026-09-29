"""
registers.py — synthetic register feeds for the nine simulated sources, on
IITA's real Programs and Projects, plus the expected KPI values the engine
must reproduce (the contract's "manually verified reference dataset").

Writes one CSV per feed table into seed/registers/ (loaded through
me_platform.ingest.feeds, i.e. by the same path a real connector would use)
and tests/acceptance/expected/registers_expected.csv with the institution-,
program- and project-level values per KPI and year computed independently of
the SQL, including deliberate impurities and their expected disposition.

It also writes institution- and programme-level targets for TARGET_YEARS into
org.kpi_target (needs PG_DSN), chosen from the values above so that the
dashboard's traffic light lands on a planned mix of on_track / attention_
required / off_track, with the expected light per row in
tests/acceptance/expected/registers_targets_expected.csv. Placeholders until
DRMU supplies real targets — every row is a demo target, not an IITA
commitment.

    python -m me_platform.synth.registers --seed 20260915 --from 2023 --to 2026

Volumes are sized for a convincing demo, not for load testing.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import os
import random
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal, ROUND_FLOOR, ROUND_HALF_UP


def r1(x, nd=1):
    """round half-up like PostgreSQL round(numeric, n)"""
    q = Decimal(1).scaleb(-nd)
    return float(Decimal(str(x)).quantize(q, rounding=ROUND_HALF_UP))

from me_platform.synth import reference as ref

ROOT = ref.ROOT
OUT = os.path.join(os.environ.get("ME_SEED_DIR", os.path.join(ROOT, "seed")), "registers")
EXPECTED = os.path.join(ROOT, "tests", "acceptance", "expected")

FEMALE_SHARE = {"student": 0.59, "thesis": 0.49, "trainee": 0.34}
PROPOSAL_FLAGS = {"has_gysi": 0.42, "has_climate": 0.36, "has_nutrition": 0.11}


def rand_date(rng: random.Random, year: int) -> date:
    start = date(year, 1, 1)
    return start + timedelta(days=rng.randrange(365))


def active_in(p: ref.Project, year: int) -> bool:
    return p.start_year <= year <= p.end_year


def hash_of(*parts: str) -> str:
    return hashlib.sha256("|".join(parts).encode()).hexdigest()[:24]


class Writer:
    def __init__(self):
        os.makedirs(OUT, exist_ok=True)
        os.makedirs(EXPECTED, exist_ok=True)
        self.files: dict[str, list[dict]] = defaultdict(list)

    def add(self, table: str, row: dict):
        self.files[table].append(row)

    def flush(self):
        for table, rows in self.files.items():
            cols = list(rows[0].keys())
            with open(os.path.join(OUT, f"{table}.csv"), "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=cols)
                w.writeheader()
                w.writerows(rows)
            print(f"{table:22s} {len(rows):6d} rows")


def generate(seed: int, y0: int, y1: int, targets: bool = True) -> None:
    rng = random.Random(seed)
    w = Writer()
    projects = [p for p in ref.projects() if p.end_year >= y0 and p.start_year <= y1]
    countries = [c["country_code"] for c in ref.countries()]
    aris = [o["org_id"] for o in ref.organisations("ari")]
    scalers = [o["org_id"] for o in ref.organisations("scaling_partner")] + [o["org_id"] for o in ref.organisations("private")]
    donors = [o["org_id"] for o in ref.organisations("donor")]
    universities = ["University of Ibadan", "Makerere University", "Sokoine University of Agriculture", "University of Ghana",
                    "University of Nairobi", "KNUST", "Wageningen University", "University of Bonn", "Cornell University"]
    impurities: list[dict] = []
    years = list(range(y0, y1 + 1))

    # ---- students (KPI 4/4a/5/5a): enrolled per year, thesis 2-4 years later
    sid = 0
    for y in years:
        for p in projects:
            if not active_in(p, y) or p.program_id in ("GENEBANK", "DRM"):
                continue
            for _ in range(rng.choice([0, 0, 1, 1, 2, 3])):
                sid += 1
                sex = "female" if rng.random() < FEMALE_SHARE["student"] else "male"
                degree = rng.choice(["MSc", "MSc", "PhD"])
                enrolled = rand_date(rng, y)
                accepted = ""
                if enrolled.year + (2 if degree == "MSc" else 4) <= y1 and rng.random() < 0.8:
                    accepted = (enrolled + timedelta(days=365 * (2 if degree == "MSc" else 4) + rng.randrange(120))).isoformat()
                w.add("student", {"source_record_id": f"STU-{sid:05d}", "program_id": p.program_id, "project_id": p.project_id,
                                  "degree": degree, "sex": sex, "nationality": rng.choice(p.countries or countries),
                                  "university": rng.choice(universities), "enrolled_on": enrolled.isoformat(),
                                  "thesis_accepted_on": accepted, "thesis_ref": f"TH-{sid:05d}" if accepted else ""})

    # ---- national scientists trained (KPI 7/7a) with ~8% attending twice under two projects
    aid = 0
    pool = [(f"scientist {i}", "female" if rng.random() < FEMALE_SHARE["trainee"] else "male") for i in range(1200)]
    for y in years:
        for p in projects:
            if not active_in(p, y):
                continue
            n_courses = rng.choice([0, 1, 1, 2])
            for c in range(n_courses):
                course = f"{p.acronym[:6].upper()}-{y}-{c+1}"
                for name, sex in rng.sample(pool, rng.randrange(8, 30)):
                    aid += 1
                    w.add("training_attendance", {"source_record_id": f"ATT-{aid:06d}", "program_id": p.program_id,
                                                  "project_id": p.project_id, "course_code": course,
                                                  "course_date": rand_date(rng, y).isoformat(),
                                                  "country_code": rng.choice(p.countries or countries),
                                                  "attendee_hash": hash_of(name), "attendee_role": "national_scientist",
                                                  "sex": sex, "organisation_id": ""})

    # ---- variety releases (KPI 8): a few per breeding project per year, one duplicated across two programs
    vid = 0
    for y in years:
        for p in projects:
            if not active_in(p, y) or not p.program_id.startswith("BREED") and p.program_id != "SEED":
                continue
            for _ in range(rng.choice([0, 0, 1, 1, 2])):
                vid += 1
                w.add("variety_release", {"source_record_id": f"VR-{vid:04d}", "program_id": p.program_id, "project_id": p.project_id,
                                          "variety_id": f"VAR-{vid:04d}", "variety_name": f"{(p.commodities or ['crop'])[0].title()} {y}-{vid}",
                                          "commodity_id": (p.commodities or ["cassava"])[0], "country_code": rng.choice(p.countries or countries),
                                          "released_on": rand_date(rng, y).isoformat(), "gazette_ref": f"GAZ-{y}-{vid:04d}"})
    # impurity: the same variety reported by a second program in the same year
    dup = w.files["variety_release"][-1].copy()
    dup.update(source_record_id="VR-DUP1", program_id="SEED", project_id="PROSSIVA")
    w.add("variety_release", dup)
    impurities.append({"table": "variety_release", "source_record_id": "VR-DUP1", "expected": f"duplicate_of:{dup['variety_id']}"})

    # ---- genetic gain (KPI 9): one estimate per crop programme per year
    gid = 0
    for y in years:
        for p in projects:
            if not active_in(p, y) or not p.program_id.startswith("BREED-"):
                continue
            gid += 1
            w.add("genetic_gain", {"source_record_id": f"GG-{gid:04d}", "program_id": p.program_id, "project_id": p.project_id,
                                   "commodity_id": (p.commodities or ["cassava"])[0], "year": y,
                                   "gain_pct": round(rng.uniform(0.6, 2.2), 2), "trial_count": rng.randrange(6, 40),
                                   "report_ref": f"TRIAL-{y}-{gid:04d}"})

    # ---- genebank assessment (KPI 10): one validated assessment a year, one earlier at 96%
    for i, y in enumerate(years):
        w.add("genebank_assessment", {"source_record_id": f"GB-{y}", "program_id": "GENEBANK", "assessed_on": f"{y}-06-30",
                                      "compliance_pct": 96 if i == 0 else 100, "validated": "true", "report_ref": f"CT-{y}"})

    # ---- TAAT catalogue (KPI 11) and adoptions (KPI 12)
    iid = 0
    innovations = []
    for y in years:
        for p in projects:
            if not active_in(p, y) or rng.random() > 0.35:
                continue
            iid += 1
            innovations.append((f"INN-{iid:03d}", p, y))
            w.add("taat_catalogue", {"source_record_id": f"TC-{iid:03d}", "innovation_id": f"INN-{iid:03d}",
                                     "innovation_name": f"{p.acronym} innovation {iid}", "program_id": p.program_id,
                                     "project_id": p.project_id, "catalogued_on": rand_date(rng, y).isoformat(),
                                     "catalogue_url": f"https://e-catalogs.taat-africa.org/innovation/{iid}"})
    adid = 0
    for inn, p, y in innovations:
        for partner in rng.sample(scalers, rng.choice([0, 1, 1, 2, 3])):   # same innovation, several partners → counted once
            adid += 1
            ay = min(y1, y + rng.choice([0, 1, 1, 2]))
            w.add("innovation_adoption", {"source_record_id": f"AD-{adid:04d}", "innovation_id": inn, "partner_org_id": partner,
                                          "program_id": p.program_id, "project_id": p.project_id,
                                          "adopted_on": rand_date(rng, ay).isoformat(), "agreement_ref": f"AGR-{adid:04d}"})

    # ---- collaborations (KPI 13 ARIs, KPI 14 scaling partners); one ARI under two projects
    cid = 0
    for p in projects:
        for org in rng.sample(aris, rng.choice([0, 1, 1, 2])):
            cid += 1
            s = rand_date(rng, max(y0, p.start_year))
            w.add("collaboration", {"source_record_id": f"COL-{cid:04d}", "partner_org_id": org, "partner_type": "ari",
                                    "program_id": p.program_id, "project_id": p.project_id, "start_date": s.isoformat(),
                                    "end_date": "" if rng.random() < 0.6 else (s + timedelta(days=rng.randrange(365, 1200))).isoformat(),
                                    "mou_ref": f"MOU-{cid:04d}"})
        for org in rng.sample(scalers, rng.choice([0, 1, 2])):
            cid += 1
            s = rand_date(rng, max(y0, p.start_year))
            w.add("collaboration", {"source_record_id": f"COL-{cid:04d}", "partner_org_id": org, "partner_type": "scaling_partner",
                                    "program_id": p.program_id, "project_id": p.project_id, "start_date": s.isoformat(),
                                    "end_date": "" if rng.random() < 0.5 else (s + timedelta(days=rng.randrange(365, 1000))).isoformat(),
                                    "mou_ref": f"MOU-{cid:04d}"})

    # ---- engagements (KPI 15 awards, 16 invitations, 17 policy engagements; one event reported twice)
    eid = 0
    for y in years:
        for p in projects:
            if not active_in(p, y):
                continue
            for etype, k in (("award", rng.choice([0, 0, 0, 1])), ("invitation", rng.choice([0, 1, 2, 3])),
                             ("policy_engagement", rng.choice([0, 1, 1, 2]))):
                for _ in range(k):
                    eid += 1
                    w.add("engagement", {"source_record_id": f"ENG-{eid:05d}", "engagement_type": etype,
                                         "event_id": f"EVT-{eid:05d}" if etype == "policy_engagement" else "",
                                         "program_id": p.program_id, "project_id": p.project_id,
                                         "occurred_on": rand_date(rng, y).isoformat(),
                                         "country_code": rng.choice(p.countries or countries),
                                         "counterpart": {"award": "Awarding body", "invitation": "Conference host",
                                                         "policy_engagement": "Ministry of Agriculture"}[etype],
                                         "staff_id": "", "evidence_ref": f"EV-{eid:05d}"})
    last_pe = [r for r in w.files["engagement"] if r["engagement_type"] == "policy_engagement"][-1].copy()
    last_pe["source_record_id"] = "ENG-DUP1"
    w.add("engagement", last_pe)
    impurities.append({"table": "engagement", "source_record_id": "ENG-DUP1", "expected": f"duplicate_of:{last_pe['event_id']}"})

    # ---- proposals (KPI 18/19/20)
    pid = 0
    for y in years:
        for p in projects:
            if not active_in(p, y):
                continue
            for _ in range(rng.choice([0, 1, 1, 2, 3])):
                pid += 1
                status = rng.choices(["approved", "rejected", "submitted", "withdrawn"], [55, 30, 10, 5])[0]
                submitted = rand_date(rng, y)
                decided = (submitted + timedelta(days=rng.randrange(30, 200))) if status in ("approved", "rejected") else None
                if decided and decided.year > y1:
                    decided = date(y1, 12, 31)
                w.add("proposal", {"source_record_id": f"PROP-{pid:05d}", "program_id": p.program_id, "project_id": p.project_id,
                                   "donor_org_id": rng.choice(p.donors or donors), "submitted_on": submitted.isoformat(),
                                   "decided_on": decided.isoformat() if decided else "", "status": status,
                                   "has_gysi": str(rng.random() < PROPOSAL_FLAGS["has_gysi"]).lower(),
                                   "has_climate": str(rng.random() < PROPOSAL_FLAGS["has_climate"]).lower(),
                                   "has_nutrition": str(rng.random() < PROPOSAL_FLAGS["has_nutrition"]).lower(),
                                   "amount_usd": rng.randrange(200_000, 6_000_000, 10_000)})
    # impurity: a proposal decided before it was submitted
    bad = w.files["proposal"][-1].copy()
    bad.update(source_record_id="PROP-BAD1", submitted_on=f"{y1}-09-01", decided_on=f"{y1}-03-01", status="approved")
    w.add("proposal", bad)
    impurities.append({"table": "proposal", "source_record_id": "PROP-BAD1", "expected": "flagged:decided_before_submitted"})

    w.flush()
    with open(os.path.join(EXPECTED, "registers_impurities.csv"), "w", newline="") as f:
        dw = csv.DictWriter(f, fieldnames=["table", "source_record_id", "expected"])
        dw.writeheader(); dw.writerows(impurities)
    expected = write_expected(w.files, years)
    if targets:
        write_targets(expected, seed)


def write_expected(files: dict[str, list[dict]], years: list[int]) -> None:
    """Institution / program / project values per KPI and year, computed from
    the generated rows with the same rules as ssv.kpi_feed_values but
    independently in Python. Same shape as the view."""
    rows = []

    def levels(r):
        return [("institution", "", ""), ("program", r["program_id"], ""), ("project", r["program_id"], r.get("project_id", ""))]

    def yr(field):
        return lambda r: int(r[field][:4]) if r.get(field) else None

    def distinct(key, flag=None):
        def fn(items):
            ents = {r[key] for r in items}
            if flag is None:
                return len(ents), None
            f = {r[key] for r in items if flag(r)}
            return len(f), len(ents)
        return fn

    def emit_g(kpi, table, year_of, fn, pred=lambda r: True):
        g = defaultdict(list)
        for r in files.get(table, []):
            if not pred(r):
                continue
            y = year_of(r)
            if y is None:
                continue
            for level, prog, proj in levels(r):
                if level == "project" and not proj:
                    continue
                g[(level, prog, proj, y)].append(dict(r, _year=y))
        for (level, prog, proj, y), items in g.items():
            num, den = fn(items)
            if den is None:
                value = num
            elif kpi == "KPI 9":
                value = r1(Decimal(str(num)) / Decimal(str(den)), 2) if den else None
            else:
                value = r1(Decimal(100) * Decimal(str(num)) / Decimal(str(den)), 1) if den else None
            rows.append({"kpi_id": kpi, "level": level, "program_id": prog, "project_id": proj, "year": y,
                         "numerator": num, "denominator": "" if den is None else den, "value": value})

    female = lambda r: r["sex"] == "female"
    emit_g("KPI 4", "student", yr("enrolled_on"), distinct("source_record_id"))
    emit_g("KPI 4a", "student", yr("enrolled_on"), distinct("source_record_id", female))
    emit_g("KPI 5", "student", yr("thesis_accepted_on"), distinct("source_record_id"))
    emit_g("KPI 5a", "student", yr("thesis_accepted_on"), distinct("source_record_id", female))
    emit_g("KPI 7", "training_attendance", yr("course_date"), distinct("attendee_hash"))
    emit_g("KPI 7a", "training_attendance", yr("course_date"), distinct("attendee_hash", female))
    emit_g("KPI 8", "variety_release", yr("released_on"), distinct("variety_id"))
    emit_g("KPI 9", "genetic_gain", lambda r: int(r["year"]),
           lambda items: (sum(float(r["gain_pct"]) * int(r["trial_count"]) for r in items), sum(int(r["trial_count"]) for r in items)))
    emit_g("KPI 11", "taat_catalogue", yr("catalogued_on"), distinct("innovation_id"))
    emit_g("KPI 12", "innovation_adoption", yr("adopted_on"), distinct("innovation_id"))
    emit_g("KPI 15", "engagement", yr("occurred_on"), lambda items: (len(items), None), lambda r: r["engagement_type"] == "award")
    emit_g("KPI 16", "engagement", yr("occurred_on"), lambda items: (len(items), None), lambda r: r["engagement_type"] == "invitation")
    emit_g("KPI 17", "engagement", yr("occurred_on"), distinct("event_id"), lambda r: r["engagement_type"] == "policy_engagement")
    for kpi, flag in (("KPI 18", "has_gysi"), ("KPI 19", "has_climate"), ("KPI 20", "has_nutrition")):
        emit_g(kpi, "proposal", lambda r: int((r["decided_on"] or r["submitted_on"])[:4]),
               lambda items, flag=flag: (sum(1 for r in items if r[flag] == "true"), len(items)), lambda r: r["status"] == "approved")
    # KPI 13/14: active-in-year collaborations
    for kpi, ptype, key in (("KPI 13", "ari", "partner_org_id"), ("KPI 14", "scaling_partner", "source_record_id")):
        g = defaultdict(set)
        for r in files.get("collaboration", []):
            if r["partner_type"] != ptype:
                continue
            s, e = int(r["start_date"][:4]), int(r["end_date"][:4]) if r["end_date"] else 9999
            for y in years:
                if s <= y <= e:
                    for level, prog, proj in levels(r):
                        if level == "project" and not proj:
                            continue
                        g[(level, prog, proj, y)].add(r[key])
        for (level, prog, proj, y), ents in g.items():
            rows.append({"kpi_id": kpi, "level": level, "program_id": prog, "project_id": proj, "year": y,
                         "numerator": len(ents), "denominator": "", "value": len(ents)})
    # KPI 10: latest validated assessment on or before year end
    ga = sorted(files.get("genebank_assessment", []), key=lambda r: r["assessed_on"])
    for y in years:
        latest = [r for r in ga if r["assessed_on"] <= f"{y}-12-31" and r["validated"] == "true"]
        if latest:
            v = float(latest[-1]["compliance_pct"])
            rows.append({"kpi_id": "KPI 10", "level": "program", "program_id": "GENEBANK", "project_id": "", "year": y,
                         "numerator": v, "denominator": "", "value": v})
            rows.append({"kpi_id": "KPI 10", "level": "institution", "program_id": "", "project_id": "", "year": y,
                         "numerator": v, "denominator": "", "value": v})

    path = os.path.join(EXPECTED, "registers_expected.csv")
    with open(path, "w", newline="") as f:
        dw = csv.DictWriter(f, fieldnames=["kpi_id", "level", "program_id", "project_id", "year", "numerator", "denominator", "value"])
        dw.writeheader()
        dw.writerows(sorted(rows, key=lambda r: (r["kpi_id"], r["level"], r["program_id"], r["project_id"], r["year"])))
    print(f"expected values: {len(rows)} rows -> {path}")
    return rows


# -----------------------------------------------------------------------------
# Targets. The dashboard's traffic light (0009_mart.sql) is
#   value >= 0.9 * target -> on_track; value >= 0.7 * target -> attention_
#   required; else off_track
# so a target is picked backwards from the value the engine will compute, in
# the band we want that row to show. Decimal throughout, because the view does
# this arithmetic in numeric and a float would disagree on the boundaries.
# -----------------------------------------------------------------------------
TARGET_YEARS = (2025, 2026)
TARGET_LEVELS = ("institution", "program")
BAND_MIX = (("on_track", 0.60), ("attention_required", 0.25), ("off_track", 0.15))
# org.kpi.unit = '%': a target above 100 would be nonsense (nobody plans for
# 139 % genebank compliance), so these are capped. A KPI already near 100 can
# then only be on_track, which is the honest reading.
PERCENT_KPIS = {"KPI 4a", "KPI 5a", "KPI 7a", "KPI 10", "KPI 18", "KPI 19", "KPI 20"}
PERCENT_CAP = Decimal(100)

D90 = Decimal("0.9")
D70 = Decimal("0.7")


def status_of(value: Decimal, target: Decimal) -> str:
    """The CASE in ssv.kpi_dashboard, in Python."""
    if value >= D90 * target:
        return "on_track"
    if value >= D70 * target:
        return "attention_required"
    return "off_track"


def _floor(x: Decimal) -> int:
    return int(x.to_integral_value(rounding=ROUND_FLOOR))


def _bounds(value: Decimal, band: str):
    """Half-open target range that puts `value` in `band`: (lo, hi), hi=None
    for the unbounded side. Bounds are inclusive."""
    if band == "on_track":
        return Decimal("0.01"), value / D90
    if band == "attention_required":
        return value / D90, value / D70          # lo exclusive, handled by callers
    return value / D70, None                      # lo exclusive


def _pick_int(value: Decimal, band: str, rng: random.Random, cap: Decimal | None = None):
    """An integer target, or None when `band` is unreachable — for a count of
    1 or 2 no integer target yields amber, which is a property of the
    thresholds, not a bug."""
    v = int(value)
    if v <= 0:
        return 1 if band == "off_track" else None
    if band == "on_track":
        hi = _floor(Decimal(v) / D90)
        lo = max(1, _floor(Decimal(v) * Decimal("0.8")))
    elif band == "attention_required":
        lo = _floor(Decimal(v) / D90) + 1
        hi = _floor(Decimal(v) / D70)
    else:
        lo = _floor(Decimal(v) / D70) + 1
        hi = max(lo, _floor(Decimal(v) * 2))
    if cap is not None:
        hi = min(hi, int(cap))
    if lo > hi or hi < 1:
        return None
    return Decimal(rng.randint(max(1, lo), hi))


def _pick_dec(value: Decimal, band: str, rng: random.Random, nd: int, cap: Decimal | None = None):
    """A target rounded to `nd` places. Quantising can push the target over a
    threshold, so the result is nudged by one step until the band holds."""
    if value <= 0:
        return Decimal(1) if band == "off_track" else None
    step = Decimal(1).scaleb(-nd)
    lo, hi = _bounds(value, band)
    if band == "on_track":
        lo = value * Decimal("0.8")
    elif band == "off_track":
        hi = value / Decimal("0.5")
    if cap is not None:
        hi = min(hi, cap)
        if lo >= hi:
            return None
    span = hi - lo
    t = (lo + span * Decimal(str(rng.random()))).quantize(step, rounding=ROUND_HALF_UP)
    for _ in range(4):
        if t > 0 and (cap is None or t <= cap) and status_of(value, t) == band:
            return t
        t += step if band != "on_track" else -step
    return None


def plan_targets(expected: list[dict], seed: int) -> list[dict]:
    """One target per institution/programme KPI-year of TARGET_YEARS, with the
    traffic light it will produce.

    Not every row can take every light: with an integer target no count of 1 or
    2 can be amber, because floor(v/0.9) < ceil(v/0.7) there. So each row's
    reachable bands are worked out first and the BAND_MIX shares are then filled
    as quotas, most-constrained rows first — which lands on the wanted mix as
    closely as the arithmetic allows, instead of drifting the way independent
    per-row draws do. The light recorded is always the one status_of() gives for
    the target actually chosen."""
    rng = random.Random(seed ^ 0x7A46)
    bands = [b for b, _ in BAND_MIX]

    candidates = []
    for r in sorted(expected, key=lambda r: (r["kpi_id"], r["level"], r["program_id"], r["year"])):
        if r["level"] not in TARGET_LEVELS or int(r["year"]) not in TARGET_YEARS:
            continue
        if r.get("project_id"):
            continue
        if r["value"] in (None, ""):
            continue
        entity = "*" if r["level"] == "institution" else r["program_id"]
        if not entity:
            continue
        value = Decimal(str(r["value"]))
        integral = r["denominator"] in ("", None) and value == value.to_integral_value()
        nd = 2 if r["kpi_id"] == "KPI 9" else 1
        cap = PERCENT_CAP if r["kpi_id"] in PERCENT_KPIS else None
        options = {}
        for band in bands:
            t = (_pick_int(value, band, rng, cap) if integral
                 else _pick_dec(value, band, rng, nd, cap))
            if t is not None and status_of(value, t) == band:
                options[band] = t
        if not options:
            continue
        candidates.append({"kpi_id": r["kpi_id"], "level": r["level"], "entity_id": entity,
                           "year": int(r["year"]), "value": value, "options": options})

    # quotas are filled per level, not once across the whole set: the
    # institution grid is 38 of 421 rows and is the first screen of the demo,
    # so it has to carry the mix itself rather than take what the programme
    # rows leave over
    rows = []
    for level in TARGET_LEVELS:
        rows += _allocate([c for c in candidates if c["level"] == level], bands)
    return rows


def _allocate(candidates: list[dict], bands: list[str]) -> list[dict]:
    """Fill the BAND_MIX shares over `candidates`, most-constrained first, so a
    row that can only be green does not spend the green quota of a row that had
    a choice."""
    n = len(candidates)
    quota = {b: int(round(share * n)) for b, share in BAND_MIX}
    order = sorted(candidates, key=lambda c: (len(c["options"]), c["kpi_id"], c["level"], c["entity_id"], c["year"]))
    rows = []
    for c in order:
        band = max(c["options"], key=lambda b: (quota[b], -bands.index(b)))
        quota[band] -= 1
        target = c["options"][band]
        rows.append({"kpi_id": c["kpi_id"], "level": c["level"], "entity_id": c["entity_id"],
                     "year": c["year"], "value": c["value"], "target": target,
                     "status": status_of(c["value"], target)})
    return rows


def write_targets(expected: list[dict], seed: int) -> None:
    rows = plan_targets(expected, seed)
    path = os.path.join(EXPECTED, "registers_targets_expected.csv")
    with open(path, "w", newline="") as f:
        dw = csv.DictWriter(f, fieldnames=["kpi_id", "level", "entity_id", "year", "value", "target", "status"])
        dw.writeheader()
        for r in sorted(rows, key=lambda r: (r["kpi_id"], r["level"], r["entity_id"], r["year"])):
            dw.writerow({k: r[k] for k in ("kpi_id", "level", "entity_id", "year", "value", "target", "status")})
    mix = defaultdict(int)
    for r in rows:
        mix[r["status"]] += 1
    n = len(rows) or 1
    share = "  ".join(f"{s.split('_')[0]} {mix[s]} ({100 * mix[s] / n:.0f}%)"
                      for s in ("on_track", "attention_required", "off_track"))
    print(f"targets: {len(rows)} rows -> {path}\n  {share}")

    if not os.environ.get("PG_DSN"):
        print("  PG_DSN not set — org.kpi_target not written")
        return
    from me_platform import db
    kpis = sorted({r["kpi_id"] for r in rows})
    with db.connect() as conn, conn.cursor() as cur:
        # only this generator's own rows: the publication targets seeded by
        # seed/publications (KPI 1-3) are left alone
        cur.execute("DELETE FROM org.kpi_target WHERE kpi_id = ANY(%s) AND level = ANY(%s) AND year = ANY(%s)",
                    (kpis, list(TARGET_LEVELS), list(TARGET_YEARS)))
        cur.executemany(
            "INSERT INTO org.kpi_target (kpi_id, level, entity_id, year, target) VALUES (%s,%s,%s,%s,%s) "
            "ON CONFLICT (kpi_id, level, entity_id, year) DO UPDATE SET target = EXCLUDED.target",
            [(r["kpi_id"], r["level"], r["entity_id"], r["year"], r["target"]) for r in rows])
        conn.commit()
    print(f"  {len(rows)} rows written to org.kpi_target ({len(kpis)} KPIs, {TARGET_YEARS[0]}-{TARGET_YEARS[-1]})")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, default=20260915)
    ap.add_argument("--from", dest="y0", type=int, default=2023)
    ap.add_argument("--to", dest="y1", type=int, default=2026)
    ap.add_argument("--no-targets", dest="targets", action="store_false",
                    help="skip org.kpi_target (CSV feeds and expected values only)")
    a = ap.parse_args()
    generate(a.seed, a.y0, a.y1, a.targets)


if __name__ == "__main__":
    main()
