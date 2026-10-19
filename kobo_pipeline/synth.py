"""Operation 0 (demo and test deployments): synthetic performance data, generated at the data_log level.

Instead of pulling submissions from Kobo, this writes what a Kobo dump would hold: one data_log per project
asset whose submissions are laid out the way the project's ProjectKpis read them. Each submission

  - answers the question "kpi" with the code of the KPI it reports on (one KPI per submission, like the
    program and project it belongs to), and fills in only that KPI's block: the ProjectKpi's block key and
    value question, plus the consent, admin area (adm0 / adm_region / adm1 / adm2), sex and location
    questions the seeded ProjectKpis map;
  - has a submission time in a quarter the project is active, in one of the project's countries.

Then the rest of the pipeline runs as on real data: `geom` explodes the dumps into submission rows (the map;
`kpi` answer -> kpi_id), `extract` turns the blocks into outcomes. Targets and baselines are written here,
chosen from the outcomes the generated data produces so that dashboards land on a mix of on-track / off-track.

Everything written carries the auditor SYNTH_AUDITOR so `wipe` (and every re-run) removes exactly it. The
projects and ProjectKpis come from the database (the backend's seed); a project without ProjectKpis gets nothing.
"""
from __future__ import annotations

import logging
import random
import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

import psycopg

from kobo_pipeline import db
from kobo_pipeline.extract import KpiSource, aggregate, build_frame

log = logging.getLogger(__name__)

SYNTH_AUDITOR = "synth"

# country -> (region, [(adm1, lat, lon, [adm2, ...])]), names as the framework's countries.csv and outcomes use them
ADMIN: dict[str, tuple[str, list[tuple[str, float, float, list[str]]]]] = {
    "Nigeria": ("West Africa", [("Oyo", 7.85, 3.93, ["Ibadan North", "Ogbomosho"]), ("Kano", 12.00, 8.52, ["Dala", "Nassarawa"]),
                                ("Benue", 7.34, 8.74, ["Makurdi", "Gboko"])]),
    "Uganda": ("East Africa", [("Wakiso", 0.40, 32.46, ["Entebbe", "Kira"]), ("Gulu", 2.77, 32.30, ["Gulu City", "Omoro"]),
                               ("Mbarara", -0.61, 30.65, ["Kashari", "Rwampara"])]),
    "Tanzania": ("East Africa", [("Morogoro", -6.82, 37.66, ["Kilosa", "Mvomero"]), ("Mwanza", -2.52, 32.90, ["Ilemela", "Nyamagana"]),
                                 ("Arusha", -3.37, 36.68, ["Meru", "Arumeru"])]),
    "Kenya": ("East Africa", [("Kiambu", -1.17, 36.83, ["Thika", "Ruiru"]), ("Kisumu", -0.09, 34.77, ["Kisumu East", "Nyando"]),
                              ("Nakuru", -0.30, 36.07, ["Njoro", "Molo"])]),
    "Rwanda": ("Central Africa", [("Kigali", -1.95, 30.06, ["Gasabo", "Kicukiro"]), ("Huye", -2.60, 29.74, ["Tumba", "Ngoma"]),
                                  ("Musanze", -1.50, 29.63, ["Muhoza", "Cyuve"])]),
    "Burkina Faso": ("Sahel", [("Hauts-Bassins", 11.18, -4.30, ["Houet", "Kénédougou"]), ("Centre", 12.37, -1.52, ["Kadiogo", "Ouagadougou"]),
                               ("Boucle du Mouhoun", 12.25, -3.47, ["Mouhoun", "Nayala"])]),
    "Ethiopia": ("East Africa", [("Oromia", 8.54, 39.27, ["Jimma", "Adama"]), ("Amhara", 11.35, 37.97, ["Bahir Dar Zuria", "Gondar"]),
                                 ("SNNPR", 6.84, 37.75, ["Hawassa", "Arba Minch"])]),
    "Ghana": ("West Africa", [("Northern", 9.40, -0.84, ["Tamale", "Savelugu"]), ("Ashanti", 6.75, -1.52, ["Kumasi", "Ejisu"]),
                              ("Volta", 6.60, 0.47, ["Ho", "Hohoe"])]),
    "Mali": ("Sahel", [("Sikasso", 11.32, -5.67, ["Kadiolo", "Bougouni"]), ("Ségou", 13.44, -6.26, ["Ségou", "Baraoueli"]),
                       ("Koulikoro", 12.86, -7.56, ["Kati", "Dioila"])]),
    "Benin": ("West Africa", [("Borgou", 9.67, 2.65, ["Parakou", "Tchaourou"]), ("Atlantique", 6.59, 2.15, ["Abomey-Calavi", "Ouidah"]),
                              ("Collines", 8.00, 2.20, ["Savalou", "Dassa-Zoumè"])]),
    "Malawi": ("Southern Africa", [("Lilongwe", -13.98, 33.78, ["Lilongwe Rural", "Dowa"]), ("Mzimba", -11.90, 33.60, ["Mzuzu", "Embangweni"]),
                                   ("Blantyre", -15.79, 35.00, ["Chiradzulu", "Thyolo"])]),
    "Zambia": ("Southern Africa", [("Lusaka", -15.41, 28.29, ["Chongwe", "Kafue"]), ("Eastern", -13.63, 32.65, ["Chipata", "Petauke"]),
                                   ("Northern", -10.21, 31.18, ["Kasama", "Mbala"])]),
    "Madagascar": ("East Africa", [("Analamanga", -18.91, 47.52, ["Antananarivo", "Ankazobe"]),
                                   ("Vakinankaratra", -19.87, 46.97, ["Antsirabe", "Betafo"]),
                                   ("Atsinanana", -18.15, 49.40, ["Toamasina", "Brickaville"])]),
}


