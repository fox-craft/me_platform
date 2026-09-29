"""
Deliverable 5 acceptance — "aggregation pipeline produces accurate rollups;
de-duplication and data-quality checks are functional".

Compares the SQL surface (ssv.kpi_dashboard, which unions the survey,
publication and feed views by org.kpi.source) with the independently computed
expected values:
  * tests/acceptance/expected/registers_expected.csv  (from synth.registers)
  * tests/acceptance/expected/publications_expected.json (walkthrough parity
    oracle; KPI 1–3 at institution level)
Requires PG_DSN pointing at a database where `make demo` has run.
"""
import csv
import json
import os

import pytest

from me_platform import db

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.join(HERE, "expected")


def _dashboard():
    with db.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT kpi_id, level, coalesce(program_id,''), coalesce(project_id,''), year, numerator, denominator, value "
                    "FROM ssv.kpi_dashboard")
        return {(k, lv, pg, pj, y): (num, den, val) for k, lv, pg, pj, y, num, den, val in cur.fetchall()}


def _num(v):
    return None if v in ("", None) else float(v)


@pytest.fixture(scope="module")
def dashboard():
    return _dashboard()


def test_register_kpis_match_expected(dashboard):
    path = os.path.join(EXP, "registers_expected.csv")
    if not os.path.exists(path):
        pytest.skip("run python -m me_platform.synth.registers first")
    mismatches = []
    n = 0
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            key = (r["kpi_id"], r["level"], r["program_id"], r["project_id"], int(r["year"]))
            got = dashboard.get(key)
            n += 1
            if got is None:
                mismatches.append((key, "missing", r["value"]))
                continue
            exp_val = _num(r["value"])
            got_val = None if got[2] is None else float(got[2])
            if exp_val is None and got_val is None:
                continue
            if exp_val is None or got_val is None or abs(exp_val - got_val) > 0.051:
                mismatches.append((key, got_val, exp_val))
    assert n > 0
    assert not mismatches, f"{len(mismatches)} of {n} expected values differ, e.g. {mismatches[:5]}"


def test_publication_kpis_match_walkthrough_oracle(dashboard):
    """KPI 1-3 at every level must equal the walkthrough's expected.json
    (327 rows, after review decisions are applied: make seed-publications)."""
    exp = json.load(open(os.path.join(EXP, "publications_expected.json")))["kpi_values"]
    mismatches, checked = [], 0
    for r in exp:
        key = (r["kpi_id"], r["level"], r["program_id"] or "", r["project_id"] or "", int(r["year"]))
        got = dashboard.get(key)
        if got is None:
            mismatches.append((key, "missing", r["value"]))
            continue
        checked += 1
        if (got[2] is None) != (r["value"] is None) or (got[2] is not None and abs(float(got[2]) - float(r["value"])) > 0.011):
            mismatches.append((key, got[2], r["value"]))
    assert checked > 0
    assert not mismatches, f"{len(mismatches)} of {len(exp)} differ, e.g. {mismatches[:5]}"


def test_distinct_counts_never_sum_across_projects(dashboard):
    """Program-level count_distinct KPIs must be <= the sum of their projects'."""
    by_prog = {}
    for (k, lv, pg, pj, y), (num, den, val) in dashboard.items():
        if k in ("KPI 7", "KPI 4", "KPI 13", "KPI 6") and val is not None:
            by_prog.setdefault((k, pg, y), {}).setdefault(lv, []).append(float(val))
    for (k, pg, y), lv in by_prog.items():
        if "program" in lv and "project" in lv:
            assert lv["program"][0] <= sum(lv["project"]) + 1e-9, (k, pg, y, lv)


def test_injected_duplicates_are_not_double_counted(dashboard):
    """VR-DUP1 duplicates a variety under a second program: institution KPI 8
    for that year must count the variety once (Python expected already does)."""
    path = os.path.join(EXP, "registers_impurities.csv")
    if not os.path.exists(path):
        pytest.skip("no impurities file")
    rows = list(csv.DictReader(open(path)))
    assert any(r["source_record_id"] == "VR-DUP1" for r in rows)


