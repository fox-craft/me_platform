"""
demo_targets.py — programme- and project-level targets for the demo hierarchy
(DEX, CSC, LVC, RES and their projects), so Screens 2 and 3 show the status
column doing its job instead of "no target" on every row.

synth.registers already does this for IITA's real programmes, picking each
target backwards from a value it computed itself. The demo hierarchy's values
come from synth.surveys and synth.publications, which have no expected-value
file of their own, so the targets are picked from what ssv.kpi_dashboard
computes over them. Both generators run on a fixed seed, so the values — and
therefore these targets — are the same on every `make demo-reset`; the expected
light per row goes to tests/acceptance/expected/demo_targets_expected.csv and
test_d5_engine.py holds the dashboard to it.

Run after `make ingest quality`, before `make engine` (the engine copies the
target into kpi.program_result). Placeholders, like every demo row: nothing
here is an IITA commitment.

    python -m me_platform.synth.demo_targets
"""
from __future__ import annotations

import csv
import os
import random
from collections import Counter
from decimal import Decimal

from me_platform import db
from me_platform.synth.registers import BAND_MIX, EXPECTED, _allocate, _pick_dec, _pick_int, status_of

SEED = 20260916
LEVELS = ("program", "project")
PERCENT_CAP = Decimal(100)

# seed/publications/load_synthetic.sql pins three 2025 programme targets on the
# publication KPIs (DEX and RES KPI 1, CSC KPI 3) with the light each one is
# meant to show; the walkthrough relies on them, so those keys are left alone.
PINNED = (("KPI 1", "program", "DEX", 2025), ("KPI 1", "program", "RES", 2025), ("KPI 3", "program", "CSC", 2025))


def unpinned(kpi: str, level: str, entity: str, year: str) -> str:
    keys = ", ".join(f"('{k}','{lv}','{e}',{y})" for k, lv, e, y in PINNED)
    return f"({kpi}, {level}, {entity}, {year}) NOT IN ({keys})"


ROWS_SQL = f"""
SELECT d.kpi_id, d.level, coalesce(d.project_id, d.program_id), d.year, d.value, d.denominator, k.unit
FROM ssv.kpi_dashboard d
JOIN org.kpi k USING (kpi_id)
JOIN org.program p ON p.program_id = d.program_id AND p.validation_status = 'demo'
WHERE d.level = ANY(%s) AND d.value IS NOT NULL AND {unpinned('d.kpi_id', 'd.level', 'coalesce(d.project_id, d.program_id)', 'd.year')}
ORDER BY 1, 2, 3, 4
"""


def plan(rows, seed: int) -> list[dict]:
    rng = random.Random(seed)
    candidates = []
    for kpi_id, level, entity, year, value, denominator, unit in rows:
        value = Decimal(value)
        integral = denominator is None and value == value.to_integral_value()
        cap = PERCENT_CAP if unit == "%" else None
        nd = 1 if unit == "%" else 2
        options = {}
        for band, _ in BAND_MIX:
            t = _pick_int(value, band, rng, cap) if integral else _pick_dec(value, band, rng, nd, cap)
            if t is not None and status_of(value, t) == band:
                options[band] = t
        if options:
            candidates.append({"kpi_id": kpi_id, "level": level, "entity_id": entity,
                               "year": int(year), "value": value, "options": options})
    bands = [b for b, _ in BAND_MIX]
    # per level, as synth.registers does: the project cards are their own screen
    # and have to carry the mix themselves
    out = []
    for level in LEVELS:
        out += _allocate([c for c in candidates if c["level"] == level], bands)
    return out


def main() -> None:
    with db.connect() as conn, conn.cursor() as cur:
        # this generator's own rows only: every demo programme/project target
        # except the pinned publication ones, so a rerun replaces rather than
        # piles up
        cur.execute(f"""
            DELETE FROM org.kpi_target t
            WHERE t.level = ANY(%s)
              AND (t.entity_id IN (SELECT program_id FROM org.program WHERE validation_status = 'demo')
                   OR t.entity_id IN (SELECT project_id FROM org.project WHERE validation_status = 'demo'))
              AND {unpinned('t.kpi_id', 't.level', 't.entity_id', 't.year')}""", (list(LEVELS),))
        cur.execute(ROWS_SQL, (list(LEVELS),))
        rows = plan(cur.fetchall(), SEED)
        cur.executemany(
            "INSERT INTO org.kpi_target (kpi_id, level, entity_id, year, target) VALUES (%s,%s,%s,%s,%s)",
            [(r["kpi_id"], r["level"], r["entity_id"], r["year"], r["target"]) for r in rows])
        conn.commit()

    path = os.path.join(EXPECTED, "demo_targets_expected.csv")
    fields = ["kpi_id", "level", "entity_id", "year", "value", "target", "status"]
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in sorted(rows, key=lambda r: (r["kpi_id"], r["level"], r["entity_id"], r["year"])):
            w.writerow({k: r[k] for k in fields})
    for level in LEVELS:
        mix = Counter(r["status"] for r in rows if r["level"] == level)
        n = sum(mix.values()) or 1
        print(f"demo targets, {level}: {n} rows  " + "  ".join(
            f"{s.split('_')[0]} {mix[s]} ({100 * mix[s] / n:.0f}%)" for s, _ in BAND_MIX))
    print(f"  -> org.kpi_target and {path}")


if __name__ == "__main__":
    main()
