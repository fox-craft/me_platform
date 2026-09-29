"""Operation 1: dump each project's Kobo submissions into me.data_log."""
from __future__ import annotations

import logging
from collections import defaultdict
from dataclasses import dataclass, field

import psycopg

from kobo_pipeline import db
from kobo_pipeline.config import Settings
from kobo_pipeline.kobo import KoboClient

log = logging.getLogger(__name__)


@dataclass
class DumpReport:
    dumped: dict[str, dict[str, int]] = field(default_factory=dict)  # project -> asset -> submissions
    failed: dict[str, str] = field(default_factory=dict)             # project -> error


def dump(conn: psycopg.Connection, settings: Settings, project_codes: list[str] | None = None,
         clients: dict[str, KoboClient] | None = None) -> DumpReport:
    """Per project, download every asset first and then store all of them in one
    transaction: a project gets either a complete new dump or none at all."""
    clients = clients if clients is not None else {}
    # (project id, code) -> asset -> (server, program id of the asset's ProjectKpi)
    assets_by_project: dict[tuple, dict[str, tuple]] = defaultdict(dict)
    for pk in db.project_kpis(conn, project_codes):
        server = ((pk["data_source_config"] or {}).get("server") or settings.kobo_server).rstrip("/")
        assets_by_project[(pk["project_id"], pk["project_code"])][pk["asset_uid"]] = (server, pk["program_id"])

    report = DumpReport()
    for (project_id, code), assets in assets_by_project.items():
        try:
            fetched = {}
            for asset_uid, (server, _) in assets.items():
                client = clients.get(server) or clients.setdefault(
                    server, KoboClient(server, settings.kobo_token, settings.page_size, settings.timeout))
                fetched[asset_uid] = client.submissions(asset_uid)
            with conn.transaction():
                for asset_uid, submissions in fetched.items():
                    program_id = assets[asset_uid][1]
                    dataset_id = db.insert_data_log(conn, project_id, program_id, asset_uid, submissions)
                    log.info("%s: asset %s -> data_log %s (%d submissions)", code, asset_uid, dataset_id,
                             len(submissions))
            report.dumped[code] = {a: len(s) for a, s in fetched.items()}
        except Exception as e:  # one project's failure must not stop the others
            log.error("%s: dump failed, nothing stored for this project: %s", code, e)
            report.failed[code] = str(e)
    return report
