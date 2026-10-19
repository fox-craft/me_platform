"""
Deliverable 6 acceptance, HTTP half — the read API says the same thing the
policy says.

test_d6_access.py holds the SQL policy (auth.visible_projects) to the Python
reference decision (me_platform.access.authorize). This holds the API to the
same reference, over HTTP, with the demo bearer tokens: an implementation is
correct iff /me and /projects report exactly the reference's view and finance
sets for every seeded user, and iff the 404/403 pair comes out the right way
round — a project the caller may not see must be 404 (existence is not
disclosed), a project they may see without finance must be 403.

Needs the API running and API_BASE pointing at it; skipped otherwise, so
`make test` stays a pure-Python suite:

    make api &                 # or: cd api && swift run api serve
    API_BASE=http://127.0.0.1:8080 make test
"""
import json
import os
import tempfile
import urllib.error
import urllib.parse
import urllib.request

import pytest

from me_platform.access import authorize

BASE = os.environ.get("API_BASE")
TOKENS = os.path.join(authorize.DATA, "dev_tokens.json")

pytestmark = pytest.mark.skipif(not BASE, reason="API_BASE is not set — the read API is not running")


def get(path, token=None, method="GET"):
    """(status, parsed body or raw text). An error status is a result here, not
    an exception: the status codes are the contract."""
    request = urllib.request.Request(BASE + path, method=method)
    if token:
        request.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            body, status = response.read(), response.status
    except urllib.error.HTTPError as error:
        body, status = error.read(), error.code
    try:
        return status, json.loads(body)
    except (ValueError, UnicodeDecodeError):
        return status, body.decode("utf-8", "replace")


def lower(headers):
    return {name.lower(): value for name, value in headers.items()}


def fetch(path, token=None):
    """(status, raw bytes, headers) — for the exports, whose bodies are not text.
    Header names are lower-cased, because HTTP does not promise a casing."""
    request = urllib.request.Request(BASE + path)
    if token:
        request.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.status, response.read(), lower(response.headers)
    except urllib.error.HTTPError as error:
        return error.code, error.read(), lower(error.headers)


@pytest.fixture(scope="module")
def data():
    return authorize.load()


@pytest.fixture(scope="module")
def tokens():
    return json.load(open(TOKENS, encoding="utf-8"))["tokens"]


@pytest.fixture(scope="module")
def demo_projects(data):
    """The reference matrix only knows the demo hierarchy DEX/CSC/LVC/RES; the
    real IITA projects are also visible to the all-scope roles."""
    return {p["project_id"] for p in data["projects"]}


def test_health_needs_no_token():
    status, _ = get("/health")
    assert status == 200


def test_no_token_is_401():
    status, body = get("/me")
    assert status == 401 and body["error"] == "unauthorized"


def test_garbage_token_is_401():
    status, body = get("/me", "not.a.token")
    assert status == 401 and body["error"] == "unauthorized"


def test_me_matches_the_reference_decision(data, tokens, demo_projects):
    """/me is the one endpoint an active user with no role may call: it answers
    200 with empty sets, so a person whose access was never granted sees why
    rather than a bare 403 (seed/access users U-060 and U-061 demonstrate the
    two halves). An unknown or inactive identity is 403 here too."""
    diffs = []
    for user in data["users"]:
        uid = user["user_id"]
        ref = authorize.decide(uid, data)
        status, body = get("/me", tokens[uid])
        if not ref.known or not ref.active:
            if status != 403:
                diffs.append((uid, "expected 403", status))
            continue
        if ref.denied:                      # active, but no role at all
            if status != 200 or body["access"] != {"view": [], "finance": []}:
                diffs.append((uid, "expected 200 with empty access", status, body))
            continue
        if status != 200:
            diffs.append((uid, "expected 200", status, body))
            continue
        view = set(body["access"]["view"]) & demo_projects
        finance = set(body["access"]["finance"]) & demo_projects
        if view != set(ref.view) or finance != set(ref.finance):
            diffs.append((uid, sorted(view ^ set(ref.view)), sorted(finance ^ set(ref.finance))))
    assert len(data["users"]) > 0
    assert not diffs, f"{len(diffs)} users differ: {diffs[:5]}"


def test_projects_list_is_the_view_set(data, tokens, demo_projects):
    """The list can never hold a project the caller could not fetch on its own,
    and never miss one they could."""
    diffs = []
    for user in data["users"]:
        uid = user["user_id"]
        ref = authorize.decide(uid, data)
        status, body = get("/projects", tokens[uid])
        if ref.denied:
            if status != 403:
                diffs.append((uid, "expected 403", status))
            continue
        listed = {p["project_id"] for p in body["items"]} & demo_projects
        if status != 200 or listed != set(ref.view):
            diffs.append((uid, status, sorted(listed ^ set(ref.view))))
    assert not diffs, f"{len(diffs)} users differ: {diffs[:5]}"


def test_access_via_names_the_granting_role(data, tokens):
    """Every listed project says which role let the caller see it — the field a
    person needs when asking why they can see something."""
    for user in data["users"]:
        ref = authorize.decide(user["user_id"], data)
        if ref.denied:
            continue
        status, body = get("/projects", tokens[user["user_id"]])
        assert status == 200
        for project in body["items"]:
            via = set(project["access_via"])
            assert via, (user["user_id"], project["project_id"])
            assert via <= {r["role"] for r in ref.roles}


def test_invisible_project_is_404_and_no_finance_is_403(data, tokens, demo_projects):
    """The load-bearing pair of status codes."""
    checked_404 = checked_403 = 0
    for user in data["users"]:
        uid = user["user_id"]
        ref = authorize.decide(uid, data)
        if ref.denied:
            continue
        hidden = sorted(demo_projects - set(ref.view))
        if hidden:
            status, body = get(f"/projects/{hidden[0]}", tokens[uid])
            assert status == 404 and body["error"] == "not_found", (uid, hidden[0], status)
            assert get(f"/projects/{hidden[0]}/finance", tokens[uid])[0] == 404
            checked_404 += 1
        without_finance = sorted(set(ref.view) - set(ref.finance))
        if without_finance:
            status, body = get(f"/projects/{without_finance[0]}/finance", tokens[uid])
            assert status == 403 and body["error"] == "forbidden", (uid, without_finance[0], status)
            checked_403 += 1
    assert checked_404 and checked_403


def test_program_finance_needs_finance_on_every_project(data, tokens):
    """A program total assembled from a partial set of projects would be wrong,
    so the right is all-or-nothing: 200 for senior management and the program's
    own leader, 403 for a donor who funds only part of it."""
    status, body = get("/programs/CSC/finance", tokens["U-001"])          # senior management
    assert status == 200 and body["totals"]["budget"] > 0
    assert get("/programs/CSC/finance", tokens["U-011"])[0] == 200        # CSC's leader
    assert get("/programs/CSC/finance", tokens["U-051"])[0] == 403        # donor, finance on one project
    assert get("/programs/DEX/finance", tokens["U-011"])[0] == 404        # not CSC's leader's program


