"""
reference.py — the one source of Program / Project / organisation codes for
every generator, read from seed/reference/*.csv (real IITA structure).

The older generators (surveys, publications, access) carry their own demo
codes (DEX, CSC, LVC, RES); they still run, and their rows are marked
validation_status = 'demo' so both worlds coexist in org.*. New generators
(registers) use these real codes.
"""
from __future__ import annotations

import csv
import os
from dataclasses import dataclass, field

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
REF = os.path.join(os.environ.get("ME_SEED_DIR", os.path.join(ROOT, "seed")), "reference")


@dataclass
class Project:
    project_id: str
    name: str
    acronym: str
    program_id: str
    start_year: int
    end_year: int
    status: str
    countries: list[str] = field(default_factory=list)
    donors: list[str] = field(default_factory=list)
    commodities: list[str] = field(default_factory=list)


def _rows(name: str) -> list[dict]:
    with open(os.path.join(REF, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def programs() -> list[dict]:
    return _rows("programs.csv")


def organisations(org_type: str | None = None) -> list[dict]:
    rows = _rows("organisations.csv")
    return [r for r in rows if org_type is None or r["org_type"] == org_type]


def countries() -> list[dict]:
    return _rows("countries.csv")


def commodities() -> list[dict]:
    return _rows("commodities.csv")


def projects() -> list[Project]:
    pc, pd, pcm = {}, {}, {}
    for r in _rows("project_countries.csv"):
        pc.setdefault(r["project_id"], []).append(r["country_code"])
    for r in _rows("project_donors.csv"):
        pd.setdefault(r["project_id"], []).append(r["donor_org_id"])
    for r in _rows("project_commodities.csv"):
        pcm.setdefault(r["project_id"], []).append(r["commodity_id"])
    out = []
    for r in _rows("projects.csv"):
        out.append(Project(r["project_id"], r["name"], r["acronym"], r["program_id"], int(r["start_year"]),
                           int(r["end_year"]), r["status"], pc.get(r["project_id"], []), pd.get(r["project_id"], []),
                           pcm.get(r["project_id"], [])))
    return out


def program_of(project_id: str) -> str:
    for p in projects():
        if p.project_id == project_id:
            return p.program_id
    raise KeyError(project_id)
