#!/usr/bin/env python3
"""Synthetic data for the access-control PoC (deterministic, seed 7).

Writes data/*.json, data/seed.sql and data/dev_tokens.json. The programs and
projects are the ones of research-outputs-poc / the walkthrough, so the PoC
plugs into the same hierarchy. Everything else — people, organisations,
grants, budgets — is invented.

    python3 tools/generate_data.py
"""
import base64
from collections import defaultdict
import hashlib
import hmac
import json
import os
import random
import time

# seam (me_platform): fixtures to seed/access; seed.sql emitted against the schema-qualified tables of 0001/0005/0006
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "seed", "access")
os.makedirs(OUT, exist_ok=True)
rng = random.Random(7)

# ---------------------------------------------------------------- hierarchy
PROGRAMS = [
    ("DEX", "Digital Extension"), ("CSC", "Climate-Smart Coffee"),
    ("LVC", "Livelihoods & Value Chains"), ("RES", "Restoration & Resilience"),
]
PROJECTS = [  # id, program, name, start, end, annual budget scale (USD)
    ("DEX-01", "DEX", "BXW Advisory Rollout", "2020-01-01", "2025-12-31", 850_000),
    ("DEX-02", "DEX", "Chatbot Scaling", "2021-04-01", "2025-12-31", 620_000),
    ("DEX-03", "DEX", "Farmer Promoter Network", "2020-01-01", "2023-12-31", 410_000),
    ("DEX-04", "DEX", "845 Helpline Uptake", "2022-07-01", "2025-12-31", 300_000),
    ("CSC-01", "CSC", "Stumping & GAP Adoption", "2020-01-01", "2025-12-31", 1_200_000),
    ("CSC-02", "CSC", "Shade Tree Integration", "2021-01-01", "2025-12-31", 540_000),
    ("CSC-03", "CSC", "Fertilizer Optimization", "2020-01-01", "2024-12-31", 480_000),
    ("CSC-04", "CSC", "Farmer Business Models", "2023-01-01", "2025-12-31", 390_000),
    ("LVC-01", "LVC", "Decent Employment Tracer", "2020-01-01", "2025-12-31", 700_000),
    ("LVC-02", "LVC", "Green Jobs Pipeline", "2021-01-01", "2024-12-31", 560_000),
    ("LVC-03", "LVC", "Income Diversification", "2022-01-01", "2025-12-31", 450_000),
    ("LVC-04", "LVC", "Youth Agripreneurs", "2021-06-01", "2025-12-31", 980_000),
    ("LVC-05", "LVC", "Post-Harvest Services", "2024-01-01", "2025-12-31", 320_000),
    ("RES-01", "RES", "Refugee Settlement Restoration", "2020-01-01", "2025-12-31", 1_500_000),
    ("RES-02", "RES", "Carbon Sink Agroforestry", "2022-01-01", "2025-12-31", 890_000),
    ("RES-03", "RES", "Degraded Land Recovery", "2021-01-01", "2025-12-31", 760_000),
    ("RES-04", "RES", "Household Energy Transition", "2023-01-01", "2025-12-31", 430_000),
]
DESCRIPTIONS = {
    "DEX-01": "Scaling the BXW App advisory service to banana-growing districts through trained farmer promoters.",
    "DEX-02": "Extending the ICT4BXW chatbot to new crops and languages and measuring sustained use.",
    "DEX-03": "Recruiting, training and equipping a network of farmer promoters as the last-mile channel for digital advice.",
    "DEX-04": "Driving uptake of the 845 agricultural helpline through radio and promoter referrals.",
    "CSC-01": "Promoting stumping and good agricultural practice among smallholder coffee growers.",
    "CSC-02": "Integrating shade trees into coffee systems to reduce heat stress and diversify income.",
    "CSC-03": "Site-specific fertilizer recommendations for coffee using soil and yield data.",
    "CSC-04": "Cooperative business models that improve farm-gate coffee prices.",
    "LVC-01": "A tracer study following graduates of vocational programmes into decent employment.",
    "LVC-02": "A pipeline from green-skills training to placement in nature-based enterprises.",
    "LVC-03": "Household income diversification through off-farm enterprise support.",
    "LVC-04": "Youth agripreneur incubation with seed grants and mentoring.",
    "LVC-05": "Post-harvest handling and storage services provided by youth-led enterprises.",
    "RES-01": "Restoring degraded land around refugee settlements with host and refugee communities.",
    "RES-02": "Agroforestry systems designed for carbon sequestration and smallholder income.",
    "RES-03": "Recovering degraded farmland through soil and water conservation structures.",
    "RES-04": "Transition of households to clean cooking energy and reduced fuelwood demand.",
}

def years(start, end):
    return list(range(int(start[:4]), int(end[:4]) + 1))

def finance_rows(pid, start, end, scale):
    rows = []
    ys = years(start, end)
    n = len(ys)
    for i, y in enumerate(ys):
        # ramp up, plateau, taper — budgets are round thousands
        shape = 0.6 if i == 0 else (0.75 if i == n - 1 else 1.0)
        budget = round(scale * shape * rng.uniform(0.9, 1.1) / 1000) * 1000
        if y > 2025:
            exp = None
        elif y == 2025:
            exp = round(budget * rng.uniform(0.35, 0.65))          # year in progress
        else:
            exp = round(budget * rng.uniform(0.78, 1.04))          # some overspend
        rows.append({"project_id": pid, "year": y, "budget_usd": budget, "expenditure_usd": exp,
                     "currency": "USD", "status": "in_progress" if y == 2025 else "closed"})
    return rows

