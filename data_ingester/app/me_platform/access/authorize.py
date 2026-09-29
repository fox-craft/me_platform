#!/usr/bin/env python3
"""Reference authorization policy for the access-control PoC, and the
generator of the test matrix.

The policy is one pure function, decide(user_id, data) -> Access, that
computes for a caller the set of projects they may see and the subset whose
finance they may see. Every endpoint of the API is a projection of that
result, so an implementation is correct iff it agrees with this file on
every row of tests/access_matrix.csv.

    python3 tools/authorize.py            # writes tests/access_matrix.csv and tests/access_matrix.md
    python3 tools/authorize.py U-051      # prints one caller's access

Rules (from the scenario):
  senior_management      every project, finance on every project
  program_leader (P)     projects of program P, finance on all of them
  project_leader (X)     project X, finance on it
  partner (org O)        projects where O is a collaborator; no finance
  donor (org O)          projects O funds; finance only where the grant says financial_visibility
  mel_staff, data_manager   every project, finance on every project (phase 2)
  project_data_officer (X)  project X, finance on it (phase 2)
  researcher                every project's title and dates, no finance (phase 2)
Roles accumulate: a user with several assignments gets the union.
An inactive user, or an authenticated identity with no user row, has no access (403 on everything).
Program-level finance requires finance on EVERY project of the program (so: senior management, that program's leader).
A project the caller may not see is 404 (not 403) on /projects/{id} and /projects/{id}/finance — existence is not disclosed.
A project the caller may see but without finance is 403 on /projects/{id}/finance.
"""
import csv
import json
import os
import sys
from collections import defaultdict
from dataclasses import dataclass, field

# seam (me_platform): fixtures live in seed/access, matrices in tests/acceptance/expected
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
DATA = os.path.join(ROOT, "seed", "access")
TESTS = os.path.join(ROOT, "tests", "acceptance", "expected")


def load():
    d = {}
    for n in ("programs", "projects", "project_finance", "organisations", "project_partner", "grants", "users", "role_assignment"):
        d[n] = json.load(open(os.path.join(DATA, n + ".json"), encoding="utf-8"))
    return d


@dataclass
class Access:
    user_id: str
    known: bool = False            # identity maps to a user row
    active: bool = False
    roles: list = field(default_factory=list)
    view: set = field(default_factory=set)      # project ids the caller may see
    finance: set = field(default_factory=set)   # subset with finance access
    via: dict = field(default_factory=dict)     # project id -> roles that grant it (the API's access_via)

    @property
    def denied(self):
        return not (self.known and self.active and self.roles)


def decide(user_id, d):
    a = Access(user_id)
    user = next((u for u in d["users"] if u["user_id"] == user_id), None)
    if not user:
        return a
    a.known, a.active = True, bool(user["active"])
    if not a.active:
        return a
    projects = {p["project_id"]: p for p in d["projects"]}
    by_program = defaultdict(set)
    for p in d["projects"]:
        by_program[p["program_id"]].add(p["project_id"])
    partner_projects = defaultdict(set)
    for r in d["project_partner"]:
        partner_projects[r["org_id"]].add(r["project_id"])
    donor_view, donor_fin = defaultdict(set), defaultdict(set)
    for g in d["grants"]:
        donor_view[g["donor_org_id"]].add(g["project_id"])
        if g["financial_visibility"]:
            donor_fin[g["donor_org_id"]].add(g["project_id"])
    for r in d["role_assignment"]:
        if r["user_id"] != user_id:
            continue
        a.roles.append({k: r[k] for k in ("role", "scope_type", "scope_id")})
        role, scope = r["role"], r["scope_id"]
        if role == "senior_management":
            grant(a, role, set(projects), set(projects))
        elif role == "program_leader":
            grant(a, role, by_program[scope], by_program[scope])
        elif role == "project_leader":
            if scope in projects:
                grant(a, role, {scope}, {scope})
        elif role in ("mel_staff", "data_manager"):
            grant(a, role, set(projects), set(projects))
        elif role == "project_data_officer":
            if scope in projects:
                grant(a, role, {scope}, {scope})
        elif role == "researcher":
            grant(a, role, set(projects), set())
        elif role == "partner":
            grant(a, role, partner_projects[scope], set())
        elif role == "donor":
            grant(a, role, donor_view[scope], donor_fin[scope])
    return a


def grant(a, role, view, finance):
    a.view |= view
    a.finance |= finance
    for p in view:
        a.via.setdefault(p, set()).add(role)