def test_kpi_basis_follows_the_permission_matrix(tokens):
    """Live figures are staff-only (view·kpi_live); the approved snapshot is what
    the external roles see."""
    status, body = get("/kpi?basis=live&program=CSC", tokens["U-011"])
    assert status == 200 and body["items"]
    assert get("/kpi?basis=live&program=CSC", tokens["U-051"])[0] == 403
    status, body = get("/kpi?basis=approved&program=CSC", tokens["U-051"])
    assert status == 200 and body["items"]
    assert all(item["basis"] == "approved" for item in body["items"])


def test_kpi_program_row_only_for_whole_program_coverage(tokens):
    """A program-level figure goes to callers whose scope covers all of it; a
    donor with two of its projects gets project rows only."""
    _, whole = get("/kpi?basis=approved&program=CSC", tokens["U-001"])
    _, partial = get("/kpi?basis=approved&program=CSC", tokens["U-051"])
    assert any(item["level"] == "program" for item in whole["items"])
    assert all(item["level"] == "project" for item in partial["items"])


def test_contributions_explain_a_figure_record_by_record(tokens):
    """The drill-down behind a count KPI: every considered record with its
    disposition, and the arithmetic that closes
    (raw = record_count + excluded_flagged + excluded_duplicate).

    The case is found in the warehouse rather than named here. It used to be
    KPI 6 / SEED / 2026, which was the live Kobo push of demo-plan step 4 — but
    that asset was registered by hand in one database and `make demo-reset`
    drops it, so the test was asserting against data the chain cannot rebuild.
    Now it asks for a contribution that has an exclusion, which the generators
    do produce, and the demo keeps its story on ground `make demo` can recreate.
    """
    from me_platform import db

    with db.connect() as conn, conn.cursor() as cur:
        cur.execute("""
            SELECT c.kpi_id, p.program_id, c.period_id
            FROM kpi.project_contribution c JOIN org.project p USING (project_id)
            GROUP BY 1, 2, 3
            HAVING sum(c.excluded_flagged + c.excluded_duplicate) > 0
            ORDER BY sum(c.excluded_duplicate) DESC, 1, 2, 3
            LIMIT 1""")
        found = cur.fetchone()
    assert found, "the engine built no contribution with an exclusion; run make engine"
    kpi_id, program, period = found

    status, body = get(
        f"/kpi/{urllib.parse.quote(kpi_id)}/contributions"
        f"?program={program}&period={period}", tokens["U-070"])
    assert status == 200, body
    assert body["items"], f"the engine has no {kpi_id} contributions for {program} {period}"
    assert any(item["excluded_flagged"] + item["excluded_duplicate"] > 0 for item in body["items"]), \
        "the case chosen has an exclusion in SQL but none over HTTP"
    for item in body["items"]:
        included = [r for r in item["records"] if r["included"]]
        excluded = [r for r in item["records"] if not r["included"]]
        assert len(included) == item["record_count"]
        assert len(excluded) == item["excluded_flagged"] + item["excluded_duplicate"]
        assert item["value"] == item["record_count"]
        for record in excluded:
            assert record["exclusion_reason"].startswith(("flagged:", "duplicate_of:"))


def test_institutional_summary_needs_the_whole_institute(tokens):
    status, body = get("/dashboard/institutional-summary?period=2026", tokens["U-070"])
    assert status == 200 and body["items"]
    assert get("/dashboard/institutional-summary", tokens["U-051"])[0] == 403


def test_exports_carry_the_export_right_and_the_scope(tokens):
    status, csv = get("/export/kpi.csv?program=DEX", tokens["U-070"])     # MEL staff: export·rows
    assert status == 200
    assert csv.splitlines()[0] == "basis,kpi_id,level,entity_id,period,value,withheld"
    assert get("/export/kpi.csv?program=DEX", tokens["U-040"])[0] == 403  # partner: no export right
    status, csv = get("/export/finance.csv?program=DEX", tokens["U-070"])
    assert status == 200 and csv.splitlines()[0] == "project_id,year,budget_usd,expenditure_usd,currency,status"