projects, finance = [], []
for pid, prog, name, start, end, scale in PROJECTS:
    projects.append({"project_id": pid, "program_id": prog, "title": name, "description": DESCRIPTIONS[pid],
                     "start_date": start, "end_date": end,
                     "status": "closed" if end < "2025-01-01" else "active"})
    finance.extend(finance_rows(pid, start, end, scale))

# ---------------------------------------------------------------- organisations
ORGS = [
    ("ORG-IITA", "IITA", "host"),
    ("ORG-KIVU", "Kivu Agricultural Research Institute", "partner"),
    ("ORG-NILE", "Nile Basin Extension Service", "partner"),
    ("ORG-RIFT", "Rift Valley Crop Trust", "partner"),
    ("ORG-LAKE", "Lakeshore University", "partner"),
    ("ORG-NDOTO", "Ndoto Foundation", "donor"),
    ("ORG-BAOBAB", "Baobab Climate Fund", "donor"),
    ("ORG-NLDA", "Northern Lights Development Agency", "donor"),
    ("ORG-HARAMBEE", "Harambee Youth Trust", "donor"),
    ("ORG-FJORD", "Fjord Cooperation Agency", "donor"),
]
orgs = [{"org_id": i, "name": n, "org_type": t} for i, n, t in ORGS]

# ---------------------------------------------------------------- partners and grants
project_partner = [  # partner org collaborates on project
    ("ORG-KIVU", "DEX-01"), ("ORG-KIVU", "DEX-02"), ("ORG-KIVU", "DEX-04"),
    ("ORG-NILE", "DEX-01"), ("ORG-NILE", "RES-01"), ("ORG-NILE", "RES-03"),   # partner across two programs
    ("ORG-RIFT", "CSC-01"), ("ORG-RIFT", "CSC-03"),
    # ORG-LAKE collaborates on nothing — its user must see no projects
]
grants = [  # donor org funds project; financial_visibility from the grant agreement
    ("GR-001", "ORG-NDOTO", "DEX-01", True), ("GR-002", "ORG-NDOTO", "DEX-02", True), ("GR-003", "ORG-NDOTO", "DEX-03", False),
    ("GR-004", "ORG-BAOBAB", "CSC-01", True), ("GR-005", "ORG-BAOBAB", "CSC-02", False), ("GR-006", "ORG-BAOBAB", "RES-02", True),
    ("GR-007", "ORG-NLDA", "CSC-01", False),            # co-funded with Baobab: Baobab sees finance, NLDA does not
    ("GR-008", "ORG-NLDA", "RES-01", True), ("GR-009", "ORG-NLDA", "RES-04", True),
    ("GR-010", "ORG-HARAMBEE", "LVC-01", True), ("GR-011", "ORG-HARAMBEE", "LVC-02", True),
    ("GR-012", "ORG-HARAMBEE", "LVC-04", True), ("GR-013", "ORG-HARAMBEE", "LVC-05", False),
    # ORG-FJORD funds nothing yet; its user must see no projects
    # DEX-04, CSC-03, CSC-04, LVC-03, RES-03 have no donor; CSC-04 and LVC-03 have neither donor nor partner: only staff roles see them
]
grants = [{"grant_id": g, "donor_org_id": d, "project_id": p, "financial_visibility": v,
           "agreement_ref": f"{d.split('-')[1]}/{p}/{2019 + int(g[-1])}"} for g, d, p, v in grants]

# ---------------------------------------------------------------- users and roles
# role assignment: (assignment_id, user_id, role, scope_type, scope_id)
# assignment_id is a surrogate key: the natural key (user, role, scope) has NULL scope columns for
# unscoped roles, and PostgreSQL does not allow NULL in a primary key (SQLite does).
users, roles = [], []
def user(uid, name, email, org):
    users.append({"user_id": uid, "name": name, "email": email, "org_id": org, "active": True})
def role(uid, r, stype=None, sid=None):
    roles.append({"assignment_id": len(roles) + 1, "user_id": uid, "role": r, "scope_type": stype, "scope_id": sid})

user("U-001", "Amina Okonkwo", "amina.okonkwo@iita-demo.org", "ORG-IITA"); role("U-001", "senior_management")
user("U-002", "Kwame Mensah", "kwame.mensah@iita-demo.org", "ORG-IITA");   role("U-002", "senior_management")

pl = {"DEX": ("U-010", "Chantal Uwimana", "chantal.uwimana@iita-demo.org"),
      "CSC": ("U-011", "Tesfaye Bekele", "tesfaye.bekele@iita-demo.org"),
      "LVC": ("U-012", "Grace Achieng", "grace.achieng@iita-demo.org"),
      "RES": ("U-013", "Ibrahim Sow", "ibrahim.sow@iita-demo.org")}
for prog, (uid, name, email) in pl.items():
    user(uid, name, email, "ORG-IITA"); role(uid, "program_leader", "program", prog)