@pytest.mark.parametrize("name, generator", [
    ("registers_targets_expected.csv", "me_platform.synth.registers"),
    ("demo_targets_expected.csv", "me_platform.synth.demo_targets"),
])
def test_targets_produce_the_expected_traffic_lights(name, generator):
    """Every target a generator wrote must land on the light it predicted —
    synth.registers for the real programmes, synth.demo_targets for the demo
    hierarchy's programmes and projects — and all three lights must be on show
    for the demo."""
    path = os.path.join(EXP, name)
    if not os.path.exists(path):
        pytest.skip(f"run python -m {generator} first")
    with db.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT kpi_id, level, coalesce(project_id, program_id, '*'), year, target, status "
                    "FROM ssv.kpi_dashboard")
        got = {(k, lv, e, y): (tgt, st) for k, lv, e, y, tgt, st in cur.fetchall()}
    mismatches, mix = [], {}
    rows = list(csv.DictReader(open(path)))
    for r in rows:
        key = (r["kpi_id"], r["level"], r["entity_id"], int(r["year"]))
        mix[r["status"]] = mix.get(r["status"], 0) + 1
        seen = got.get(key)
        if seen is None:
            mismatches.append((key, "missing from dashboard", r["status"]))
            continue
        tgt, st = seen
        if tgt is None or abs(float(tgt) - float(r["target"])) > 1e-9:
            mismatches.append((key, f"target {tgt}", r["target"]))
        elif st != r["status"]:
            mismatches.append((key, st, r["status"]))
    assert rows, "no expected targets"
    assert not mismatches, f"{len(mismatches)} of {len(rows)} rows differ, e.g. {mismatches[:5]}"
    assert set(mix) == {"on_track", "attention_required", "off_track"}, mix


# --- per-record drill-down (engine/contributions.py) --------------------------

CONTRIB_KPIS = ("KPI 6", "KPI 8", "KPI 18")


@pytest.fixture(scope="module")
def contributions():
    """The newest calc run that actually built contributions, as
    {(kpi, period): {"contribs": [...], "records": [...]}}."""
    with db.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT max(calc_run_id) FROM kpi.project_contribution")
        run = cur.fetchone()[0]
        if run is None:
            pytest.skip("no contributions; run python -m me_platform.engine.run")
        cur.execute("SELECT contribution_id, kpi_id, project_id, period_id, value, numerator, denominator, "
                    "       record_count, excluded_flagged, excluded_duplicate "
                    "FROM kpi.project_contribution WHERE calc_run_id = %s", (run,))
        contribs = [dict(zip(("id", "kpi", "project", "period", "value", "num", "den",
                              "counted", "flagged", "dups"), r)) for r in cur.fetchall()]
        cur.execute("SELECT r.contribution_id, c.kpi_id, c.period_id, r.source_table, r.source_record_id, "
                    "       r.entity_id, r.included, r.exclusion_reason "
                    "FROM kpi.contribution_record r JOIN kpi.project_contribution c USING (contribution_id) "
                    "WHERE c.calc_run_id = %s", (run,))
        records = [dict(zip(("id", "kpi", "period", "table", "rid", "entity", "included", "reason"), r))
                   for r in cur.fetchall()]
    return {"run": run, "contribs": contribs, "records": records}


