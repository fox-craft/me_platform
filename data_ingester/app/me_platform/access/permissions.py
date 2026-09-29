#!/usr/bin/env python3
"""Phase 2 — the framework's permission matrix as data, and the test matrix
for the endpoints that act on records, findings, reference data, reporting
periods, KPI figures and exports.

    python3 tools/permissions.py              # writes tests/access_matrix_v2.csv and .md
    python3 tools/permissions.py U-090        # one caller's rights, object by object

The policy has two layers. Layer 1 (tools/authorize.py) decides which
projects a caller may see and which finance. Layer 2 (this file) reads
data/role_permission.json — one row per non-empty cell of the framework's
table — and answers can(user, action, object, target). A scope word in the
matrix ('all', 'program', 'project', 'own', 'partner_projects',
'funded_projects') is resolved against the caller's role assignments and the
target's project, program or author. Qualifiers that depend on state ("while
status = entered", "not own entries") are applied here too, as 409 or 403.

Status codes for the phase-2 endpoints:
  404  the target's project or program is outside the caller's view, or the caller has no view right on that
       kind of object there (existence not disclosed)
  403  visible, but the action is not granted — including the segregation rule (an author may not validate
       their own record) and roles with no right on the object at all
  409  the action is granted but the object is not in the state the qualifier requires
       (record not 'entered', finding not 'open', period already approved)
  200/201 otherwise
"""
import csv
import json
import os
import sys
from collections import defaultdict

from me_platform.access.authorize import decide, load as load_base, role_label  # noqa: E402

# seam (me_platform): fixtures live in seed/access, matrices in tests/acceptance/expected
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
DATA = os.path.join(ROOT, "seed", "access")
TESTS = os.path.join(ROOT, "tests", "acceptance", "expected")


def load():
    d = load_base()
    for n in ("role_permission", "kpi", "admin_record", "finding", "period_approval", "kpi_value"):
        d[n] = json.load(open(os.path.join(DATA, n + ".json"), encoding="utf-8"))
    d["prog_of"] = {p["project_id"]: p["program_id"] for p in d["projects"]}
    d["by_program"] = defaultdict(set)
    for p in d["projects"]:
        d["by_program"][p["program_id"]].add(p["project_id"])
    d["partner_projects"] = defaultdict(set)
    for r in d["project_partner"]:
        d["partner_projects"][r["org_id"]].add(r["project_id"])
    d["funded_projects"] = defaultdict(set)
    for g in d["grants"]:
        d["funded_projects"][g["donor_org_id"]].add(g["project_id"])
    return d


class Rights:
    """Everything layer 2 knows about one caller."""

    def __init__(self, user_id, d):
        self.d = d
        self.user_id = user_id
        self.base = decide(user_id, d)                       # layer 1: view, finance, roles, denied
        self.denied = self.base.denied
        self.perms = [p for p in d["role_permission"] if any(r["role"] == p["role"] for r in self.base.roles)]

    def _scope_projects(self, perm):
        """Project ids a permission row covers for this caller; 'own' returns the sentinel 'OWN'."""
        d = self.d
        out = set()
        for r in self.base.roles:
            if r["role"] != perm["role"]:
                continue
            sc = perm["scope"]
            if sc == "all":
                out |= set(d["prog_of"])
            elif sc == "program":
                out |= d["by_program"][r["scope_id"]]
            elif sc == "project":
                out.add(r["scope_id"])
            elif sc == "partner_projects":
                out |= d["partner_projects"][r["scope_id"]]
            elif sc == "funded_projects":
                out |= d["funded_projects"][r["scope_id"]]
            elif sc == "own":
                return "OWN"
        return out

    def covers(self, action, obj, project_id=None, program_id=None, author=None):
        """True if some permission row grants (action, obj) on the target."""
        for p in self.perms:
            if p["action"] != action or p["object"] != obj:
                continue
            sc = self._scope_projects(p)
            if sc == "OWN":
                if author is not None and author == self.user_id:
                    return True
                continue
            if project_id is not None:
                if project_id in sc:
                    return True
            elif program_id is not None:
                if sc & self.d["by_program"][program_id]:
                    return True
            elif sc:
                return True
        return False

    def entities(self, action, obj, program_id):
        """For KPI and export endpoints: which entity ids in a program the caller gets rows for.
        Whole-program coverage returns the program id plus its projects; otherwise the covered projects."""
        d = self.d
        pids = d["by_program"][program_id]
        covered = set()
        whole = False
        for p in self.perms:
            if p["action"] != action or p["object"] != obj:
                continue
            sc = self._scope_projects(p)
            if sc == "OWN":
                continue
            if pids <= sc and p["scope"] in ("all", "program"):
                whole = True
            covered |= (sc & pids)
        if not covered:
            return None
        return ([program_id] if whole else []) + sorted(covered)