leaders = {
    "DEX-01": "U-020", "DEX-02": "U-021", "DEX-03": "U-020",   # U-020 leads two projects
    "DEX-04": "U-022", "CSC-01": "U-023", "CSC-02": "U-024", "CSC-03": "U-025", "CSC-04": "U-026",
    "LVC-01": "U-027", "LVC-02": "U-028", "LVC-03": "U-029", "LVC-04": "U-030", "LVC-05": "U-030",
    "RES-01": "U-031", "RES-02": "U-032", "RES-03": "U-033", "RES-04": "U-034",
}
leader_names = {
    "U-020": "Jean-Paul Habimana", "U-021": "Fatima Diallo", "U-022": "Samuel Otieno", "U-023": "Lucy Wanjiru",
    "U-024": "Mohammed Abdi", "U-025": "Esther Nakato", "U-026": "David Kamau", "U-027": "Aisha Bello",
    "U-028": "Peter Ochieng", "U-029": "Ruth Mwangi", "U-030": "Joseph Tumusiime", "U-031": "Hawa Traoré",
    "U-032": "Emmanuel Nkurunziza", "U-033": "Zainab Yusuf", "U-034": "Daniel Mugisha",
}
for uid, name in leader_names.items():
    user(uid, name, name.lower().replace(" ", ".").replace("é", "e").replace("-", "") + "@iita-demo.org", "ORG-IITA")
for pid, uid in leaders.items():
    role(uid, "project_leader", "project", pid)
# a program leader who also leads a project in another program (two roles, two scopes)
role("U-011", "project_leader", "project", "RES-03")

user("U-040", "Alice Mukamana", "alice.mukamana@kivu-demo.org", "ORG-KIVU");        role("U-040", "partner", "org", "ORG-KIVU")
user("U-041", "Robert Kiggundu", "robert.kiggundu@nile-demo.org", "ORG-NILE");    role("U-041", "partner", "org", "ORG-NILE")
user("U-042", "Mercy Chebet", "mercy.chebet@rift-demo.org", "ORG-RIFT");        role("U-042", "partner", "org", "ORG-RIFT")
user("U-043", "Patrick Byaruhanga", "p.byaruhanga@lakeshore-demo.edu", "ORG-LAKE");    role("U-043", "partner", "org", "ORG-LAKE")

user("U-050", "Sarah Lindqvist", "sarah.lindqvist@ndoto-demo.org", "ORG-NDOTO");    role("U-050", "donor", "org", "ORG-NDOTO")
user("U-051", "Marco Rossi", "marco.rossi@baobab-demo.org", "ORG-BAOBAB");            role("U-051", "donor", "org", "ORG-BAOBAB")
user("U-052", "Anke Fischer", "anke.fischer@nlda-demo.org", "ORG-NLDA");               role("U-052", "donor", "org", "ORG-NLDA")
user("U-053", "Nadia Hassan", "nadia.hassan@harambee-demo.org", "ORG-HARAMBEE");           role("U-053", "donor", "org", "ORG-HARAMBEE")
user("U-054", "Erik Solberg", "erik.solberg@fjord-demo.org", "ORG-FJORD");           role("U-054", "donor", "org", "ORG-FJORD")

# ---- phase 2: the remaining roles of the framework's table
user("U-070", "Naomi Adeyemi", "naomi.adeyemi@iita-demo.org", "ORG-IITA");        role("U-070", "mel_staff")
user("U-071", "Kofi Boateng", "kofi.boateng@iita-demo.org", "ORG-IITA");          role("U-071", "mel_staff")
user("U-080", "Lindiwe Dlamini", "lindiwe.dlamini@iita-demo.org", "ORG-IITA");    role("U-080", "data_manager")
user("U-081", "Yusuf Kimani", "yusuf.kimani@iita-demo.org", "ORG-IITA");          role("U-081", "data_manager")
pdo = {"U-090": ("Brenda Nyambura", ["DEX-01"]), "U-091": ("Tom Ssekandi", ["DEX-02"]),
       "U-092": ("Wanjiku Ndung'u", ["CSC-01"]), "U-093": ("Carlos Mendes", ["CSC-03", "CSC-04"]),
       "U-094": ("Faith Auma", ["LVC-04"]), "U-095": ("Souleymane Diarra", ["RES-01"]),
       "U-096": ("Olivia Nabirye", ["RES-02"])}
for uid, (name, pids) in pdo.items():
    user(uid, name, name.lower().replace(" ", ".").replace("'", "") + "@iita-demo.org", "ORG-IITA")
    for pid in pids:
        role(uid, "project_data_officer", "project", pid)
user("U-100", "Amara Nwosu", "amara.nwosu@iita-demo.org", "ORG-IITA");            role("U-100", "researcher")
user("U-101", "Beatrice Koech", "beatrice.koech@iita-demo.org", "ORG-IITA");      role("U-101", "researcher")
user("U-102", "Diego Fernandes", "d.fernandes@lakeshore-demo.edu", "ORG-LAKE");   role("U-102", "researcher")  # external researcher

# accounts that exercise the failure paths
user("U-060", "Former Staff", "former.staff@iita-demo.org", "ORG-IITA"); users[-1]["active"] = False
role("U-060", "project_leader", "project", "CSC-02")                     # inactive: token valid, access denied
user("U-061", "No Role Yet", "no.role@iita-demo.org", "ORG-IITA")        # active, no role assignment