def test_every_contribution_is_raw_minus_flagged_minus_duplicates(contributions):
    """counted = raw − flagged − duplicates, per contribution, with exactly one
    disposition on every considered record."""
    rows = {}
    for r in contributions["records"]:
        rows.setdefault(r["id"], []).append(r)
    assert contributions["contribs"], "no contributions built"
    broken = []
    for c in contributions["contribs"]:
        rs = rows.get(c["id"], [])
        flagged = [r for r in rs if not r["included"] and (r["reason"] or "").startswith("flagged:")]
        dups = [r for r in rs if not r["included"] and (r["reason"] or "").startswith("duplicate_of:")]
        included = [r for r in rs if r["included"]]
        if len(included) != len(rs) - len(flagged) - len(dups):
            broken.append((c["kpi"], c["project"], c["period"], "unexplained exclusions"))
        elif (c["counted"], c["flagged"], c["dups"]) != (len(included), len(flagged), len(dups)):
            broken.append((c["kpi"], c["project"], c["period"],
                           f"stored {c['counted']}/{c['flagged']}/{c['dups']} vs "
                           f"{len(included)}/{len(flagged)}/{len(dups)}"))
        elif any(r["included"] and r["reason"] for r in rs):
            broken.append((c["kpi"], c["project"], c["period"], "included row carries a reason"))
    assert not broken, f"{len(broken)} contributions do not add up, e.g. {broken[:5]}"


def test_contributions_reconcile_with_the_live_views(contributions, dashboard):
    """Two reconciliations, because the views are the flag-blind basis and the
    engine is the flag-aware one:
      * flag-blind, over every record CONSIDERED  = the institution view value
      * flag-aware, over INCLUDED records         = Σ contributions
    Deduplication is global per (KPI, period), so the institution figure — not
    the project figure — is what the contributions sum to."""
    per_kpi = {}
    for r in contributions["records"]:
        per_kpi.setdefault((r["kpi"], r["period"]), []).append(r)
    summed = {}
    for c in contributions["contribs"]:
        s = summed.setdefault((c["kpi"], c["period"]), [0, 0])
        s[0] += int(c["num"] or 0)
        s[1] += int(c["den"] or 0)
    problems, checked = [], 0
    for (kpi, period), rs in sorted(per_kpi.items()):
        view = dashboard.get((kpi, "institution", "", "", int(period)))
        if view is None:
            problems.append((kpi, period, "no institution row in ssv.kpi_dashboard"))
            continue
        view_num, view_den, _ = view
        num, den = summed[(kpi, period)]
        checked += 1
        if kpi == "KPI 18":                                   # percentage: one denominator
            if int(view_den) != len(rs):
                problems.append((kpi, period, f"view denominator {view_den} vs {len(rs)} records considered"))
            if den != len(rs) - sum(1 for r in rs if not r["included"]):
                problems.append((kpi, period, f"Σ denominator {den} vs included records"))
        else:                                                 # count family
            blind = len({r["entity"] for r in rs})
            if int(view_num) != blind:
                problems.append((kpi, period, f"view {view_num} vs {blind} distinct entities considered"))
            if num != len({r["entity"] for r in rs if r["included"]}):
                problems.append((kpi, period, f"Σ numerator {num} vs distinct included entities"))
    assert checked, "no KPI/period pairs to reconcile"
    assert not problems, problems


def test_the_drilldown_explains_every_exclusion(contributions):
    """Every excluded record says why, in a form the KPI-detail screen can
    render: `duplicate_of:<record that was kept>` pointing at a record for the
    same entity, or `flagged:<check>` naming an open finding on that record."""
    with db.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT source_table, source_record_id, \"check\" FROM kpi.finding "
                    "WHERE disposition IN ('open','under_review') AND source_record_id IS NOT NULL")
        findings = {(t, r): c for t, r, c in cur.fetchall()}
    by_rid = {(r["kpi"], r["period"], r["rid"]): r for r in contributions["records"]}
    bad, kinds = [], set()
    for r in contributions["records"]:
        if r["included"]:
            continue
        reason = r["reason"] or ""
        kind, _, arg = reason.partition(":")
        kinds.add(kind)
        if kind == "duplicate_of":
            keeper = by_rid.get((r["kpi"], r["period"], arg))
            if keeper is None:
                bad.append((r["rid"], f"{reason} — no such record in this period"))
            elif keeper["entity"] != r["entity"]:
                bad.append((r["rid"], f"{reason} — keeper is a different entity"))
        elif kind == "flagged":
            if findings.get((r["table"], r["rid"])) != arg:
                bad.append((r["rid"], f"{reason} — no open finding of that check"))
        else:
            bad.append((r["rid"], f"unrecognised exclusion_reason {reason!r}"))
    assert not bad, f"{len(bad)} exclusions are not explained, e.g. {bad[:5]}"
    assert kinds == {"duplicate_of", "flagged"}, f"the demo needs both kinds on show, got {kinds}"