EXPORT_FORMATS = {
    "csv": (b"basis,", "text/csv"),
    "xlsx": (b"PK\x03\x04", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
    "pdf": (b"%PDF", "application/pdf"),
    "sav": (b"$FL2", "application/x-spss-sav"),
    "dta": (b"<sta", "application/x-stata-dta"),
}


def test_every_export_format_is_the_same_rows(tokens):
    """Step 7: four more formats, one row set. The format is a rendering — it
    picks up the table `/export/kpi.csv` already built from the caller's
    covered projects — so xlsx, pdf, sav and dta cannot drift into serving rows
    the CSV would not serve. The parity checks need the optional export extra
    to READ the files back; the status codes and the file magic do not, so
    `make test` still means something without it."""
    token = tokens["U-070"]                                   # MEL staff: export·rows
    bodies = {}
    for fmt, (magic, content_type) in EXPORT_FORMATS.items():
        status, body, headers = fetch(f"/export/kpi.{fmt}?program=DEX", token)
        assert status == 200, (fmt, status, body[:200])
        assert body.startswith(magic), (fmt, body[:8])
        assert headers["content-type"].startswith(content_type), (fmt, headers["content-type"])
        assert f'filename="kpi-DEX.{fmt}"' in headers["content-disposition"], fmt
        bodies[fmt] = body

    csv_rows = [line.split(",") for line in bodies["csv"].decode().strip().splitlines()]
    header, expected = csv_rows[0], csv_rows[1:]
    assert header == ["basis", "kpi_id", "level", "entity_id", "period", "value", "withheld"]
    assert expected, "DEX has approved figures to export"

    openpyxl = pytest.importorskip("openpyxl", reason="the export extra is not installed")
    pyreadstat = pytest.importorskip("pyreadstat", reason="the export extra is not installed")

    import io

    sheet = openpyxl.load_workbook(io.BytesIO(bodies["xlsx"])).active
    # Row 1 title, row 2 provenance, row 3 blank, row 4 header, data from row 5.
    assert sheet["A1"].value == "KPI figures — DEX"
    assert "U-070" in sheet["A2"].value, "the file carries who exported it"
    assert [cell.value for cell in sheet[4]] == [
        "Basis", "KPI", "Level", "Entity", "Period", "Value", "Withheld",
    ]
    excel = [[cell.value for cell in row] for row in sheet.iter_rows(min_row=5)]
    assert len(excel) == len(expected)
    assert [str(cell) for cell in excel[0][:5]] == expected[0][:5]
    assert float(excel[0][5]) == float(expected[0][5]), "a figure stays a number, not a string"

    for fmt, reader in (("sav", pyreadstat.read_sav), ("dta", pyreadstat.read_dta)):
        with tempfile.NamedTemporaryFile(suffix="." + fmt) as handle:
            handle.write(bodies[fmt])
            handle.flush()
            frame, meta = reader(handle.name)
        assert list(frame.columns) == header, fmt
        assert meta.column_labels == [
            "Basis", "KPI", "Level", "Entity", "Period", "Value", "Withheld",
        ], fmt
        assert len(frame) == len(expected), fmt
        assert float(frame["value"].iloc[0]) == float(expected[0][5]), fmt


def test_the_kpi_export_narrows_to_the_period_the_screen_shows(tokens):
    """The scorecard shows one period, so its export button has to mean that
    period — an export button that quietly hands back the whole history is a
    file nobody can reconcile against the screen it came from."""
    token = tokens["U-070"]
    status, everything, _ = fetch("/export/kpi.csv?program=DEX", token)
    assert status == 200
    rows = [line.split(",") for line in everything.decode().strip().splitlines()[1:]]
    periods = sorted({row[4] for row in rows})
    assert len(periods) > 1, "DEX reports more than one period, or this proves nothing"

    period = periods[-1]
    status, narrowed, headers = fetch(f"/export/kpi.csv?program=DEX&period={period}", token)
    assert status == 200
    scoped = [line.split(",") for line in narrowed.decode().strip().splitlines()[1:]]
    assert scoped == [row for row in rows if row[4] == period]
    assert f'filename="kpi-DEX-{period}.csv"' in headers["content-disposition"]


def test_the_export_right_is_checked_in_every_format(tokens):
    """A format is not a side door: the 403 a partner gets on /export/kpi.csv is
    the same 403 in all five, because the right is checked while the rows are
    built, before anything is rendered."""
    for fmt in EXPORT_FORMATS:
        status, _, _ = fetch(f"/export/kpi.{fmt}?program=DEX", tokens["U-040"])   # partner
        assert status == 403, (fmt, status)
        status, _, _ = fetch(f"/export/finance.{fmt}?program=DEX", tokens["U-051"])  # donor
        assert status == 403, (fmt, status)


def test_writes_are_not_implemented(tokens):
    """The contract's write operations answer 501, not 404: a client written
    against the spec gets a diagnosis rather than a missing route."""
    for path in ("/admin/pull", "/records/R-001/validate", "/findings/F-001/disposition"):
        status, body = get(path, tokens["U-070"], method="POST")
        assert status == 501 and body["error"] == "not_implemented", (path, status)


def test_data_status_is_the_staging_monitor(tokens):
    """The monitor panel is scoped by the permission matrix, not the view set:
    administer·staging, which only data_manager holds. A caller without it sees
    no partial monitor at all — a partial batch list would read as a healthy
    pipeline while hiding the batch that failed."""
    status, body = get("/data-status", tokens["U-080"])          # data_manager
    assert status == 200 and body["sources"]
    row = body["sources"][0]
    assert {"source_system", "batch_id", "arrival_path", "status", "row_count"} <= set(row)
    assert body["last_run"]["status"] in ("running", "succeeded", "failed")
    assert body["open_findings"] >= 0 and body["inbox_pending"] >= 0
    assert get("/data-status", tokens["U-070"])[0] == 403        # MEL staff: no administer·staging
    assert get("/data-status", tokens["U-051"])[0] == 403        # donor


def post(path, token=None, body=None):
    """(status, parsed body). The one write the PoC API performs needs a JSON
    body, which `get` has no way to carry."""
    payload = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(BASE + path, data=payload, method="POST")
    if token:
        request.add_header("Authorization", "Bearer " + token)
    if payload:
        request.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            raw, status = response.read(), response.status
    except urllib.error.HTTPError as error:
        raw, status = error.read(), error.code
    try:
        return status, json.loads(raw)
    except (ValueError, UnicodeDecodeError):
        return status, raw.decode("utf-8", "replace")


# -----------------------------------------------------------------------------
# Alerts. The list is scoped three ways, one per level, and resolving is the one
# write this API performs.
# -----------------------------------------------------------------------------
def test_alerts_are_scoped_by_the_level_each_one_names(tokens):
    """A project alert needs that project, a programme alert needs some project
    of that programme, and an institution alert needs the whole institute —
    each the rule that already governs its level elsewhere in this API."""
    status, body = get("/alerts", tokens["U-080"])              # data_manager: everything
    assert status == 200, body
    everything = body["items"]
    assert everything, "the engine raised no alerts; run make engine"
    assert {"alert_id", "rule_id", "level", "severity", "message", "state"} <= set(everything[0])
    assert all(row["state"] == "open" for row in everything), "the default list is the open one"

    status, body = get("/alerts", tokens["U-011"])              # program_leader of one programme
    assert status == 200, body
    partial = body["items"]
    assert len(partial) < len(everything), "a partially-scoped caller saw the whole table"
    assert not [row for row in partial if row["level"] == "institution"], \
        "an institution-wide alert reached a caller who cannot see every project"

    # A donor has no live-KPI right at all, so there is no alert list for them.
    assert get("/alerts", tokens["U-051"])[0] == 403


def test_the_alert_list_can_be_asked_for_the_resolved_ones(tokens):
    for state in ("open", "resolved", "all"):
        status, body = get(f"/alerts?state={state}", tokens["U-080"])
        assert status == 200, (state, body)
        assert all(row["state"] == state for row in body["items"]) or state == "all"
    assert get("/alerts?state=nonsense", tokens["U-080"])[0] == 400


def test_resolving_an_alert_records_who_and_why_and_never_deletes_it(tokens):
    """The resolve action needs validate·finding, keeps the row (rule 4 in the
    same spirit as a finding's disposition) and refuses a second resolution
    rather than overwriting the first note.

    The test resolves a real alert and puts it back afterwards, so the suite can
    run twice: there is no unresolve endpoint, deliberately, because undoing a
    review decision over HTTP is not something the contract asks for.
    """
    from me_platform import db

    status, body = get("/alerts", tokens["U-080"])
    assert status == 200 and body["items"]
    alert = body["items"][0]
    alert_id = alert["alert_id"]

    # Visible to senior management, who may not resolve: viewing is not validating.
    assert get(f"/alerts/{alert_id}/resolve", tokens["U-001"], method="POST")[0] == 403

    try:
        status, resolved = post(f"/alerts/{alert_id}/resolve", tokens["U-080"],
                                {"note": "Checked against the register; the target was wrong."})
        assert status == 200, resolved
        assert resolved["state"] == "resolved"
        assert resolved["resolved_by"] == "U-080"
        assert resolved["resolved_at"]
        assert "target was wrong" in resolved["resolution_note"]
        assert resolved["message"] == alert["message"], "resolving rewrote the alert"

        # It has left the open list but not the table.
        assert alert_id not in [row["alert_id"] for row in get("/alerts", tokens["U-080"])[1]["items"]]
        assert alert_id in [row["alert_id"] for row in
                            get("/alerts?state=resolved", tokens["U-080"])[1]["items"]]

        status, again = post(f"/alerts/{alert_id}/resolve", tokens["U-080"], {"note": "second opinion"})
        assert status == 409 and again["error"] == "already_resolved", again
    finally:
        with db.connect() as conn, conn.cursor() as cur:
            cur.execute("UPDATE kpi.alert SET resolved_at = NULL, resolved_by = NULL, "
                        "resolution_note = NULL WHERE alert_id = %s", (alert_id,))
            conn.commit()


def test_an_alert_outside_the_scope_is_404_not_403(tokens):
    """The same rule as an invisible project: an alert names a programme and a
    figure, so confirming one exists would disclose both."""
    status, body = get("/alerts", tokens["U-080"])
    assert status == 200
    mine = {row["alert_id"] for row in get("/alerts", tokens["U-011"])[1]["items"]}
    elsewhere = [row["alert_id"] for row in body["items"] if row["alert_id"] not in mine]
    assert elsewhere, "U-011 can see every alert, so the 404 path is untested"
    status, refusal = get(f"/alerts/{elsewhere[0]}/resolve", tokens["U-011"], method="POST")
    assert status == 404 and refusal["error"] == "not_found", refusal


# -----------------------------------------------------------------------------
# The contribution drill-down as a file.
# -----------------------------------------------------------------------------
def _a_contribution_with_an_exclusion():
    from me_platform import db
    with db.connect() as conn, conn.cursor() as cur:
        cur.execute("""
            SELECT contribution_id, project_id, kpi_id, period_id,
                   record_count, excluded_flagged, excluded_duplicate
            FROM kpi.project_contribution
            WHERE excluded_duplicate + excluded_flagged > 0
            ORDER BY contribution_id DESC LIMIT 1""")
        return cur.fetchone()


def test_the_contribution_export_is_the_drilldown_the_screen_shows(tokens):
    """The file behind a figure: every record considered, with its disposition,
    and the arithmetic in the provenance line. This is what M&E sign-off ticks,
    so the row count has to equal what the screen claimed."""
    row = _a_contribution_with_an_exclusion()
    if row is None:
        pytest.skip("no contribution with an exclusion; run make engine")
    contribution_id, project, kpi, period, counted, flagged, duplicate = row

    status, raw, headers = fetch(f"/export/contributions/{contribution_id}.csv", tokens["U-080"])
    assert status == 200, raw[:200]
    assert "text/csv" in headers["content-type"]
    assert project in headers["content-disposition"]

    lines = [line for line in raw.decode().splitlines() if line.strip()]
    header, records = lines[0], lines[1:]
    assert header.split(",") == ["result_type", "source_table", "source_record_id",
                                 "entity_id", "included", "disposition"]
    assert len(records) == counted + flagged + duplicate, \
        "the file's rows and the contribution's arithmetic disagree"
    assert sum(1 for line in records if ",yes," in line) == counted
    for line in records:
        if ",no," in line:
            assert "duplicate_of:" in line or "flagged:" in line, line


def test_the_contribution_export_is_row_level_and_says_so(tokens):
    """`export·aggregate` is not enough for a record-level file. Senior
    management can read every figure and still gets 403 here — the aggregate
    right is a right to totals, and this export is the opposite of a total."""
    row = _a_contribution_with_an_exclusion()
    if row is None:
        pytest.skip("no contribution with an exclusion; run make engine")
    contribution_id = row[0]

    assert get(f"/export/contributions/{contribution_id}.csv", tokens["U-001"])[0] == 403
    # A caller who cannot see the project is told nothing about the contribution.
    assert get(f"/export/contributions/{contribution_id}.csv", tokens["U-051"])[0] == 404
    # And a format that does not exist is a bad request, not a missing route.
    assert get(f"/export/contributions/{contribution_id}.json", tokens["U-080"])[0] == 400
    assert get("/export/contributions/not-a-number.csv", tokens["U-080"])[0] == 400


def test_every_contribution_export_format_is_the_same_rows(tokens):
    """The step-7 claim, held for the third dataset too: one scoped table, five
    renderings of it."""
    row = _a_contribution_with_an_exclusion()
    if row is None:
        pytest.skip("no contribution with an exclusion; run make engine")
    contribution_id = row[0]

    status, raw, _ = fetch(f"/export/contributions/{contribution_id}.csv", tokens["U-080"])
    assert status == 200
    expected = [line.split(",") for line in raw.decode().splitlines() if line.strip()][1:]

    try:
        from openpyxl import load_workbook
    except ImportError:
        pytest.skip("the export extra is not installed: pip install -e '.[export]'")

    status, blob, _ = fetch(f"/export/contributions/{contribution_id}.xlsx", tokens["U-080"])
    assert status == 200, blob[:200]
    with tempfile.NamedTemporaryFile(suffix=".xlsx") as handle:
        handle.write(blob)
        handle.flush()
        sheet = load_workbook(handle.name).active
        rows = [[("" if cell is None else str(cell)) for cell in line]
                for line in sheet.iter_rows(values_only=True)]
    body = [line for line in rows if line and line[0] in {"variety_release", "kobo_submission", "proposal"}]
    assert len(body) == len(expected), (len(body), len(expected))
    for got, want in zip(body, expected):
        assert got[:4] == want[:4], (got, want)


# -----------------------------------------------------------------------------
# The institution screen's two endpoints (0015 and RoutesOverview.swift).
#
# /reference and /dashboard/overview are both deliberately NOT all-or-nothing,
# unlike /dashboard/institutional-summary, and that difference is the thing
# worth testing: the summary is a total and a partial total is a false one,
# while the rail is navigation and a programme leader should get their own
# programme rather than a 403 where the drill path ought to be.
# -----------------------------------------------------------------------------
def test_reference_is_the_axes_not_the_answers(tokens):
    """Every authenticated caller gets the year list and the categories.

    These are the shape of the question — the reporting calendar and the KPI
    catalogue's own headings. Scoping them would leak, by omission, which years
    a caller's projects were active in, while protecting nothing: the figures
    behind them are still filtered, and a year with nothing in it for this
    caller returns an empty screen.
    """
    for user in ("U-001", "U-020", "U-051"):
        status, body = get("/reference", tokens[user])
        assert status == 200, (user, status)
        assert body["years"] == sorted(body["years"], reverse=True) and body["years"]
        assert body["categories"], user
        assert body["categories"] == sorted(body["categories"], key=lambda c: c["sort_order"])
        assert body["min_group_size"] > 0
    assert get("/reference")[0] == 401


def test_the_overview_shows_partial_coverage_rather_than_hiding_it(tokens):
    """A programme the caller cannot wholly account for is listed without a total.

    Three outcomes were possible and only one is honest. Dropping the card says
    the programme does not exist. Showing the deduplicated figure hands over a
    total assembled from projects they cannot see. Listing it with `covered`
    false and no figure says "here, but not yours to total", which is what is
    actually the case.
    """
    status, senior = get("/dashboard/overview?period=2024", tokens["U-001"])
    assert status == 200
    dex = next(p for p in senior["programs"] if p["program_id"] == "DEX")
    assert dex["covered"] and dex["people_reached"] > 0
    assert senior["scope"]["whole_institute"]

    # U-020 leads two DEX projects and not the programme.
    status, partial = get("/dashboard/overview?period=2024", tokens["U-020"])
    assert status == 200
    theirs = next(p for p in partial["programs"] if p["program_id"] == "DEX")
    assert theirs["visible_projects"] < theirs["projects"]
    assert theirs["covered"] is False
    assert theirs.get("people_reached") is None, "a partial programme total was served"
    assert not partial["scope"]["whole_institute"]


def test_the_reach_figure_is_deduplicated_not_the_sum_of_the_years(tokens):
    """The card's "people reached" is the claim the screen makes out loud.

    It is a distinct count over the whole window (ssv.kpi_cumulative). Adding
    the yearly figures counts a person once per year they appeared in, and for
    this data that is nearly 60% too many — so the two must not be equal, and
    the cumulative must be the smaller.
    """
    _, overview = get("/dashboard/overview?period=2024", tokens["U-001"])
    dex = next(p for p in overview["programs"] if p["program_id"] == "DEX")
    _, figures = get("/kpi?basis=live&program=DEX&kpi=KPI+6", tokens["U-001"])
    yearly = [item["value"] for item in figures["items"]
              if item["level"] == "program" and item["period"].isdigit()
              and 2020 <= int(item["period"]) <= 2024]
    assert yearly, "no yearly programme figures to compare against"
    assert dex["people_reached"] < sum(yearly)
    assert dex["people_reached"] >= max(yearly)


def test_the_summary_nests_supplementary_kpis_under_their_parent(tokens):
    """KPI 6a arrives knowing it is a cut of KPI 6.

    The screen indents a child under its parent rather than listing them level
    with each other, and it cannot do that from the id: "KPI 12s" belongs to
    KPI 12 and "KPI 6a" to KPI 6, but nothing in the strings says so reliably.
    The catalogue does (org.kpi.parent_kpi_id), so the catalogue is asked.
    """
    status, body = get("/dashboard/institutional-summary?period=2026", tokens["U-001"])
    assert status == 200
    parents = {item["kpi_id"] for item in body["items"]}
    children = {item["kpi_id"]: item.get("parent_kpi_id") for item in body["items"]}
    assert children.get("KPI 4a") == "KPI 4"
    assert any(parent is None for parent in children.values()), "every KPI claims a parent"
    for kpi_id, parent in children.items():
        assert parent is None or parent in parents, (kpi_id, parent)


# --- screen 2, the programme scorecard ---------------------------------------


def test_the_project_cards_do_not_sum_to_the_programme_figure(tokens):
    """The claim screen 2 prints under its rail, held to the data.

    Around 6% of a programme's respondents appear in two of its projects. The
    programme figure counts each of them once and both project cards count them
    too, so the cards must add up to MORE than the programme total — and the
    programme total must still be at least the largest card, or the dedup has
    eaten someone it should not have.

    This is the arithmetic a reader will do by hand when they doubt the screen,
    so it is the arithmetic the test does.
    """
    status, body = get("/programs/DEX/overview?period=2024", tokens["U-001"])
    assert status == 200
    assert body["covered"] and body["people_reached"] > 0
    cards = [card["people_reached"] for card in body["items"] if card["people_reached"] is not None]
    assert len(cards) > 1, "a single project cannot demonstrate deduplication"
    assert sum(cards) > body["people_reached"], "the cards summed to the programme figure"
    assert body["people_reached"] >= max(cards)


def test_the_programme_window_is_the_data_not_the_calendar(tokens):
    """since_year/through_year describe years that have figures.

    The reporting calendar is seeded years ahead of the records. A window
    running to 2030 would put a cumulative count over five empty years and
    report it as the programme's reach, and the screen would say "2020-2030"
    under a figure that stops in 2025.
    """
    status, body = get("/programs/DEX/overview", tokens["U-001"])
    assert status == 200
    assert body["since_year"] <= body["through_year"]
    import datetime
    assert body["through_year"] <= datetime.date.today().year

    # A card's window never runs past the head's: the two describe one window.
    for card in body["items"]:
        if card["first_year"] is None:
            continue
        assert card["first_year"] >= body["since_year"]
        assert card["last_year"] <= body["through_year"]


def test_the_programme_rail_is_navigation_but_the_total_is_not(tokens):
    """Partial coverage gets the cards it can account for and no total.

    Same rule as /dashboard/overview one level up: the rail is how a reader gets
    to the next screen, so it is scoped, but a deduplicated programme figure has
    no partial version and is withheld rather than shrunk.
    """
    # U-020 leads two DEX projects and not the programme.
    status, body = get("/programs/DEX/overview?period=2024", tokens["U-020"])
    assert status == 200
    assert body["covered"] is False
    assert body.get("people_reached") is None, "a partial programme total was served"
    assert 0 < len(body["items"]) < body["projects"]
    assert all(card["covered"] for card in body["items"])

    # A programme with no visible project does not exist as far as this caller
    # is concerned — 404, not 403, so membership is not disclosed.
    assert get("/programs/CSC/overview", tokens["U-020"])[0] == 404
    assert get("/programs/DEX/overview")[0] == 401


def test_a_figure_arrives_knowing_what_it_is(tokens):
    """/kpi carries the catalogue with the number.

    A bare 51.5 cannot be rendered: the screen needs the unit to know it is a
    percentage, the two counts to show what it is a percentage OF, the parent to
    indent it under KPI 6, and the source to decide whether it belongs behind
    the admin disclosure. Fetching org.kpi separately would be a second request
    for data the first one joined anyway.
    """
    status, body = get("/kpi?basis=live&program=DEX&period=2024", tokens["U-001"])
    assert status == 200
    rows = {item["kpi_id"]: item for item in body["items"] if item["level"] == "program"}
    assert rows, "no programme rows for a caller covering the whole programme"
    for item in rows.values():
        assert item["kpi_name"] and item["category"] and item["unit"] and item["source"]
        assert item["status"] in {"on_track", "attention_required", "off_track", "no_target"}
    assert rows["KPI 6a"]["parent_kpi_id"] == "KPI 6"
    # A percentage carries both counts, and its value is the one they make.
    percentage = rows["KPI 6a"]
    assert percentage["denominator"] and percentage["numerator"]
    assert abs(percentage["value"] - 100.0 * percentage["numerator"] / percentage["denominator"]) < 0.1


def test_a_quarter_is_never_judged_against_a_yearly_target(tokens):
    """org.kpi_target is annual, so a quarterly row carries no target.

    Prorating a year's target across four quarters would invent a figure nobody
    set and then mark a quarter off track against it. The engine takes the same
    view (me_platform/engine/run.py writes kpi.program_result for annual periods
    only), and the API has to agree with the engine or the screen and the export
    will disagree with each other.
    """
    status, body = get("/kpi?basis=live&program=DEX", tokens["U-001"])
    assert status == 200
    quarterly = [item for item in body["items"] if "-Q" in item["period"]]
    assert quarterly, "no quarterly rows to check"
    assert all(item.get("target") is None for item in quarterly)
    # Never a VERDICT. "no_target" is the usual answer; a quarter whose group is
    # below the reporting threshold answers "not_reported" instead, which is also
    # not a judgement against a target. What must never appear is one of the
    # three statuses that can only be reached by comparing a value to one.
    verdicts = {"on_track", "attention_required", "off_track"}
    assert all(item["status"] not in verdicts for item in quarterly)


# --- screen 3, the project page ----------------------------------------------


def test_the_yearly_columns_do_not_sum_to_the_window_figure(tokens):
    """The claim screen 3 prints above its table, held to the data.

    A year's figure is the distinct people seen in that year; the window figure
    counts each person once across every year. Anyone appearing in two years is
    in two of the columns and in the window figure once, so the columns must add
    up to MORE than the window figure — and the window figure must be at least
    the largest single year, because a person seen in the busiest year is in the
    window too. Both bounds, because either one alone would also be satisfied by
    a figure that was simply wrong.
    """
    status, body = get("/projects/DEX-01/overview?period=2024", tokens["U-001"])
    assert status == 200

    reach = next(item for item in body["cumulative"] if item["kpi_id"] == "KPI 6")
    window = reach["value"]

    status, figures = get("/kpi?basis=live&program=DEX&kpi=KPI+6", tokens["U-001"])
    assert status == 200
    yearly = {
        item["period"]: item["value"]
        for item in figures["items"]
        if item["level"] == "project"
        and item["entity_id"] == "DEX-01"
        and "-Q" not in item["period"]
        and int(item["period"]) <= 2024
    }
    assert len(yearly) > 1, "one year cannot demonstrate the point"
    assert sum(yearly.values()) > window
    assert window >= max(yearly.values())


def test_a_window_figure_is_only_offered_where_it_can_be_deduplicated(tokens):
    """No cumulative row for the publication KPIs, and that is the honest answer.

    ssv.kpi_cumulative runs on the event spine, which carries the entities that
    can be recognised as the same one twice — respondents, students, trainees. A
    paper is not in it. Summing five years of papers into a "since 2020" column
    would be arithmetic the warehouse deliberately declined to do, so the column
    holds no row at all and the screen shows an em dash.
    """
    status, body = get("/projects/DEX-01/overview?period=2024", tokens["U-001"])
    assert status == 200
    offered = {item["kpi_id"] for item in body["cumulative"]}
    assert "KPI 6" in offered, "the respondent count deduplicates across years"
    assert not offered & {"KPI 1", "KPI 2", "KPI 3"}, "papers have no window figure"


def test_a_small_group_withholds_the_share_and_keeps_its_size(tokens):
    """The reporting threshold, end to end, on both the figure and its split.

    AFPBA-CRISPR trained fifteen national scientists in 2024. The share of them who
    are female is withheld — a share of sixteen people is unstable and, next to
    enough other columns, identifying — and so is the sex split behind it. What
    survives is the group size, because it is the REASON, and a suppression
    notice that cannot say how small the group was teaches the reader to ignore
    every future one.

    The numerator goes with the value. "8 of 15" is exactly the split the policy
    exists to withhold, and publishing it beside a withheld percentage would
    hand over the figure twice.
    """
    status, body = get("/projects/AFPBA-CRISPR/overview?period=2024", tokens["U-001"])
    assert status == 200
    threshold = body["min_group_size"]

    share = next(item for item in body["cumulative"] if item["kpi_id"] == "KPI 7a")
    assert share["suppressed"] is True
    assert share.get("value") is None
    assert share.get("numerator") is None
    assert 0 < share["denominator"] < threshold

    split = [item for item in body["split"] if item["kpi_id"] == "KPI 7"]
    assert split, "no split to check"
    for cell in split:
        assert cell["suppressed"] is True
        assert cell.get("numerator") is None
        assert cell.get("share") is None
        assert 0 < cell["group_size"] < threshold


def test_the_period_figures_honour_the_same_threshold_as_the_window(tokens):
    """The leak this endpoint closed, held shut.

    /kpi reads kpi.kpi_value — the engine's output — and so inherits nothing
    from ssv.kpi_period_reported, which is where 0015 put the small-group
    policy. Without the policy restated on this endpoint the project screen
    withheld the window figure while the table beside it published the same
    group's share for every single year, and the export next to that handed it
    over as a CSV. A threshold one reader of the warehouse does not honour is
    not a threshold.

    A withheld figure also loses its status. The status is derived from the
    value, so keeping it would announce which side of the target the hidden
    number fell on.
    """
    status, body = get("/kpi?basis=live&program=DEX", tokens["U-001"])
    assert status == 200
    withheld = [item for item in body["items"] if item["suppressed"]]
    assert withheld, "no withheld rows in DEX to check"
    for item in withheld:
        assert item.get("value") is None
        assert item.get("numerator") is None
        assert item["status"] == "not_reported"
        assert item["denominator"] is not None, "the group size is the reason"


def test_a_count_of_proposals_is_never_withheld(tokens):
    """The threshold protects people, and applying it to everything breaks it.

    "% of approved proposals with a GYSI component" runs on ten to thirty
    proposals a year. A blanket n<30 rule would blank that out institution-wide
    along with KPI 19 and KPI 20 — real, publishable figures — and teach every
    reader to scroll past the suppression notice. org.kpi.counts_people is what
    decides, so a proposal share stays visible however few proposals there were.
    """
    status, body = get("/kpi?basis=live&program=BREED-CAS", tokens["U-001"])
    assert status == 200
    proposals = [
        item
        for item in body["items"]
        if item["kpi_id"] in {"KPI 18", "KPI 19", "KPI 20"}
        and item.get("denominator") is not None
    ]
    assert proposals, "no proposal shares to check"
    small = [item for item in proposals if item["denominator"] < 30]
    assert small, "no proposal share small enough to make the point"
    assert all(item["suppressed"] is False for item in small)
    assert all(item.get("value") is not None for item in small)


def test_a_window_figure_has_no_approved_basis(tokens):
    """403 rather than a substitute, for a caller who may not see live figures.

    Approval is granted per period and "since 2020" is not a period. Serving
    this endpoint on the approved basis would mean either inventing an approval
    nobody gave or adding five approved years into a distinct count, which is
    rule 3. A researcher can see every project and reads the identity, partners
    and findings panels; where the cumulative figures would be, they get a
    sentence saying why they are not.
    """
    status, body = get("/projects/DEX-01/overview", tokens["U-100"])
    assert status == 403
    assert "live" in body["message"]

    # Still visible, though: the 403 is about the basis, not about the project.
    status, _ = get("/projects/DEX-01", tokens["U-100"])
    assert status == 200


def test_an_invisible_project_does_not_disclose_itself_through_the_overview(tokens):
    """404, not 403, and the same answer the detail route gives.

    A new endpoint on an existing resource is the usual way an access boundary
    springs a leak: 403 here would confirm DEX-01 exists to a donor whose view
    set does not contain it, which is precisely what /projects/DEX-01 refuses to
    do.
    """
    status, _ = get("/projects/DEX-01/overview", tokens["U-051"])
    assert status == 404
    status, _ = get("/projects/DEX-01", tokens["U-051"])
    assert status == 404


def test_the_export_carries_the_threshold_the_screen_does(tokens):
    """The file must not hand over what the screen withheld.

    This is the failure 0015 was written to prevent, in the exact form its
    comment warned about: a threshold enforced in a component is a threshold the
    CSV next to it does not have. /export/kpi.csv reads kpi.kpi_value directly
    and inherited nothing from ssv.kpi_period_reported, so it published every
    share the project screen refused to show.

    The approved basis carries no small groups in the demo data — approval runs
    to 2025 Q1 and Q2 only — so this asserts the CONTRACT rather than a withheld
    row: the column exists, and no row ever carries both a value and a reason for
    not having one. The live-basis withholding is held by
    test_the_period_figures_honour_the_same_threshold_as_the_window, where there
    are over a thousand rows to check.
    """
    status, body = get("/export/kpi.csv?program=DEX", tokens["U-001"])
    assert status == 200

    lines = [line for line in body.splitlines() if line.strip()]
    header = lines[0].split(",")
    assert header[-1] == "withheld", "the export must say when it is withholding"
    value_at, withheld_at = header.index("value"), header.index("withheld")

    for line in lines[1:]:
        cells = line.split(",")
        has_value = cells[value_at].strip() != ""
        has_reason = cells[withheld_at].strip() != ""
        assert has_value != has_reason, f"a row is both reported and withheld: {line}"
        if has_reason:
            assert "group of" in cells[withheld_at], "a withheld row must say how small"


# --- screen 4, the comparison ------------------------------------------------
#
# GET /kpi/{id}/compare answers one question — this KPI across this axis — and
# the tests below are all about the same hazard: bars side by side are an
# invitation to add them up, and on most of these KPIs the sum is not the total.
# The endpoint therefore has to say three things the client cannot work out for
# itself: whether adding is defined at all, what the enclosing figure is, and how
# many entities are genuinely counted twice.
# -----------------------------------------------------------------------------
def _compare(path, token):
    status, body = get(path, token)
    assert status == 200, f"{path} answered {status}: {body}"
    # Vapor omits a null rather than sending one, here as everywhere else in this
    # API, so every optional field is read with .get() below. An absent `summed`
    # and a null `summed` are the same statement: this comparison has no sum.
    return body


def _spine_overlap(kpi_id, year, by, projects):
    """Entities appearing under more than one project or programme, counted
    straight off ssv.kpi_event. The endpoint's own answer is compared against
    this rather than against arithmetic on its other fields, so a mistake in the
    SQL cannot be confirmed by the test that is supposed to catch it."""
    from me_platform import db
    column = "project_id" if by == "projects" else "program_id"
    with db.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT count(*) FROM (
              SELECT entity FROM ssv.kpi_event
              WHERE kpi_id = %s
                AND extract(year FROM occurred_on)::int = %s
                AND project_id = ANY(%s)
              GROUP BY entity HAVING count(DISTINCT {column}) > 1
            ) shared
            """,
            (kpi_id, year, list(projects)),
        )
        return cur.fetchone()[0]


def _projects_of(program):
    from me_platform import db
    with db.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT project_id FROM org.project WHERE program_id = %s", (program,))
        return [row[0] for row in cur.fetchall()]


def test_the_rows_of_a_comparison_do_not_add_up_to_its_total(tokens):
    """The claim screen 4 prints under its bars, held to the data.

    DEX's five projects report 756 delivery partners between them and the
    programme reports 755. Both are right: one person was trained by two of the
    projects, and a distinct count counts them once at each level. The endpoint
    has to hand over both figures, because a screen that shows only the bars
    invites the addition and a screen that shows only the total invites the
    reader to think the bars are wrong.
    """
    body = _compare("/kpi/KPI%206/compare?axis=projects&program=DEX&year=2024", tokens["U-001"])

    assert body.get("summed") is not None, "a distinct count may be added up, and the sum is the point"
    assert body.get("total") is not None, "U-001 covers DEX in full, so the programme figure is there"
    assert body["summed"] > body["total"]["value"], (
        "the parts must exceed the deduplicated whole, or this KPI has no overlap to explain"
    )

    # And the excess is accounted for, not left as an unexplained discrepancy.
    assert body["shared_entities"] == _spine_overlap(
        "KPI 6", 2024, "projects", _projects_of("DEX")
    )


def test_the_overlap_is_counted_on_the_spine_not_inferred_from_the_difference(tokens):
    """`summed - total` is not the number of entities counted twice.

    Someone appearing under three programmes adds two to that difference and is
    one person. KPI 7 in 2024 is exactly that case: the programmes add to more
    than the institute figure by rather more than the number of people involved.
    Reporting the difference as a headcount would be a small, confident, wrong
    sentence — so the endpoint counts the entities instead, and this test fails
    if it ever goes back to subtracting.
    """
    body = _compare("/kpi/KPI%207/compare?axis=programs&year=2024", tokens["U-001"])
    difference = body["summed"] - body["total"]["value"]
    shared = body.get("shared_entities")

    assert shared is not None
    assert 0 < shared < difference, (
        "this test needs a KPI where somebody is in three programmes; "
        f"difference {difference}, shared {shared}"
    )

    every_project = []
    for program in body["rows"]:
        every_project += _projects_of(program["entity_id"])
    assert shared == _spine_overlap("KPI 7", 2024, "programs", every_project)


def test_no_overlap_is_claimed_for_a_kpi_that_never_reaches_the_spine(tokens):
    """Null, not zero, and the difference reported without an explanation for it.

    KPI 1 is a `sum` whose roll-up is distinct by DOI, so its four reporting
    programmes add to more papers than the institute published — the same paper,
    co-authored across two programmes, counted once in each. The publication
    records are not on ssv.kpi_event, so the warehouse cannot say how many
    papers those are. Zero here would be a finding the data does not support:
    "nobody overlaps" and "nothing was checked for overlap" are different facts,
    and the screen's wording depends on which one it has been given.
    """
    body = _compare("/kpi/KPI%201/compare?axis=programs&year=2024", tokens["U-001"])

    assert body.get("summed") is not None and body.get("total") is not None
    assert body["summed"] != body["total"]["value"], "KPI 1's parts should exceed its whole"
    assert body.get("shared_entities") is None, (
        "an uncheckable overlap must not be reported as no overlap"
    )
    assert body["kpi"].get("dedup_key"), (
        "the screen explains the difference from the dedup key, so it has to be sent"
    )


def test_a_percentage_is_never_offered_as_a_sum(tokens):
    """Rule 3's first prohibition, enforced where the temptation is.

    Every number needed to add these up is on the response, so refusing to add
    them in the client would be a decision the client could quietly reverse. The
    server says instead that the sum does not exist, and null is not a value a
    screen can print by accident.
    """
    for kpi in ("KPI%206a", "KPI%2018"):
        body = _compare(f"/kpi/{kpi}/compare?axis=projects&program=DEX&year=2024", tokens["U-001"])
        if not body["rows"]:
            continue
        assert body["kpi"]["agg_rule"] == "percentage"
        assert body.get("summed") is None, f"{kpi} was offered as a sum of percentages"


def test_the_child_percentage_is_read_from_the_catalogue(tokens):
    """The second panel is KPI 6a because org.kpi says so, not because the
    client knows that 6a follows 6.

    Rule 1: one catalogue. A lookup table in the frontend mapping parents to
    children is a second copy of the hierarchy, and it would be wrong the first
    time MELIA adds a child KPI. The rows come back in the parent's order too, so
    the magnitudes panel and the shares panel can be read across; sorting each on
    its own values would put a project third in one and fifth in the other with
    nothing on the screen saying why.
    """
    body = _compare("/kpi/KPI%206/compare?axis=projects&program=DEX&year=2024", tokens["U-001"])

    assert body.get("child") is not None
    assert body["child"]["parent_kpi_id"] == "KPI 6"
    assert body["child"]["agg_rule"] == "percentage"
    assert [row["entity_id"] for row in body["child_rows"]] == [
        row["entity_id"] for row in body["rows"]
    ], "the two panels must be in one order"


def test_a_small_group_on_the_axis_withholds_the_share_and_keeps_its_size(tokens):
    """The same policy as screens 1, 2 and 3, on the axis where it is most
    visible: a comparison of fourteen programmes with seven of them withheld.

    The value and the numerator go — "8 of 15" is the split the threshold exists
    to withhold — and the denominator stays, because the group size is the reason
    and a notice that cannot say how small the group was teaches readers to
    ignore the next one.
    """
    body = _compare("/kpi/KPI%207/compare?axis=programs&year=2024", tokens["U-001"])
    threshold = body["min_group_size"]
    withheld = [row for row in body["child_rows"] if row["suppressed"]]
    assert withheld, f"no programme reports KPI 7a to fewer than {threshold} people"

    for row in withheld:
        assert row.get("value") is None, "a withheld share must not carry its value"
        assert row.get("numerator") is None, "nor its numerator, which is the same split"
        assert row["denominator"] is not None and row["denominator"] < threshold
        assert row["status"] in (None, "not_reported"), (
            "a status computed from a withheld value publishes the verdict on it"
        )

    for row in body["child_rows"]:
        assert not (row["suppressed"] and row.get("value") is not None), (
            "no row may carry both a figure and a reason for not having one"
        )


def test_an_entity_with_no_figure_keeps_its_place_on_the_axis(tokens):
    """DEX-03 reported no delivery partners in 2024 and is still in the answer.

    Dropping it would show four bars for a programme of five projects, which
    tells the reader something false about the portfolio. It comes back with a
    null value and `suppressed` false — a different nothing from a withheld
    figure, and the screen says so in different words.
    """
    body = _compare("/kpi/KPI%206/compare?axis=projects&program=DEX&year=2024", tokens["U-001"])

    assert len(body["rows"]) == len(_projects_of("DEX")), (
        "every project of a fully covered programme belongs on the axis"
    )
    silent = [row for row in body["rows"] if row.get("value") is None and not row["suppressed"]]
    assert silent, "DEX-03 has no KPI 6 figure for 2024 and should be here saying so"
    assert all(row.get("numerator") is None for row in silent)


def test_a_sum_over_part_of_a_portfolio_is_not_offered(tokens):
    """A project leader sees two of DEX's five projects, and gets no sum.

    Adding two of five and printing the result next to no programme figure is the
    most plausible way for this screen to tell a lie: nothing on it would be
    false, and the number would look like the programme. So the sum is withheld
    along with the total, and the count of what is missing is sent instead.
    """
    body = _compare("/kpi/KPI%206/compare?axis=projects&program=DEX&year=2024", tokens["U-020"])

    assert body["partial_entities"] > 0, "U-020 covers part of DEX"
    assert body.get("total") is None, "a programme figure needs every project of the programme"
    assert body.get("summed") is None, "and a sum over part of one must not stand in for it"


def test_the_comparison_answers_the_same_gate_as_the_kpi_route(tokens):
    """404 outside the view set, 403 inside it without the right.

    A new endpoint on an existing resource is the usual way an access boundary
    springs a leak. 403 for a programme a donor cannot see would confirm it
    exists; 404 for one they can see but have no live-KPI right over would hide
    a refusal they are entitled to understand.
    """
    status, _ = get("/kpi/KPI%206/compare?axis=projects&program=DEX", tokens["U-051"])
    assert status == 404, "not in the view set: existence is not disclosed"

    status, body = get("/kpi/KPI%206/compare?axis=projects&program=DEX", tokens["U-100"])
    assert status == 403, "visible, but no live-KPI right"
    assert "kpi_live" in body["message"]

    # The programme axis needs at least one programme the caller covers whole.
    status, _ = get("/kpi/KPI%206/compare?axis=programs", tokens["U-020"])
    assert status == 403

    # And the approved basis is a different right, which the external roles have.
    status, _ = get(
        "/kpi/KPI%206/compare?axis=projects&program=DEX&basis=approved", tokens["U-100"]
    )
    assert status == 200


def test_a_drilldown_the_engine_never_built_is_not_a_scope_answer(tokens):
    """An empty answer, not a 404.

    Every other 404 in this API means "no entity of that code is in your view
    set", and the dashboard renders it in those words. The engine builds
    contributions for the count-type KPIs only, so asking for another KPI's is a
    well-formed question about a thing the caller may see with nothing behind it.
    Answering 404 told a programme lead that KPI 7 was not in their view set,
    which was untrue — and an untrue refusal teaches people to distrust the real
    ones.
    """
    status, body = get("/kpi/KPI%202/contributions?program=DEX", tokens["U-001"])
    assert status == 200, "no drill-down is not the same as no such project"
    assert body["items"] == []

    # The scope answer is still a scope answer.
    status, _ = get("/kpi/KPI%206/contributions?program=DEX", tokens["U-051"])
    assert status == 404