# ------------------------------------------------------------------ endpoint projections
def expected(a, d):
    """Yield (endpoint, expected_status, expected_ids) for one caller."""
    programs = [p["program_id"] for p in d["programs"]]
    by_program = defaultdict(set)
    for p in d["projects"]:
        by_program[p["program_id"]].add(p["project_id"])
    if a.denied:
        reason = "unknown identity" if not a.known else ("inactive user" if not a.active else "no role assignment")
        yield ("GET /me", 200 if a.known and a.active else 403, "", reason)
        yield ("GET /programs", 403, "", reason)
        yield ("GET /projects", 403, "", reason)
        for pr in programs:
            yield (f"GET /programs/{pr}", 403, "", reason)
            yield (f"GET /programs/{pr}/finance", 403, "", reason)
        for p in sorted(x["project_id"] for x in d["projects"]):
            yield (f"GET /projects/{p}", 403, "", reason)
            yield (f"GET /projects/{p}/finance", 403, "", reason)
        return
    yield ("GET /me", 200, ";".join(sorted(a.view)), f"finance on {len(a.finance)} of {len(a.view)} visible projects")
    vis_programs = [pr for pr in programs if by_program[pr] & a.view]
    yield ("GET /programs", 200, ";".join(vis_programs), "programs with at least one visible project")
    yield ("GET /projects", 200, ";".join(sorted(a.view)), "visible projects; finance_access flag per row")
    for pr in programs:
        vis = sorted(by_program[pr] & a.view)
        if vis:
            yield (f"GET /programs/{pr}", 200, ";".join(vis), "program with only the caller's visible projects")
        else:
            yield (f"GET /programs/{pr}", 404, "", "no visible project in the program")
        if by_program[pr] <= a.finance:
            yield (f"GET /programs/{pr}/finance", 200, ";".join(sorted(by_program[pr])), "finance on every project of the program")
        elif vis:
            yield (f"GET /programs/{pr}/finance", 403, "", "visible program but not finance on all of its projects")
        else:
            yield (f"GET /programs/{pr}/finance", 404, "", "no visible project in the program")
    for p in sorted(x["project_id"] for x in d["projects"]):
        if p not in a.view:
            yield (f"GET /projects/{p}", 404, "", "not visible — existence not disclosed")
            yield (f"GET /projects/{p}/finance", 404, "", "not visible — existence not disclosed")
        else:
            yield (f"GET /projects/{p}", 200, p, "finance_access=" + ("true" if p in a.finance else "false"))
            if p in a.finance:
                yield (f"GET /projects/{p}/finance", 200, p, "annual budget and expenditure rows")
            else:
                yield (f"GET /projects/{p}/finance", 403, "", "visible project, finance not granted")


def role_label(a):
    if not a.known: return "unknown identity"
    if not a.active: return "inactive user"
    if not a.roles: return "no role"
    return "; ".join(r["role"] + (f"({r['scope_id']})" if r["scope_id"] else "") for r in a.roles)


def main():
    d = load()
    os.makedirs(TESTS, exist_ok=True)
    if len(sys.argv) > 1:
        a = decide(sys.argv[1], d)
        print(json.dumps({"user_id": a.user_id, "known": a.known, "active": a.active, "roles": a.roles,
                          "view": sorted(a.view), "finance": sorted(a.finance),
                          "access_via": {p: sorted(v) for p, v in sorted(a.via.items())}}, indent=2))
        return
    callers = [u["user_id"] for u in d["users"]] + ["U-999"]
    rows, summary = [], []
    for uid in callers:
        a = decide(uid, d)
        for ep, status, ids, note in expected(a, d):
            rows.append({"user_id": uid, "roles": role_label(a), "endpoint": ep, "expected_status": status,
                         "expected_ids": ids, "note": note})
        summary.append((uid, role_label(a), len(a.view), len(a.finance)))
    with open(os.path.join(TESTS, "access_matrix.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["user_id", "roles", "endpoint", "expected_status", "expected_ids", "note"])
        w.writeheader(); w.writerows(rows)
    # markdown summary: per caller, the visible and finance sets
    names = {u["user_id"]: u["name"] for u in d["users"]}
    md = ["# Access matrix — summary", "",
          f"Derived from `data/*.json` by `tools/authorize.py`. {len(rows)} rows in `access_matrix.csv` "
          f"({len(callers)} callers × {len(rows)//len(callers)} endpoint instances).", "",
          "| Caller | Roles | Sees | Finance on |", "|---|---|---|---|"]
    for uid, label, nv, nf in summary:
        a = decide(uid, d)
        md.append(f"| {uid} {names.get(uid, 'Unknown Person')} | {label} | {nv}: {', '.join(sorted(a.view)) or '—'} | {nf}: {', '.join(sorted(a.finance)) or '—'} |")
    md += ["", "## Status codes", "",
           "| Situation | Status |", "|---|---|",
           "| No or invalid bearer token | 401 |",
           "| Valid token, identity not a user / inactive / no role | 403 on everything (`/me` is 200 for an active user without roles, and lists no access) |",
           "| Project not visible to the caller | 404 on `/projects/{id}` and `/projects/{id}/finance` |",
           "| Project visible, finance not granted | 403 on `/projects/{id}/finance`; `finance_access: false` on the project |",
           "| Program with no visible project | 404 on `/programs/{id}` and `/programs/{id}/finance` |",
           "| Program visible, finance not on all its projects | 403 on `/programs/{id}/finance` |", ""]
    open(os.path.join(TESTS, "access_matrix.md"), "w", encoding="utf-8").write("\n".join(md))
    print(f"{len(rows)} matrix rows for {len(callers)} callers")


if __name__ == "__main__":
    main()