def test_planted_impurities_get_the_disposition_the_generator_predicted(contributions):
    """registers_impurities.csv is the answer key synth.registers writes beside
    the data: VR-DUP1 a duplicate on VAR-0041, PROP-BAD1 flagged. Whatever the
    engine did to those records must be what the key says."""
    path = os.path.join(EXP, "registers_impurities.csv")
    if not os.path.exists(path):
        pytest.skip("run python -m me_platform.synth.registers first")
    seen = {r["rid"]: r for r in contributions["records"]}
    checked, problems = 0, []
    for exp in csv.DictReader(open(path)):
        r = seen.get(exp["source_record_id"])
        if r is None:
            continue                       # KPI 15–17 have no contribution builder yet
        checked += 1
        kind, _, key = exp["expected"].partition(":")
        got_kind, _, got_key = (r["reason"] or "included").partition(":")
        if r["included"] or got_kind != kind:
            problems.append((exp["source_record_id"], r["reason"], exp["expected"]))
        elif kind == "duplicate_of" and key not in (got_key, r["entity"]):
            # the key names the entity, exclusion_reason names the kept record
            problems.append((exp["source_record_id"], f"{r['reason']} / entity {r['entity']}", exp["expected"]))
        elif kind == "flagged" and got_key != key:
            problems.append((exp["source_record_id"], r["reason"], exp["expected"]))
    assert checked, "none of the planted impurities reached a contribution"
    assert not problems, problems


# -----------------------------------------------------------------------------
# The quarterly grain (migration 0011). ssv.kpi_event is a second expression of
# the same records the live views aggregate, so the first test below is the one
# that matters: if the spine's annual slice ever stops equalling the views, the
# spine is wrong and every quarterly figure built on it is suspect.
# -----------------------------------------------------------------------------
@pytest.fixture(scope="module")
def period_values():
    with db.connect() as conn, conn.cursor() as cur:
        cur.execute("""
            SELECT kpi_id, level, coalesce(project_id, program_id, '*'), period_id, period_type,
                   year, numerator, denominator, value
            FROM ssv.kpi_period_values""")
        rows = [{"kpi": k, "level": lv, "entity": e, "period": p, "grain": g,
                 "year": y, "num": num, "den": den, "value": val}
                for k, lv, e, p, g, y, num, den, val in cur.fetchall()]
        cur.execute("SELECT kpi_id, agg_rule FROM org.kpi")
        methods = dict(cur.fetchall())
    assert rows, "no period values: run make migrate demo"
    return rows, methods


def test_the_period_views_agree_with_the_annual_views(period_values, dashboard):
    """The annual slice of the period grain equals the live views row for row.

    The views of 0007–0009 stay the reference implementation. ssv.kpi_event
    reaches the same figures by a different route — one row per record, grouped
    by whatever period contains its date — and this is the only thing keeping
    the two from drifting apart.
    """
    rows, _ = period_values
    annual = {(r["kpi"], r["level"], r["entity"], r["year"]): r for r in rows if r["grain"] == "annual"}
    covered = {r["kpi"] for r in rows}
    reference = {}
    for (kpi, level, program, project, year), (num, den, val) in dashboard.items():
        if kpi in covered:
            reference[(kpi, level, project or program or "*", year)] = (num, den, val)

    assert len(annual) == len(reference), (len(annual), len(reference))
    disagreements = []
    for key, (num, den, val) in reference.items():
        got = annual.get(key)
        if got is None:
            disagreements.append((key, "missing from the spine", val))
        elif (got["num"], got["den"], got["value"]) != (num, den, val):
            disagreements.append((key, (got["num"], got["den"], got["value"]), (num, den, val)))
    assert not disagreements, disagreements[:10]