# what signing in as each user demonstrates (shown on the demo sign-in page)
DEMONSTRATES = {
    "U-001": "Senior management: every project, finance on all of them.",
    "U-002": "Senior management: same access as U-001 — two people, one role.",
    "U-010": "Program leader DEX: the four DEX projects with finance; every other project is 404.",
    "U-011": "Two roles: program leader CSC and project leader of RES-03 — access is the union.",
    "U-012": "Program leader LVC: five projects with finance; program-level finance available.",
    "U-013": "Program leader RES: four projects with finance.",
    "U-020": "Project leader of two projects (DEX-01, DEX-03); DEX program finance is 403 — not all of DEX.",
    "U-021": "Project leader of one project: exactly one project visible, with finance.",
    "U-022": "Project leader of DEX-04, a project with a partner but no donor.",
    "U-023": "Project leader of CSC-01, the co-funded project.",
    "U-024": "Project leader of CSC-02 — the same project U-060 used to lead.",
    "U-025": "Project leader of CSC-03, a closed project (ended 2024) still visible to its roles.",
    "U-026": "Project leader of CSC-04, a staff-only project (no partner, no donor).",
    "U-027": "Project leader of LVC-01.",
    "U-028": "Project leader of LVC-02, a closed project.",
    "U-029": "Project leader of LVC-03, a staff-only project.",
    "U-030": "Project leader of two projects (LVC-04, LVC-05).",
    "U-031": "Project leader of RES-01.",
    "U-032": "Project leader of RES-02.",
    "U-033": "Project leader of RES-03 — shared with U-011's second role.",
    "U-034": "Project leader of RES-04.",
    "U-040": "Partner (Kivu): three DEX projects visible, finance 403 on every one, partners list hidden.",
    "U-041": "Partner (Nile) across two programs: DEX-01, RES-01, RES-03; program finance 403 for both.",
    "U-042": "Partner (Rift): CSC-01 and CSC-03.",
    "U-043": "Partner whose organisation collaborates on nothing: /projects is an empty list, /programs empty.",
    "U-050": "Donor (Ndoto): three funded projects, finance on two — DEX-03's grant withholds financial visibility.",
    "U-051": "Donor (Baobab): CSC-01 finance yes, CSC-02 finance no, RES-02 finance yes.",
    "U-052": "Donor (NLDA): co-funds CSC-01 without financial visibility while Baobab has it.",
    "U-053": "Donor (Harambee): four LVC projects, finance on three; LVC program finance 403.",
    "U-054": "Donor whose organisation funds nothing: sees no projects.",
    "U-070": "MEL staff: sees everything, edits targets and mapping, validates records and findings, approves periods; the institution's sign-off role.",
    "U-071": "MEL staff: same rights as U-070 — the author of R-019, so cannot validate that one record.",
    "U-080": "Data manager: sees everything, administers the data layer (pull, regenerate), edits mapping, validates — but cannot approve a period.",
    "U-081": "Data manager: same rights as U-080.",
    "U-090": "Project data officer DEX-01: enters admin records for one project, edits own entries while still 'entered', sees own project's findings; no validate.",
    "U-091": "Project data officer DEX-02.",
    "U-092": "Project data officer CSC-01 — author of a rejected record (R-008).",
    "U-093": "Project data officer for two projects (CSC-03, CSC-04).",
    "U-094": "Project data officer LVC-04.",
    "U-095": "Project data officer RES-01.",
    "U-096": "Project data officer RES-02.",
    "U-100": "Researcher: approved (published) KPI figures for every program, limited export; live figures, records, findings and finance are all 403.",
    "U-101": "Researcher: same rights as U-100.",
    "U-102": "External researcher at a partner university: the same researcher rights — the role, not the organisation, decides.",
    "U-060": "Inactive user with a role: token verifies, every endpoint is 403.",
    "U-061": "Active user with no role: /me is 200 with empty access, everything else 403.",
}
for u in users:
    u["demonstrates"] = DEMONSTRATES[u["user_id"]]

