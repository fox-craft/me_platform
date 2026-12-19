"""Operation 4: remove the data logs a newer dump has replaced.

Every dump holds all of a form's submissions, so once a newer one is stored the older one repeats it
(and whatever was edited or deleted in KoboToolbox since is out of date). An older dump is kept only
while something still points into it: a verified, flagged or unverified outcome, what an outcome was
counted from (its lineage), or a map row. Only the pipeline's own dumps are removed; data uploaded
through the API, and the newest dump of each project and form, always stay.

Run it after extract and geom, which move the unverified outcomes and the map rows to the new dump.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field

import psycopg

from kobo_pipeline import db

log = logging.getLogger(__name__)


@dataclass
class PruneReport:
    deleted: int = 0          # with dry_run: how many would be
    referenced: int = 0       # superseded, but still pointed at
    by_form: list[dict] = field(default_factory=list)


def prune(conn: psycopg.Connection, project_codes: list[str] | None = None, dry_run: bool = False) -> PruneReport:
    report = PruneReport()
    for row in db.superseded_dumps(conn, project_codes, delete=not dry_run):
        report.by_form.append(row)
        report.deleted += row["prunable"]
        report.referenced += row["referenced"]
        if row["prunable"] or row["referenced"]:
            log.info("%s: asset %s: %d superseded dumps %s, %d kept (outcomes or map points refer to them)",
                     row["project_code"], row["asset_uid"], row["prunable"],
                     "would be deleted" if dry_run else "deleted", row["referenced"])
    return report