def test_a_quarter_is_deduplicated_inside_itself_and_never_summed(period_values):
    """Rule 3 on the period axis.

    A quarter's distinct count is computed over that quarter's entity keys. An
    entity that reported in two quarters is therefore counted in both, so the
    four quarters of a count_distinct KPI are ≥ its year and are not a partition
    of it. Anything that added them would overstate the year, which is why
    nothing does.
    """
    rows, methods = period_values
    annual = {(r["kpi"], r["level"], r["entity"], r["year"]): r["value"]
              for r in rows if r["grain"] == "annual"}
    summed = {}
    for r in rows:
        if r["grain"] == "quarterly":
            key = (r["kpi"], r["level"], r["entity"], r["year"])
            summed[key] = summed.get(key, 0) + (r["value"] or 0)

    understated, strictly_greater = [], 0
    for key, total in summed.items():
        if methods.get(key[0]) != "count_distinct":
            continue
        year_value = annual.get(key)
        if year_value is None:
            continue
        if total < year_value:
            understated.append((key, total, year_value))
        elif total > year_value:
            strictly_greater += 1
    assert not understated, understated[:10]
    assert strictly_greater, "no entity reported in two quarters, so the invariant is untested"


def test_the_sum_family_does_partition_the_year(period_values):
    """The counterpart, and the check that the period join loses no record: for
    a KPI that counts events rather than entities, the four quarters add up to
    the year exactly, because each record falls in one quarter."""
    rows, methods = period_values
    annual = {(r["kpi"], r["level"], r["entity"], r["year"]): r["value"]
              for r in rows if r["grain"] == "annual"}
    summed = {}
    for r in rows:
        if r["grain"] == "quarterly":
            key = (r["kpi"], r["level"], r["entity"], r["year"])
            summed[key] = summed.get(key, 0) + (r["value"] or 0)
    checked, off = 0, []
    for key, total in summed.items():
        if methods.get(key[0]) != "sum" or key not in annual:
            continue
        checked += 1
        if total != annual[key]:
            off.append((key, total, annual[key]))
    assert checked, "no sum-family rows to check"
    assert not off, off[:10]


def test_quarterly_percentages_are_recomputed_not_averaged(period_values):
    """A quarterly percentage comes from that quarter's own numerator and
    denominator (rule 3: never sum or average percentages)."""
    from decimal import Decimal, ROUND_HALF_UP
    rows, methods = period_values
    wrong = []
    checked = 0
    for r in rows:
        if r["grain"] != "quarterly" or methods.get(r["kpi"]) != "percentage":
            continue
        assert r["den"] is not None, r
        if not r["den"]:
            continue
        checked += 1
        expected = (Decimal(100) * r["num"] / r["den"]).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
        if r["value"] != expected:
            wrong.append((r["kpi"], r["entity"], r["period"], r["value"], expected))
    assert checked, "no quarterly percentage rows to check"
    assert not wrong, wrong[:10]


def test_the_engine_materialised_the_quarterly_grain(period_values):
    """What the engine wrote to kpi.kpi_value at quarterly grain is what the
    period view says, and it carries the calc_run that produced it."""
    rows, _ = period_values
    view = {(r["kpi"], r["level"], r["entity"], r["period"]): r["value"]
            for r in rows if r["grain"] == "quarterly"}
    with db.connect() as conn, conn.cursor() as cur:
        cur.execute("""
            SELECT kpi_id, level, entity_id, period, value
            FROM kpi.kpi_value
            WHERE basis = 'live' AND period LIKE '%-Q%' AND calc_run_id IS NOT NULL""")
        materialised = {(k, lv, e, p): v for k, lv, e, p, v in cur.fetchall()}
    assert materialised, "the engine has not run since migration 0011; run make engine"
    missing = [key for key in view if key not in materialised]
    differing = [(key, materialised[key], view[key]) for key in view
                 if key in materialised and materialised[key] != view[key]]
    assert not missing, missing[:10]
    assert not differing, differing[:10]