# ---------------------------------------------------------------- phase 2: permission matrix as data
# (role, action, object, scope, qualifier) — the framework's table, one row per cell that is not "—".
# scope: all | program (the role's program) | project (the role's project) | own (entries the user authored)
#        | partner_projects | funded_projects
PERMISSIONS = [
    # view of projects and finance is phase 1 (tools/authorize.py); listed here so the matrix is complete
    ("senior_management", "view", "project", "all", None), ("senior_management", "view", "finance", "all", None),
    ("program_leader", "view", "project", "program", None), ("program_leader", "view", "finance", "program", None),
    ("project_leader", "view", "project", "project", None), ("project_leader", "view", "finance", "project", None),
    ("mel_staff", "view", "project", "all", None), ("mel_staff", "view", "finance", "all", None),
    ("data_manager", "view", "project", "all", None), ("data_manager", "view", "finance", "all", None),
    ("project_data_officer", "view", "project", "project", None), ("project_data_officer", "view", "finance", "project", None),
    ("researcher", "view", "project", "all", "titles and dates only; no finance"),
    ("partner", "view", "project", "partner_projects", None),
    ("donor", "view", "project", "funded_projects", None), ("donor", "view", "finance", "funded_projects", "where the grant grants financial visibility"),
    # reference data
    ("mel_staff", "edit", "targets", "all", None),
    ("mel_staff", "edit", "mapping", "all", None), ("data_manager", "edit", "mapping", "all", None),
    ("data_manager", "administer", "staging", "all", "run pulls, regenerate views, upload metrics"),
    # admin-sourced KPI records
    ("senior_management", "view", "record", "all", None), ("program_leader", "view", "record", "program", None),
    ("project_leader", "view", "record", "project", None), ("mel_staff", "view", "record", "all", None),
    ("data_manager", "view", "record", "all", None), ("project_data_officer", "view", "record", "project", None),
    ("project_leader", "enter", "record", "project", None), ("project_data_officer", "enter", "record", "project", None),
    ("mel_staff", "enter", "record", "all", None), ("data_manager", "enter", "record", "all", None),
    ("project_leader", "edit", "record", "project", "while status = entered"),
    ("project_data_officer", "edit", "record", "own", "while status = entered"),
    ("mel_staff", "edit", "record", "own", "while status = entered"), ("data_manager", "edit", "record", "own", "while status = entered"),
    ("program_leader", "validate", "record", "program", "not own entries; while status = entered"),
    ("mel_staff", "validate", "record", "all", "not own entries; while status = entered"),
    ("data_manager", "validate", "record", "all", "not own entries; while status = entered"),
    # quality findings
    ("senior_management", "view", "finding", "all", None), ("program_leader", "view", "finding", "program", None),
    ("project_leader", "view", "finding", "project", None), ("mel_staff", "view", "finding", "all", None),
    ("data_manager", "view", "finding", "all", None), ("project_data_officer", "view", "finding", "project", None),
    ("program_leader", "validate", "finding", "program", "while disposition = open"),
    ("mel_staff", "validate", "finding", "all", "while disposition = open"),
    ("data_manager", "validate", "finding", "all", "while disposition = open"),
    # reporting periods
    ("program_leader", "approve", "period", "program", "while status = draft"),
    ("mel_staff", "approve", "period", "all", "while status = draft"),
    # KPI figures
    ("senior_management", "view", "kpi_live", "all", None), ("program_leader", "view", "kpi_live", "program", None),
    ("project_leader", "view", "kpi_live", "project", None), ("mel_staff", "view", "kpi_live", "all", None),
    ("data_manager", "view", "kpi_live", "all", None), ("project_data_officer", "view", "kpi_live", "project", None),
    ("senior_management", "view", "kpi_approved", "all", None), ("program_leader", "view", "kpi_approved", "program", None),
    ("project_leader", "view", "kpi_approved", "project", None), ("mel_staff", "view", "kpi_approved", "all", None),
    ("data_manager", "view", "kpi_approved", "all", None), ("project_data_officer", "view", "kpi_approved", "project", None),
    ("researcher", "view", "kpi_approved", "all", "published figures only"),
    ("partner", "view", "kpi_approved", "partner_projects", "project level only"),
    ("donor", "view", "kpi_approved", "funded_projects", "project level only — donor-relevant KPIs"),
    # export
    ("senior_management", "export", "aggregate", "all", None),
    ("program_leader", "export", "rows", "program", None), ("project_leader", "export", "rows", "project", None),
    ("mel_staff", "export", "rows", "all", None), ("data_manager", "export", "rows", "all", None),
    ("project_data_officer", "export", "rows", "project", None),
    ("researcher", "export", "aggregate", "all", "limited: approved figures"),
    ("donor", "export", "aggregate", "funded_projects", "reports only"),
]
permissions = [{"role": r, "action": a, "object": o, "scope": sc, "qualifier": q} for r, a, o, sc, q in PERMISSIONS]

# ---------------------------------------------------------------- phase 2: KPI registry (subset), admin records
KPIS = [  # id, name, unit, source
    ("KPI 1", "Papers in Thomson-indexed journals", "papers", "publications"),
    ("KPI 6", "Delivery partners trained", "people", "survey"),
    ("KPI 12", "Innovations taken on by scaling partners", "people", "survey"),
    ("KPI 7", "National scientists trained", "people", "admin"),
    ("KPI 13", "Collaborations with ARIs", "partners", "admin"),
    ("KPI 16", "Invitations for presentations or seminars", "invites", "admin"),
    ("KPI 17", "Direct engagements with senior policy makers", "meetings", "admin"),
]
kpis = [{"kpi_id": i, "name": n, "unit": u, "source": src} for i, n, u, src in KPIS]
ADMIN_KPIS = ["KPI 7", "KPI 13", "KPI 16", "KPI 17"]
PERIODS = ["2025-Q1", "2025-Q2", "2025-Q3"]

# who may have entered a record for a project: its data officer(s), its leader, and (rarely) MEL / data managers
authors_for = defaultdict(list)
for uid, (_, pids) in pdo.items():
    for pid in pids:
        authors_for[pid].append(uid)
for pid, uid in leaders.items():
    authors_for[pid].append(uid)
validators = ["U-070", "U-071", "U-080", "U-081"]  # plus the program leader of the project's program
records = []
n = 0
# hand-placed records first, so the README can point at them
def rec(pid, kpi, period, value, author, status, validator=None, female=None, note=None):
    global n
    n += 1
    r = {"record_id": f"R-{n:03d}", "project_id": pid, "kpi_id": kpi, "period": period, "value": value,
         "female": female, "evidence_ref": f"EV/{pid}/{period}/{kpi.split()[1]}", "status": status,
         "entered_by": author, "entered_at": f"{period[:4]}-{int(period[-1]) * 3:02d}-{10 + n % 15:02d}",
         "validated_by": validator, "validated_at": (f"{period[:4]}-{int(period[-1]) * 3:02d}-{20 + n % 8:02d}" if validator else None),
         "note": note}
    records.append(r)