@dataclass
class SynthReport:
    projects: dict[str, int] = field(default_factory=dict)  # project code -> submissions
    targets: int = 0
    skipped: dict[str, str] = field(default_factory=dict)   # project code -> why nothing was generated

    @property
    def submissions(self) -> int:
        return sum(self.projects.values())


def quarters(start_year: int, end_year: int, until: date) -> list[tuple[int, int]]:
    """(year, quarter) from the start of start_year up to the quarter `until` falls in."""
    last = (until.year, (until.month - 1) // 3 + 1)
    return [(y, q) for y in range(start_year, end_year + 1) for q in (1, 2, 3, 4) if (y, q) <= last]


def _answer(src: KpiSource, rng: random.Random, year_index: int) -> str | float | int | None:
    """The block's value question answer for one submission, shaped for the KPI's aggregation method."""
    drift = 1 + 0.05 * year_index
    match src.method:
        case "SUM":
            return rng.randint(1, 4)
        case "AVERAGE" | "WEIGHTED_AVERAGE":
            return round(rng.uniform(0.6, 2.2) * drift, 2)
        case "RATIO":
            return round(rng.uniform(0.8, 2.5) * drift, 2)
        case "PERCENTAGE":
            return "yes" if rng.random() < min(0.85, 0.40 + 0.06 * year_index) else "no"
        case "LATEST":
            return round(rng.uniform(88, 100), 1)
        case _:  # COUNT / DISTINCT_COUNT have no value question
            return None


def make_submissions(pks: list[dict[str, Any]], countries: list[str], years: tuple[int, int], until: date,
                     rng: random.Random, scale: float = 1.0, first_id: int = 1) -> list[dict[str, Any]]:
    """Submissions of one project asset: per quarter, country, admin 1 area and KPI a handful of them."""
    sources = [(pk, KpiSource.from_project_kpi(pk)) for pk in pks]
    out: list[dict[str, Any]] = []
    sid = first_id
    for qi, (year, quarter) in enumerate(quarters(years[0], years[1], until)):
        q_start = date(year, 3 * quarter - 2, 1)
        q_end = min(date(year + (quarter == 4), (3 * quarter) % 12 + 1, 1) - timedelta(days=1), until)
        span = max((q_end - q_start).days, 1)
        for country in countries:
            if country not in ADMIN:
                continue
            region, areas = ADMIN[country]
            for adm1, lat, lon, adm2s in areas:
                for pk, src in sources:
                    # shares need more answers per cell than counts to be stable
                    n = max(1, round(rng.randint(2, 5) * (4 if src.method == "PERCENTAGE" else 1) * scale
                                     * (1 + 0.04 * qi)))
                    for _ in range(n):
                        when = datetime.combine(q_start + timedelta(days=rng.randrange(span + 1)),
                                                datetime.min.time(), tzinfo=timezone.utc) + timedelta(
                            seconds=rng.randrange(8 * 3600, 17 * 3600))
                        sub: dict[str, Any] = {
                            "_id": sid, "_uuid": str(uuid.UUID(int=rng.getrandbits(128), version=4)),
                            "_submission_time": when.strftime("%Y-%m-%dT%H:%M:%S"),
                            "__version__": "synth1", "_status": "submitted_via_web",
                            "kpi": pk["kpi_code"],
                            "adm/consent": "no" if rng.random() < 0.04 else "yes",
                            "adm/adm0": country, "adm/adm_region": region, "adm/adm1": adm1,
                            "adm/adm2": rng.choice(adm2s),
                            "rsp/rsp_sex": "female" if rng.random() < 0.45 else "male",
                        }
                        if rng.random() > 0.03:  # a few submissions without a GPS fix
                            glat = round(lat + rng.uniform(-0.25, 0.25), 6)
                            glon = round(lon + rng.uniform(-0.25, 0.25), 6)
                            sub["location/loc_gps"] = f"{glat} {glon} {round(rng.uniform(200, 1800), 1)} {round(rng.uniform(3, 15), 1)}"
                            sub["_geolocation"] = [glat, glon]
                        block = pk["block_key"]
                        sub[f"{block}/{block}_ref"] = sub["_uuid"]  # marks the block answered, also for count KPIs
                        value = _answer(src, rng, year - years[0])
                        if value is not None and pk["value_question"]:
                            sub[f"{block}/{pk['value_question']}"] = value
                        out.append(sub)
                        sid += 1
    return out


def _round_for(method: str, value: float) -> Decimal:
    if method in ("SUM", "COUNT", "DISTINCT_COUNT"):
        return Decimal(max(1, round(value)))
    if method in ("PERCENTAGE", "LATEST"):
        return Decimal(str(round(min(value, 100), 2)))
    return Decimal(str(round(value, 4)))


def targets_and_baselines(pk: dict[str, Any], submissions: list[dict[str, Any]], years: tuple[int, int],
                          until: date, rng: random.Random) -> list[dict[str, Any]]:
    """TARGET rows for each total (admin cell, period) the data produces, and a BASELINE for the year before
    the first. A target is the outcome scaled by a factor that makes about 60% of cells on track. Quarters
    of the last year still ahead get a target from the cell's latest outcome."""
    src = KpiSource.from_project_kpi(pk)
    outcomes = aggregate(build_frame(submissions, src), src)
    totals = outcomes[outcomes["disaggregate"].map(lambda d: not d)]
    rows: list[dict[str, Any]] = []
    for (admin0, region, admin1), cell in totals.groupby(["admin0_en", "region", "admin1_en"], dropna=False, sort=True):
        cell = cell.sort_values(["period_year", "period_quarter"])
        first_year = int(cell["period_year"].iloc[0])
        first = cell[cell["period_year"] == first_year]["value"].astype(float).mean()
        base = {"kpi_id": pk["kpi_id"], "program_id": pk["program_id"], "project_id": pk["project_id"],
                "admin0_en": admin0, "region": region, "admin1_en": admin1, "disaggregate": {}, "period_month": None}
        rows.append({**base, "type": "BASELINE", "period_year": first_year - 1, "period_quarter": None,
                     "value": _round_for(src.method, first * 0.75)})
        last_value, last = float(cell["value"].iloc[-1]), (int(cell["period_year"].iloc[-1]), str(cell["period_quarter"].iloc[-1]))
        for r in cell.itertuples():
            factor = rng.choices([0.9, 0.97, 1.05, 1.15], [3, 3, 3, 1])[0]
            rows.append({**base, "type": "TARGET", "period_year": int(r.period_year), "period_quarter": r.period_quarter,
                         "value": _round_for(src.method, float(r.value) * factor)})
        for y, q in quarters(last[0], years[1], date(years[1], 12, 31)):
            if (y, f"Q{q}") > last:
                rows.append({**base, "type": "TARGET", "period_year": y, "period_quarter": f"Q{q}",
                             "value": _round_for(src.method, last_value * 1.1)})
    return rows


def synthesize(conn: psycopg.Connection, project_codes: list[str] | None = None, years: tuple[int, int] = (2023, 2026),
               until: date | None = None, seed: int = 20261019, scale: float = 1.0,
               dry_run: bool = False) -> SynthReport:
    """Replace the synthetic data of the selected projects with freshly generated submissions, in one
    transaction per project. Projects are those with Kobo-configured ProjectKpis, limited to their active years."""
    until = until or date.today()
    report = SynthReport()
    by_project: dict[Any, list[dict[str, Any]]] = {}
    for pk in db.project_kpis(conn, project_codes):
        by_project.setdefault(pk["project_id"], []).append(pk)
    meta = db.project_synth_meta(conn, list(by_project))

    for project_id, pks in by_project.items():
        code = pks[0]["project_code"]
        info = meta[project_id]
        start = max(years[0], info["start_year"] or years[0])
        end = min(years[1], info["end_year"] or years[1])
        if start > end or (start, 1) > (until.year, (until.month - 1) // 3 + 1):
            report.skipped[code] = f"not active in {years[0]}-{years[1]}"
            continue
        rng = random.Random(f"{seed}:{code}")
        assets = {}
        for pk in pks:
            assets.setdefault(pk["asset_uid"], []).append(pk)
        try:
            with conn.transaction():
                db.wipe_synthetic(conn, project_id)
                total = 0
                for asset_uid, asset_pks in assets.items():
                    subs = make_submissions(asset_pks, info["countries"], (start, end), until, rng, scale)
                    if not subs:
                        report.skipped[code] = "no submissions (no known country in the project's areas)"
                        continue
                    total += len(subs)
                    if dry_run:
                        continue
                    dataset_id = db.insert_data_log(conn, project_id, asset_pks[0]["program_id"], asset_uid, subs,
                                                    auditor=SYNTH_AUDITOR)
                    tb = [row for pk in asset_pks for row in targets_and_baselines(pk, subs, (start, end), until, rng)]
                    report.targets += db.insert_targets_baselines(conn, tb, auditor=SYNTH_AUDITOR)
                    log.info("%s: asset %s -> data_log %s (%d submissions, %d targets/baselines)", code, asset_uid,
                             dataset_id, len(subs), len(tb))
                report.projects[code] = total
        except Exception as e:  # one project's failure must not stop the others
            log.error("%s: synthetic data failed, nothing changed for this project: %s", code, e)
            report.skipped[code] = str(e)
    return report