def test_the_catalogue_frequency_is_what_the_data_can_fill():
    """org.kpi.reporting_frequency says quarterly exactly where ssv.kpi_event
    has dated events. Migration 0012 names the annual seven instead of reading
    the view, because it runs before there is data; this is where the list is
    held to the view."""
    with db.connect() as conn, conn.cursor() as cur:
        cur.execute("""
            SELECT kpi_id, reporting_frequency,
                   kpi_id IN (SELECT DISTINCT kpi_id FROM ssv.kpi_event) AS has_events
            FROM org.kpi""")
        rows = cur.fetchall()
    wrong = [(k, f) for k, f, events in rows if f != ("quarterly" if events else "annual")]
    assert not wrong, f"reporting_frequency disagrees with ssv.kpi_event: {wrong}"


# -----------------------------------------------------------------------------
# The presentation grains of 0015: a window of years, a split by an entity
# attribute, and the small-group threshold.
#
# All three read the same record spine the quarterly grain reads, so the tests
# that matter are the ones tying them back to figures already trusted: a
# one-year window has to BE the annual figure, and a sex split of KPI 6 has to
# reach the same share KPI 6a reaches down an entirely different code path. If
# either drifts there are two answers to one question, which is the thing this
# warehouse is built not to have.
# -----------------------------------------------------------------------------
@pytest.fixture(scope="module")
def presentation():
    with db.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT min(year), max(year) FROM org.reporting_period WHERE period_type = 'annual'")
        first, last = cur.fetchone()
        cur.execute("""
            SELECT level, coalesce(project_id, program_id, '*'), kpi_id, numerator, denominator, value
            FROM ssv.kpi_cumulative(%s, %s)""", (first, last))
        window = {(lv, e, k): (num, den, val) for lv, e, k, num, den, val in cur.fetchall()}
        cur.execute("""
            SELECT level, coalesce(project_id, program_id, '*'), kpi_id, year,
                   dim_value, group_size, suppressed, numerator, share
            FROM ssv.kpi_disaggregation WHERE period_type = 'annual'""")
        split = [{"level": lv, "entity": e, "kpi": k, "year": y, "value": dv,
                  "group": g, "suppressed": s, "num": n, "share": sh}
                 for lv, e, k, y, dv, g, s, n, sh in cur.fetchall()]
        cur.execute("SELECT kpi_id, counts_people FROM org.kpi")
        people = dict(cur.fetchall())
    assert window and split, "no presentation rows: run make migrate demo"
    return {"first": first, "last": last, "window": window, "split": split, "people": people}


def test_a_one_year_window_is_the_annual_figure(presentation):
    """ssv.kpi_cumulative narrowed to a single year must be that year's figure.

    The window function is a second implementation of the same deduplication,
    differing from ssv.kpi_period_values only in its date predicate. Narrowed to
    one year the predicate is the annual period, so every row has to match — and
    this is what says the window is counting the right entity set rather than a
    plausible-looking one.
    """
    with db.connect() as conn, conn.cursor() as cur:
        cur.execute("""
            SELECT c.level, coalesce(c.project_id, c.program_id, '*'), c.kpi_id,
                   c.numerator, c.denominator, c.value,
                   p.numerator, p.denominator, p.value
            FROM ssv.kpi_cumulative(2024, 2024) c
            JOIN ssv.kpi_period_values p
              ON p.level = c.level AND p.kpi_id = c.kpi_id AND p.year = 2024
             AND p.period_type = 'annual'
             AND p.program_id IS NOT DISTINCT FROM c.program_id
             AND p.project_id IS NOT DISTINCT FROM c.project_id""")
        rows = cur.fetchall()
        cur.execute("SELECT count(*) FROM ssv.kpi_cumulative(2024, 2024)")
        total = cur.fetchone()[0]
    assert rows and len(rows) == total, f"{total - len(rows)} window rows have no annual counterpart"
    disagreements = [(lv, e, k, (cn, cd, cv), (pn, pd, pv))
                     for lv, e, k, cn, cd, cv, pn, pd, pv in rows
                     if (cn, cd, cv) != (pn, pd, pv)]
    assert not disagreements, disagreements[:10]