rec("DEX-01", "KPI 7", "2025-Q1", 24, "U-090", "validated", "U-010", female=11)
rec("DEX-01", "KPI 7", "2025-Q2", 18, "U-090", "validated", "U-070", female=7)
rec("DEX-01", "KPI 7", "2025-Q3", 31, "U-090", "entered", female=14)              # editable by U-090 and U-020; validatable
rec("DEX-01", "KPI 16", "2025-Q2", 3, "U-020", "validated", "U-010")
rec("DEX-02", "KPI 13", "2025-Q1", 2, "U-091", "validated", "U-010")
rec("DEX-02", "KPI 17", "2025-Q3", 1, "U-091", "entered")
rec("DEX-03", "KPI 16", "2025-Q1", 2, "U-020", "validated", "U-070", note="closed project, late report")
rec("CSC-01", "KPI 7", "2025-Q1", 40, "U-092", "rejected", "U-011", female=15, note="duplicate of the Q4-2024 cohort")
rec("CSC-01", "KPI 7", "2025-Q2", 22, "U-092", "validated", "U-011", female=10)
rec("CSC-01", "KPI 13", "2025-Q2", 1, "U-023", "entered")
rec("CSC-03", "KPI 17", "2025-Q1", 2, "U-093", "validated", "U-080")
rec("CSC-04", "KPI 16", "2025-Q2", 4, "U-093", "entered")
rec("CSC-04", "KPI 13", "2025-Q3", 1, "U-026", "entered")
rec("LVC-01", "KPI 7", "2025-Q2", 35, "U-027", "validated", "U-012", female=19)
rec("LVC-04", "KPI 7", "2025-Q1", 52, "U-094", "validated", "U-012", female=27)
rec("LVC-04", "KPI 7", "2025-Q3", 44, "U-094", "entered", female=20)
rec("LVC-04", "KPI 16", "2025-Q2", 2, "U-094", "validated", "U-071")
rec("LVC-05", "KPI 13", "2025-Q2", 1, "U-030", "entered")
rec("RES-01", "KPI 17", "2025-Q2", 3, "U-071", "entered", note="entered by MEL on behalf of the project")   # U-071 cannot validate it
rec("RES-01", "KPI 7", "2025-Q1", 28, "U-095", "validated", "U-013", female=12)
rec("RES-02", "KPI 13", "2025-Q1", 2, "U-096", "validated", "U-013")
rec("RES-02", "KPI 7", "2025-Q3", 19, "U-096", "entered", female=9)
rec("RES-03", "KPI 16", "2025-Q2", 1, "U-033", "entered")
rec("RES-04", "KPI 17", "2025-Q1", 1, "U-080", "validated", "U-013", note="entered by a data manager from the minutes")

# ---------------------------------------------------------------- phase 2: quality findings
FINDINGS = [  # id, source, check, program, project, description, disposition, decided_by
    ("F-001", "survey", "duplicate_key", "DEX", "DEX-01", "rsp_key BXW-RUL-0117 submitted twice in EF2 (sub 1042, 1057)", "excluded", "U-070"),
    ("F-002", "survey", "reconcile_mismatch", "DEX", "DEX-02", "CB asset: source 35, warehouse 34 after pull of 2025-08-30", "resolved", "U-080"),
    ("F-003", "survey", "consent_anomaly", "DEX", "DEX-01", "sub 1088: consent = yes but adm_consent_decline filled", "open", None),
    ("F-004", "survey", "unmapped_path", "LVC", "LVC-01", "39 Tracer II extension paths not in crosswalk", "open", None),
    ("F-005", "survey", "duplicate_key", "LVC", "LVC-04", "rsp_program_id OLM-SRK-04471 appears in TR2 and EF2 with different sex", "open", None),
    ("F-006", "publications", "author_match", "CSC", None, "'Owusu, K' — surname truncated; 12 papers queued", "confirmed", "U-071"),
    ("F-007", "publications", "author_match", "RES", None, "11 papers 'Adebayo, O' ambiguous between S05 and S14", "open", None),
    ("F-008", "publications", "author_match", "DEX", None, "8 papers by student authors with IITA address", "not_staff", "U-070"),
    ("F-009", "survey", "consent_anomaly", "RES", "RES-01", "6 refusals without a reason recorded", "open", None),
    ("F-010", "publications", "retraction", "LVC", None, "WOS:000000000221 retracted 2025-07; counted in 2024 KPI 1", "open", None),
    ("F-011", "survey", "reconcile_mismatch", "CSC", "CSC-01", "TR2 asset: source 40, warehouse 40 — resolved on re-pull", "resolved", "U-081"),
    ("F-012", "survey", "sex_count_integrity", "RES", "RES-03", "sub 517: hhd_n_m + hhd_n_f = 7, hhd_size = 8", "open", None),
]
findings = [{"finding_id": f, "source": s_, "check": c, "program_id": pr, "project_id": pj, "description": d,
             "disposition": disp, "decided_by": by, "decided_at": ("2025-09-0" + str(1 + i % 8) if by else None)}
            for i, (f, s_, c, pr, pj, d, disp, by) in enumerate(FINDINGS)]