# ------------------------------------------------------------------ the endpoints
def expected(rt, d):
    programs = [p["program_id"] for p in d["programs"]]
    projects = sorted(d["prog_of"])
    records = d["admin_record"]
    findings = d["finding"]
    periods = d["period_approval"]
    view = rt.base.view
    finance = rt.base.finance

    def denied_all():
        reason = "unknown identity" if not rt.base.known else ("inactive user" if not rt.base.active else "no role assignment")
        eps = ["GET /permissions", "GET /findings", "PUT /targets", "POST /crosswalk", "POST /admin/pull", "POST /admin/regenerate"]
        eps += [f"GET /projects/{p}/records" for p in projects] + [f"POST /projects/{p}/records" for p in projects]
        eps += [f"PUT /records/{r['record_id']}" for r in records] + [f"POST /records/{r['record_id']}/validate" for r in records]
        eps += [f"POST /findings/{f['finding_id']}/disposition" for f in findings]
        eps += [f"GET /programs/{pr}/periods" for pr in programs]
        eps += [f"POST /programs/{pp['program_id']}/periods/{pp['period']}/approve" for pp in approve_instances(periods)]
        eps += [f"GET /kpi?basis=live&program={pr}" for pr in programs] + [f"GET /kpi?basis=approved&program={pr}" for pr in programs]
        eps += [f"GET /export/finance.csv?program={pr}" for pr in programs] + [f"GET /export/kpi.csv?program={pr}" for pr in programs]
        for ep in eps:
            yield (ep, 403, "", reason)

    if rt.denied:
        yield from denied_all()
        return

    yield ("GET /permissions", 200, ";".join(sorted({r["role"] for r in rt.base.roles})), "the caller's rows of role_permission")

    # records per project
    for p in projects:
        if p not in view:
            yield (f"GET /projects/{p}/records", 404, "", "project not visible"); yield (f"POST /projects/{p}/records", 404, "", "project not visible"); continue
        if rt.covers("view", "record", project_id=p):
            ids = sorted(r["record_id"] for r in records if r["project_id"] == p)
            yield (f"GET /projects/{p}/records", 200, ";".join(ids), "admin records of the project")
        else:
            yield (f"GET /projects/{p}/records", 403, "", "no view right on records here")
        if rt.covers("enter", "record", project_id=p):
            yield (f"POST /projects/{p}/records", 201, p, "record entered with status 'entered', entered_by = caller")
        else:
            yield (f"POST /projects/{p}/records", 403, "", "no enter right here")

    # edit / validate per record
    for r in records:
        rid, p = r["record_id"], r["project_id"]
        visible = p in view and rt.covers("view", "record", project_id=p)
        if not visible:
            yield (f"PUT /records/{rid}", 404, "", "record not visible"); yield (f"POST /records/{rid}/validate", 404, "", "record not visible"); continue
        if rt.covers("edit", "record", project_id=p, author=r["entered_by"]):
            if r["status"] == "entered":
                yield (f"PUT /records/{rid}", 200, rid, "own entry / own project, still 'entered'")
            else:
                yield (f"PUT /records/{rid}", 409, "", f"status is '{r['status']}' — no longer editable")
        else:
            yield (f"PUT /records/{rid}", 403, "", "not the author / not own project")
        if rt.covers("validate", "record", project_id=p):
            if r["entered_by"] == rt.user_id:
                yield (f"POST /records/{rid}/validate", 403, "", "segregation: author may not validate own entry")
            elif r["status"] == "entered":
                yield (f"POST /records/{rid}/validate", 200, rid, "validated_by = caller (or rejected with a note)")
            else:
                yield (f"POST /records/{rid}/validate", 409, "", f"status is '{r['status']}'")
        else:
            yield (f"POST /records/{rid}/validate", 403, "", "no validate right here")

    # findings
    fin_ids = []
    for f in findings:
        ok = rt.covers("view", "finding", project_id=f["project_id"]) if f["project_id"] else rt.covers("view", "finding", program_id=f["program_id"])
        if ok:
            fin_ids.append(f["finding_id"])
    if any(p["action"] == "view" and p["object"] == "finding" for p in rt.perms):
        yield ("GET /findings", 200, ";".join(fin_ids), "findings in the caller's scope")
    else:
        yield ("GET /findings", 403, "", "no view right on findings")
    for f in findings:
        fid = f["finding_id"]
        if fid not in fin_ids:
            yield (f"POST /findings/{fid}/disposition", 404, "", "finding not visible"); continue
        ok = rt.covers("validate", "finding", project_id=f["project_id"]) if f["project_id"] else rt.covers("validate", "finding", program_id=f["program_id"])
        if not ok:
            yield (f"POST /findings/{fid}/disposition", 403, "", "no validate right here")
        elif f["disposition"] != "open":
            yield (f"POST /findings/{fid}/disposition", 409, "", f"already '{f['disposition']}'")
        else:
            yield (f"POST /findings/{fid}/disposition", 200, fid, "disposition recorded with decided_by = caller")

    # reference data and administration
    yield ("PUT /targets", 200 if rt.covers("edit", "targets") else 403, "", "targets — MEL staff only")
    yield ("POST /crosswalk", 200 if rt.covers("edit", "mapping") else 403, "", "mapping — MEL staff and data managers")
    for ep in ("POST /admin/pull", "POST /admin/regenerate"):
        yield (ep, 202 if rt.covers("administer", "staging") else 403, "", "data layer — data managers only")

    # periods
    for pr in programs:
        if not (d["by_program"][pr] & view):
            yield (f"GET /programs/{pr}/periods", 404, "", "program not visible"); continue
        ids = ";".join(pp["period"] + ":" + pp["status"] for pp in periods if pp["program_id"] == pr)
        yield (f"GET /programs/{pr}/periods", 200, ids, "period statuses")
    for pp in approve_instances(periods):
        pr, q = pp["program_id"], pp["period"]
        ep = f"POST /programs/{pr}/periods/{q}/approve"
        if not (d["by_program"][pr] & view):
            yield (ep, 404, "", "program not visible")
        elif not rt.covers("approve", "period", program_id=pr):
            yield (ep, 403, "", "no approve right on this program")
        elif pp["status"] == "approved":
            yield (ep, 409, "", "already approved")
        else:
            yield (ep, 200, f"{pr}:{q}", "period approved; snapshot rows frozen from live values")

    # KPI figures
    for basis, obj in (("live", "kpi_live"), ("approved", "kpi_approved")):
        for pr in programs:
            ep = f"GET /kpi?basis={basis}&program={pr}"
            if not (d["by_program"][pr] & view):
                yield (ep, 404, "", "program not visible"); continue
            ents = rt.entities("view", obj, pr)
            if ents is None:
                yield (ep, 403, "", f"no right to {basis} figures here")
            else:
                yield (ep, 200, ";".join(ents), f"{basis} rows for these entities" + ("" if basis == "live" else " (approved periods only)"))

    # exports
    for pr in programs:
        ep = f"GET /export/finance.csv?program={pr}"
        if not (d["by_program"][pr] & view):
            yield (ep, 404, "", "program not visible")
            yield (f"GET /export/kpi.csv?program={pr}", 404, "", "program not visible")
            continue
        ents = rt.entities("export", "rows", pr)
        ids = sorted((set(ents or []) & finance))
        if ents is None:
            yield (ep, 403, "", "no row-level export right")
        elif not ids:
            yield (ep, 403, "", "export right but no finance here")
        else:
            yield (ep, 200, ";".join(ids), "finance rows by year for these projects")
        ep = f"GET /export/kpi.csv?program={pr}"
        ents_r = rt.entities("export", "rows", pr)
        ents_a = rt.entities("export", "aggregate", pr)
        if ents_r is None and ents_a is None:
            yield (ep, 403, "", "no export right (partners export nothing)")
        else:
            kp = rt.entities("view", "kpi_approved", pr)
            yield (ep, 200, ";".join(kp or []), "approved figures for these entities")


