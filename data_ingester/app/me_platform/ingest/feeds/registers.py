"""
registers.py — the nine simulated register feeds as CsvFeed connectors over
seed/registers/*.csv, and `load_all()` used by `make ingest-feeds`.

Each entry is the place a real connector will replace the CsvFeed:
  student            ← Capacity Development Office registry export
  training_attendance← CDO course register (or the Kobo course-attendance form)
  variety_release    ← national variety-release registries / gazettes
  genetic_gain       ← breeding data management system (BMS / EBS)
  genebank_assessment← Genebank QMS / Crop Trust performance reports
  taat_catalogue     ← TAAT e-Catalogue export or API
  innovation_adoption← partnership / scaling register
  collaboration      ← partnership register (MoUs)
  engagement         ← awards / invitations / policy-engagement register
  proposal           ← grants / proposal pipeline export
"""
from __future__ import annotations

import os

from me_platform.ingest.feeds.base import CsvFeed, load
from me_platform.synth.reference import ROOT

DIR = os.path.join(os.environ.get("ME_SEED_DIR", os.path.join(ROOT, "seed")), "registers")

FEEDS = [
    CsvFeed("student", "feed.student",
            ["source_record_id", "program_id", "project_id", "degree", "sex", "nationality", "university", "enrolled_on",
             "thesis_accepted_on", "thesis_ref"], os.path.join(DIR, "student.csv")),
    CsvFeed("training_attendance", "feed.training_attendance",
            ["source_record_id", "program_id", "project_id", "course_code", "course_date", "country_code", "attendee_hash",
             "attendee_role", "sex", "organisation_id"], os.path.join(DIR, "training_attendance.csv")),
    CsvFeed("variety_release", "feed.variety_release",
            ["source_record_id", "program_id", "project_id", "variety_id", "variety_name", "commodity_id", "country_code",
             "released_on", "gazette_ref"], os.path.join(DIR, "variety_release.csv")),
    CsvFeed("genetic_gain", "feed.genetic_gain",
            ["source_record_id", "program_id", "project_id", "commodity_id", "year", "gain_pct", "trial_count", "report_ref"],
            os.path.join(DIR, "genetic_gain.csv")),
    CsvFeed("genebank_assessment", "feed.genebank_assessment",
            ["source_record_id", "program_id", "assessed_on", "compliance_pct", "validated", "report_ref"],
            os.path.join(DIR, "genebank_assessment.csv"), boolean_cols=("validated",)),
    CsvFeed("taat_catalogue", "feed.taat_catalogue",
            ["source_record_id", "innovation_id", "innovation_name", "program_id", "project_id", "catalogued_on", "catalogue_url"],
            os.path.join(DIR, "taat_catalogue.csv")),
    CsvFeed("innovation_adoption", "feed.innovation_adoption",
            ["source_record_id", "innovation_id", "partner_org_id", "program_id", "project_id", "adopted_on", "agreement_ref"],
            os.path.join(DIR, "innovation_adoption.csv")),
    CsvFeed("collaboration", "feed.collaboration",
            ["source_record_id", "partner_org_id", "partner_type", "program_id", "project_id", "start_date", "end_date", "mou_ref"],
            os.path.join(DIR, "collaboration.csv")),
    CsvFeed("engagement", "feed.engagement",
            ["source_record_id", "engagement_type", "event_id", "program_id", "project_id", "occurred_on", "country_code",
             "counterpart", "staff_id", "evidence_ref"], os.path.join(DIR, "engagement.csv")),
    CsvFeed("proposal", "feed.proposal",
            ["source_record_id", "program_id", "project_id", "donor_org_id", "submitted_on", "decided_on", "status",
             "has_gysi", "has_climate", "has_nutrition", "amount_usd"], os.path.join(DIR, "proposal.csv"),
            boolean_cols=("has_gysi", "has_climate", "has_nutrition")),
]


def load_all() -> dict[str, int]:
    out = {}
    for f in FEEDS:
        if os.path.exists(f.path):
            out[f.name] = load(f)
            print(f"feed:{f.name:22s} {out[f.name]:6d} rows")
        else:
            print(f"feed:{f.name:22s} (no file at {f.path}; run python -m me_platform.synth.registers)")
    return out


if __name__ == "__main__":
    load_all()