# ---------------------------------------------------------------- phase 2: reporting periods and KPI figures
PERIOD_STATUS = [  # program, period, status, approved_by
    ("DEX", "2025-Q1", "approved", "U-010"), ("DEX", "2025-Q2", "approved", "U-010"), ("DEX", "2025-Q3", "draft", None),
    ("CSC", "2025-Q1", "approved", "U-070"), ("CSC", "2025-Q2", "draft", None),
    ("LVC", "2025-Q1", "approved", "U-012"), ("LVC", "2025-Q2", "approved", "U-012"), ("LVC", "2025-Q3", "draft", None),
    ("RES", "2025-Q1", "draft", None),
]
periods = [{"program_id": p, "period": q, "status": st, "approved_by": by,
            "approved_at": (f"{q[:4]}-{int(q[-1]) * 3 + 1:02d}-15" if by else None)} for p, q, st, by in PERIOD_STATUS]

kpi_values = []
def kv(basis, kpi, level, entity, period, value):
    kpi_values.append({"basis": basis, "kpi_id": kpi, "level": level, "entity_id": entity, "period": period, "value": value})
prog_of = {p["project_id"]: p["program_id"] for p in projects}
base = {"KPI 1": 6, "KPI 6": 40, "KPI 12": 25}
for prog, _ in PROGRAMS:
    pids = [p["project_id"] for p in projects if p["program_id"] == prog and p["status"] == "active"]
    for q_i, q in enumerate(PERIODS):
        for kpi, b in base.items():
            proj_vals = {pid: max(0, round(b * rng.uniform(0.3, 0.9)) + q_i * 2) for pid in pids}
            prog_val = round(sum(proj_vals.values()) * 0.85)   # dedup: program < sum of projects
            for pid, v in proj_vals.items():
                kv("live", kpi, "project", pid, q, v)
            kv("live", kpi, "program", prog, q, prog_val)
            if any(pp["program_id"] == prog and pp["period"] == q and pp["status"] == "approved" for pp in periods):
                # the approved snapshot: frozen at approval; DEX Q2 KPI 6 diverges (late submissions arrived after approval)
                for pid, v in proj_vals.items():
                    kv("approved", kpi, "project", pid, q, v - (2 if (prog == "DEX" and q == "2025-Q2" and kpi == "KPI 6") else 0))
                kv("approved", kpi, "program", prog, q, prog_val - (4 if (prog == "DEX" and q == "2025-Q2" and kpi == "KPI 6") else 0))
# admin KPIs: live = sum of validated records; approved = same at approval time
for prog, _ in PROGRAMS:
    for q in PERIODS:
        for kpi in ADMIN_KPIS:
            vals = {r["project_id"]: r["value"] for r in records if r["kpi_id"] == kpi and r["period"] == q and r["status"] == "validated" and prog_of[r["project_id"]] == prog}
            if not vals:
                continue
            for pid, v in vals.items():
                kv("live", kpi, "project", pid, q, v)
            kv("live", kpi, "program", prog, q, sum(vals.values()))
            if any(pp["program_id"] == prog and pp["period"] == q and pp["status"] == "approved" for pp in periods):
                for pid, v in vals.items():
                    kv("approved", kpi, "project", pid, q, v)
                kv("approved", kpi, "program", prog, q, sum(vals.values()))

# ---------------------------------------------------------------- write JSON
def dump(name, obj):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
        f.write("\n")

dump("programs.json", [{"program_id": i, "name": n} for i, n in PROGRAMS])
dump("projects.json", projects)
dump("project_finance.json", finance)
dump("organisations.json", orgs)
dump("project_partner.json", [{"org_id": o, "project_id": p} for o, p in project_partner])
dump("grants.json", grants)
dump("users.json", users)
dump("role_assignment.json", roles)
dump("role_permission.json", permissions)
dump("kpi.json", kpis)
dump("admin_record.json", records)
dump("finding.json", findings)
dump("period_approval.json", periods)
dump("kpi_value.json", kpi_values)