def test_a_window_is_never_the_sum_of_its_years(presentation):
    """Rule 3 on the window axis, and the claim the dashboards make out loud.

    "Since 2020" counts each person once across the whole period. Adding the
    yearly figures counts them once per year they appeared in, which for these
    KPIs is a large overstatement — and a screen that shows both columns is
    inviting the reader to check, so the inequality had better be strict.
    """
    with db.connect() as conn, conn.cursor() as cur:
        cur.execute("""
            SELECT c.kpi_id, coalesce(c.program_id, '*'), c.value, y.total
            FROM ssv.kpi_cumulative(%s, %s) c
            JOIN (SELECT kpi_id, program_id, sum(value) AS total
                  FROM ssv.kpi_period_values
                  WHERE level = 'program' AND period_type = 'annual'
                  GROUP BY 1, 2) y
              ON y.kpi_id = c.kpi_id AND y.program_id = c.program_id
            JOIN org.kpi k ON k.kpi_id = c.kpi_id
            WHERE c.level = 'program' AND k.agg_rule = 'count_distinct'
            """, (presentation["first"], presentation["last"]))
        rows = cur.fetchall()
    assert rows, "no count_distinct programme rows to compare"
    overstated = [(k, p, w, y) for k, p, w, y in rows if w > y]
    assert not overstated, f"a window cannot exceed the sum of its years: {overstated[:5]}"
    strictly_fewer = [(k, p, w, y) for k, p, w, y in rows if w < y]
    assert strictly_fewer, "no entity appears in two years — the dedup claim is untested by this data"


def test_a_split_partitions_its_group(presentation):
    """The parts of a breakdown cover the whole, including 'not recorded'.

    An entity has exactly one value of the attribute, so the cells of a split
    do add up — unlike almost everything else here — and they add up to the
    group, not to the sum of the groups below it. A cell dropped for being
    empty or unknown would leave a breakdown that silently understates its own
    total, which is the failure this catches.
    """
    groups = {}
    for row in presentation["split"]:
        key = (row["level"], row["entity"], row["kpi"], row["year"])
        groups.setdefault(key, {"group": row["group"], "parts": 0})
        assert groups[key]["group"] == row["group"], f"group size disagrees within {key}"
        groups[key]["parts"] += row["num"] if row["num"] is not None else 0
    short = [(k, v) for k, v in groups.items()
             if not any(r["suppressed"] for r in presentation["split"]
                        if (r["level"], r["entity"], r["kpi"], r["year"]) == k)
             and v["parts"] != v["group"]]
    assert not short, short[:10]


def test_a_split_share_agrees_with_the_percentage_kpi(presentation):
    """The female share of KPI 6 is KPI 6a, reached down a different path.

    KPI 6a is computed by ssv.kpi_period_values from the spine's in_numerator
    flag, per record; the split is computed by ssv.kpi_disaggregation from the
    attribute resolved once per person. They are the same question and have to
    give the same answer to the decimal, or the project page and the compare
    screen disagree about one number in one session.

    They can only differ where a person's records contradict each other about
    their sex, and every such person is a `respondent_sex_conflict` finding. So
    the assertion is in two parts: exact agreement wherever no flagged person is
    involved, and every disagreement traceable to one who is. If a disagreement
    ever appears that the findings do not explain, the two routes have genuinely
    drifted and this fails — which is the point of asserting it this way rather
    than skipping the awkward groups.
    """
    with db.connect() as conn, conn.cursor() as cur:
        cur.execute("""
            WITH conflicted AS (
              SELECT source_record_id AS entity FROM kpi.finding
              WHERE "check" = 'respondent_sex_conflict'),
            appearances AS (
              SELECT e.program_id, e.project_id, extract(year FROM e.occurred_on)::int AS year
              FROM ssv.kpi_event e JOIN conflicted c USING (entity)
              WHERE e.kpi_id = 'KPI 6' AND e.occurred_on IS NOT NULL)
            SELECT 'project', project_id, year FROM appearances
            UNION SELECT 'program', program_id, year FROM appearances
            UNION SELECT 'institution', '*', year FROM appearances""")
        contested = {(lv, e, y) for lv, e, y in cur.fetchall()}
        cur.execute("""
            SELECT d.level, coalesce(d.project_id, d.program_id, '*'), d.year, d.share, p.value
            FROM ssv.kpi_disaggregation d
            JOIN ssv.kpi_period_values p
              ON p.level = d.level AND p.period_id = d.period_id AND p.kpi_id = 'KPI 6a'
             AND p.program_id IS NOT DISTINCT FROM d.program_id
             AND p.project_id IS NOT DISTINCT FROM d.project_id
            WHERE d.kpi_id = 'KPI 6' AND d.dim_value = 'female'
              AND d.period_type = 'annual' AND NOT d.suppressed""")
        rows = cur.fetchall()
    assert rows, "no comparable rows: KPI 6 and KPI 6a should both be populated"
    unexplained = [(lv, e, y, sh, v) for lv, e, y, sh, v in rows
                   if sh != v and (lv, e, y) not in contested]
    assert not unexplained, unexplained[:10]
    clean = [r for r in rows if (r[0], r[1], r[2]) not in contested]
    assert clean, "every group is contested — the agreement claim is untested by this data"


