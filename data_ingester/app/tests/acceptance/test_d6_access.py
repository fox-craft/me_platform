"""
Deliverable 6 acceptance — "RBAC restricts access appropriately by role".

The SQL policy (auth.visible_projects, from access-control-poc/policy.sql)
must agree with the Python reference decision (me_platform.access.authorize,
the source of tests/acceptance/expected/access_matrix*.csv) for every demo
user in seed/access/users.json. Requires PG_DSN with make demo applied.
"""
import pytest

from me_platform import db
from me_platform.access import authorize


@pytest.fixture(scope="module")
def data():
    return authorize.load()


def _sql(user_id):
    """Visible demo projects (the reference matrix only knows the demo
    hierarchy DEX/CSC/LVC/RES; real IITA projects are also visible to
    all-scope roles and are excluded here)."""
    with db.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT v.project_id, v.fin FROM auth.visible_projects(%s) v "
                    "JOIN org.project p USING (project_id) WHERE p.validation_status = 'demo'", (user_id,))
        rows = cur.fetchall()
    return {r[0] for r in rows}, {r[0] for r in rows if r[1]}


def test_policy_function_matches_reference(data):
    users = data["users"]
    diffs = []
    for u in users:
        uid = u["user_id"]
        ref = authorize.decide(uid, data)
        known = {p["project_id"] for p in data["projects"]}   # other generators add demo projects the matrix never saw
        view, fin = (s & known for s in _sql(uid))
        exp_view = set() if ref.denied else set(ref.view)
        exp_fin = set() if ref.denied else set(ref.finance)
        if view != exp_view or fin != exp_fin:
            diffs.append((uid, sorted(view ^ exp_view), sorted(fin ^ exp_fin)))
    assert len(users) > 0
    assert not diffs, f"{len(diffs)} users differ: {diffs[:5]}"


def test_four_contract_roles_are_present():
    """The service contract names senior management, programme leads, project
    officers and M&E/MELIA specialists; each must have at least one demo user."""
    with db.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT role, count(DISTINCT user_id) FROM auth.role_assignment GROUP BY role")
        counts = dict(cur.fetchall())
    for role in ("senior_management", "program_leader", "project_data_officer", "mel_staff"):
        assert counts.get(role, 0) >= 1, role


def test_unknown_user_sees_nothing():
    view, fin = _sql("U-999")
    assert view == set() and fin == set()