# ---------------------------------------------------------------- dev tokens (HS256, dev secret)
SECRET = b"dev-secret-change-me"
def b64(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
def jwt(claims):
    h = b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    p = b64(json.dumps(claims, separators=(",", ":")).encode())
    s = b64(hmac.new(SECRET, f"{h}.{p}".encode(), hashlib.sha256).digest())
    return f"{h}.{p}.{s}"
iat = 1_757_635_200  # 2025-09-12T00:00:00Z, fixed so the file is reproducible
TOKEN_EXPIRES_AT = "2035-09-10T00:00:00Z"   # iat + 10 x 365 days, as the exp claim below
tokens = {"_note": "HS256 dev tokens signed with 'dev-secret-change-me'; exp is 2035-09-10 (iat + 10 × 365 days) so the fixtures do not expire. "
                   "The token carries identity only (sub = user_id, email); roles come from role_assignment.",
          "secret": SECRET.decode(), "tokens": {}}
for u in users:
    tokens["tokens"][u["user_id"]] = jwt({"iss": "https://auth.iita-demo.org", "aud": "kpi-access-poc", "sub": u["user_id"],
                                          "email": u["email"], "name": u["name"], "iat": iat, "exp": iat + 10 * 365 * 86400})
tokens["tokens"]["U-999-unknown"] = jwt({"iss": "https://auth.iita-demo.org", "aud": "kpi-access-poc", "sub": "U-999",
                                         "email": "stranger@example.org", "name": "Unknown Person", "iat": iat, "exp": iat + 10 * 365 * 86400})
dump("dev_tokens.json", tokens)

# ---------------------------------------------------------------- seed.sql (SQLite and PostgreSQL)
def q(v):
    if v is None: return "NULL"
    if isinstance(v, bool): return "true" if v else "false"
    if isinstance(v, (int, float)): return str(v)
    return "'" + str(v).replace("'", "''") + "'"

sql = ["-- seed.sql — synthetic data for the access-control PoC. Portable SQL (SQLite / PostgreSQL).",
       "-- Booleans are 0/1. Generated by tools/generate_data.py; do not edit by hand.",
       "-- Load with: make seed-access  (after make migrate). Demo programs DEX/CSC/LVC/RES coexist with the real IITA reference data.", "\\set ON_ERROR_STOP on", ""]
# (CREATE TABLE preamble removed: the schema comes from db/migrations)
TABLE_MAP = {  # seam: unqualified PoC tables -> platform schemas
    "program": "org.program", "project": "org.project", "project_finance": "org.project_finance",
    "organisation": "org.organisation", "project_partner": "org.project_partner", "grant_agreement": "org.grant_agreement",
    "app_user": "auth.app_user", "role_assignment": "auth.role_assignment", "role_permission": "auth.role_permission",
    "kpi": "org.kpi", "admin_record": "kpi.admin_record", "finding": "kpi.finding",
    "period_approval": "kpi.period_approval", "kpi_value": "kpi.kpi_value",
    "dev_token": "auth.dev_token",
}
COLUMN_MAP = {"project": {"title": "name"}}
def ins(table, cols, rows):
    if not rows: return
    if table == "project":   # org.project needs start_year/end_year and name
        rows = [dict(r, name=r["title"], start_year=int(r["start_date"][:4]), end_year=int(r["end_date"][:4]),
                     validation_status="demo") for r in rows]
        cols = ["project_id", "program_id", "name", "description", "start_year", "end_year", "start_date", "end_date", "status", "validation_status"]
    if table == "program":
        rows = [dict(r, program_type="demo", validation_status="demo") for r in rows]
        cols = cols + ["program_type", "validation_status"]
    if table == "grant_agreement":
        rows = [dict(r, financial_visibility=bool(r["financial_visibility"])) for r in rows]
    if table == "app_user":
        rows = [dict(r, active=bool(r["active"])) for r in rows]
    if table == "kpi":   # the platform catalogue (0005) already holds all KPIs; keep only new ids
        cols = ["kpi_id", "kpi_name", "category", "unit", "agg_rule", "source"]
        rows = [{"kpi_id": r["kpi_id"], "kpi_name": r["name"], "category": "Demo", "unit": r["unit"], "agg_rule": "sum",
                 "source": "admin"} for r in rows]
    sql.append(f"INSERT INTO {TABLE_MAP.get(table, table)} ({', '.join(cols)}) VALUES")
    sql.append(",\n".join("  (" + ", ".join(q(r[c]) for c in cols) + ")" for r in rows) + " ON CONFLICT DO NOTHING;")
ins("program", ["program_id", "name"], [{"program_id": i, "name": n} for i, n in PROGRAMS])
ins("project", ["project_id", "program_id", "title", "description", "start_date", "end_date", "status"], projects)
ins("project_finance", ["project_id", "year", "budget_usd", "expenditure_usd", "currency", "status"], finance)
ins("organisation", ["org_id", "name", "org_type"], orgs)
ins("project_partner", ["org_id", "project_id"], [{"org_id": o, "project_id": p} for o, p in project_partner])
ins("grant_agreement", ["grant_id", "donor_org_id", "project_id", "financial_visibility", "agreement_ref"], grants)
ins("app_user", ["user_id", "name", "email", "org_id", "active", "demonstrates"], users)
ins("role_assignment", ["assignment_id", "user_id", "role", "scope_type", "scope_id"], roles)
ins("role_permission", ["role", "action", "object", "scope", "qualifier"], permissions)
ins("kpi", ["kpi_id", "name", "unit", "source"], kpis)
ins("admin_record", ["record_id", "project_id", "kpi_id", "period", "value", "female", "evidence_ref", "status", "entered_by", "entered_at", "validated_by", "validated_at", "note"], records)
ins("finding", ["finding_id", "source", '"check"', "program_id", "project_id", "description", "disposition", "decided_by", "decided_at"],
    [dict(f, **{'"check"': f["check"]}) for f in findings])
ins("period_approval", ["program_id", "period", "status", "approved_by", "approved_at"], periods)
ins("kpi_value", ["basis", "kpi_id", "level", "entity_id", "period", "value"], kpi_values)
# the dev tokens as data, so /dev/users and /dev/token are SQL in the API and no
# fixture file has to be readable by the server. Only real users: auth.dev_token
# has a foreign key to app_user, and the unknown identity has no row by design.
known = {u["user_id"] for u in users}
ins("dev_token", ["token", "user_id", "expires_at"],
    [{"token": t, "user_id": uid, "expires_at": TOKEN_EXPIRES_AT}
     for uid, t in tokens["tokens"].items() if uid in known])
with open(os.path.join(OUT, "seed.sql"), "w", encoding="utf-8") as f:
    f.write("\n".join(sql) + "\n")


print(f"programs {len(PROGRAMS)}  projects {len(projects)}  finance rows {len(finance)}  orgs {len(orgs)}  "
      f"partner links {len(project_partner)}  grants {len(grants)}  users {len(users)}  roles {len(roles)}")
print(f"phase 2: permissions {len(permissions)}  kpis {len(kpis)}  records {len(records)}  findings {len(findings)}  "
      f"periods {len(periods)}  kpi values {len(kpi_values)}")