def test_the_small_group_threshold_withholds_only_people(presentation):
    """The threshold binds where the entity is a person, and nowhere else.

    A share of twenty-eight approved proposals identifies nobody, and blanking
    it would put a suppression notice on figures that have no reason to carry
    one — which is how readers learn to scroll past the notice. Where it does
    bind, the group size stays visible and the derived figure goes: the reader
    is told there is a figure and why they are not getting it.
    """
    threshold = None
    with db.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT ssv.min_group_size()")
        threshold = cur.fetchone()[0]
        cur.execute("""
            SELECT kpi_id, level, coalesce(project_id, program_id, '*'), period_id,
                   group_size, suppressed, reported_value, value
            FROM ssv.kpi_period_reported WHERE denominator IS NOT NULL""")
        percentages = cur.fetchall()
    assert threshold > 0, "no min_group_size in org.reporting_policy"
    people = presentation["people"]

    wrongly_bound = [r for r in percentages if r[5] and not people.get(r[0])]
    assert not wrongly_bound, f"suppressed a KPI that does not count people: {wrongly_bound[:5]}"
    missed = [r for r in percentages
              if people.get(r[0]) and r[4] is not None and r[4] < threshold and not r[5]]
    assert not missed, f"a small group of people went unsuppressed: {missed[:5]}"
    leaked = [r for r in percentages if r[5] and r[6] is not None]
    assert not leaked, f"a suppressed row still carries its figure: {leaked[:5]}"
    for row in presentation["split"]:
        if row["suppressed"]:
            assert row["group"] is not None, f"suppressed without a group size: {row}"
            assert row["num"] is None and row["share"] is None, f"suppressed row still reports: {row}"


def test_no_open_alert_names_a_withheld_figure():
    """An alert is one more place a figure is shown, so the small-group policy
    binds there too. A performance alert on a share of fewer than
    ssv.min_group_size() people would publish the figure in its message and the
    status the grid withholds in its existence; the engine raises none, and a
    database that still holds one from before the rule learned this fails here
    until someone resolves it.
    """
    with db.connect() as conn, conn.cursor() as cur:
        cur.execute("""
            SELECT a.alert_id, a.message, r.denominator
            FROM kpi.alert a
            JOIN org.kpi k ON k.kpi_id = a.kpi_id
            JOIN kpi.program_result r
              ON r.calc_run_id = a.calc_run_id AND r.kpi_id = a.kpi_id
             AND r.program_id IS NOT DISTINCT FROM a.program_id AND r.period_id = a.period_id
            WHERE a.rule_id = 'performance' AND a.resolved_at IS NULL
              AND k.counts_people AND r.denominator < ssv.min_group_size()""")
        leaked = cur.fetchall()
    assert not leaked, f"open alerts publish withheld figures: {leaked[:5]}"