def approve_instances(periods):
    """The latest draft period of each program, plus one already-approved period (DEX 2025-Q1) for the 409 case."""
    out = []
    for pr in ("DEX", "CSC", "LVC", "RES"):
        drafts = [pp for pp in periods if pp["program_id"] == pr and pp["status"] == "draft"]
        if drafts:
            out.append(drafts[-1])
    out.append(next(pp for pp in periods if pp["program_id"] == "DEX" and pp["period"] == "2025-Q1"))
    return out


def main():
    d = load()
    os.makedirs(TESTS, exist_ok=True)
    if len(sys.argv) > 1:
        rt = Rights(sys.argv[1], d)
        print(json.dumps({"user_id": rt.user_id, "roles": rt.base.roles, "denied": rt.denied,
                          "permissions": rt.perms}, indent=2))
        return
    callers = [u["user_id"] for u in d["users"]] + ["U-999"]
    rows = []
    for uid in callers:
        rt = Rights(uid, d)
        for ep, status, ids, note in expected(rt, d):
            rows.append({"user_id": uid, "roles": role_label(rt.base), "endpoint": ep, "expected_status": status,
                         "expected_ids": ids, "note": note})
    with open(os.path.join(TESTS, "access_matrix_v2.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["user_id", "roles", "endpoint", "expected_status", "expected_ids", "note"])
        w.writeheader(); w.writerows(rows)
    names = {u["user_id"]: u["name"] for u in d["users"]}
    per = len(rows) // len(callers)
    md = ["# Access matrix v2 — records, findings, reference data, periods, KPI figures, exports", "",
          f"Derived from `data/role_permission.json` and the fixtures by `tools/permissions.py`. {len(rows)} rows in "
          f"`access_matrix_v2.csv` ({len(callers)} callers × {per} endpoint instances). Read access to projects and "
          f"finance is in `access_matrix.csv`.", "",
          "| Caller | Roles | 200/201/202 | 403 | 404 | 409 |", "|---|---|---|---|---|---|"]
    for uid in callers:
        mine = [r for r in rows if r["user_id"] == uid]
        c = lambda st: sum(1 for r in mine if r["expected_status"] in st)
        md.append(f"| {uid} {names.get(uid, 'Unknown Person')} | {mine[0]['roles']} | {c((200, 201, 202))} | {c((403,))} | {c((404,))} | {c((409,))} |")
    md += ["", "## The matrix as data (`role_permission`)", "", "| Role | Action | Object | Scope | Qualifier |", "|---|---|---|---|---|"]
    for p in d["role_permission"]:
        md.append(f"| {p['role']} | {p['action']} | {p['object']} | {p['scope']} | {p['qualifier'] or ''} |")
    open(os.path.join(TESTS, "access_matrix_v2.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"{len(rows)} v2 matrix rows for {len(callers)} callers ({per} instances each)")


if __name__ == "__main__":
    main()
