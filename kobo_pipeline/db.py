"""SQL against the backend's corev2 tables (schema "me", created by Hibernate).

Rows the backend soft deleted have deleted_date set; they are ignored here, the
same way the backend's @SQLRestriction ignores them. Inserts set id = uuidv7() explicitly:
the backend generates ids in Hibernate, so the id columns have no database default.
"""
from __future__ import annotations

from typing import Any, Iterable
from uuid import UUID

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

AUDITOR = "kobo-pipeline"


def connect(dsn: str) -> psycopg.Connection:
    return psycopg.connect(dsn, autocommit=True, row_factory=dict_row)


def project_kpis(conn: psycopg.Connection, project_codes: Iterable[str] | None = None) -> list[dict[str, Any]]:
    """ProjectKpis with a Kobo block configured, with their project, program and KPI."""
    codes = list(project_codes or [])
    return conn.execute(
        """
        SELECT pk.id, pk.asset_uid, pk.block_key, pk.value_question,
               pk.data_source_config, pk.disaggregator_config,
               p.id AS project_id, p.code AS project_code,
               pg.id AS program_id, pg.code AS program_code,
               k.id AS kpi_id, k.code AS kpi_code, k.aggregation_method
        FROM me.project_kpi pk
        JOIN me.project p ON p.id = pk.project_id AND p.deleted_date IS NULL
        JOIN me.program pg ON pg.id = pk.program_id AND pg.deleted_date IS NULL
        JOIN me.kpi k ON k.id = pk.kpi_id AND k.deleted_date IS NULL
        WHERE pk.deleted_date IS NULL
          AND pk.asset_uid IS NOT NULL AND pk.block_key IS NOT NULL
          AND (cardinality(%(codes)s::text[]) = 0 OR p.code = ANY(%(codes)s::text[]))
        ORDER BY p.code, k.code
        """,
        {"codes": codes},
    ).fetchall()


def insert_data_log(conn: psycopg.Connection, project_id: UUID, program_id: UUID | None, asset_uid: str,
                    submissions: list[dict[str, Any]]) -> UUID:
    row = conn.execute(
        """
        INSERT INTO me.data_log (id, project_id, program_id, asset_uid, submission_count, data, deleted,
                                 created_by, created_date, last_modified_by, last_modified_date)
        VALUES (uuidv7(), %s, %s, %s, %s, %s, false, %s, now(), %s, now())
        RETURNING id
        """,
        (project_id, program_id, asset_uid, len(submissions), Jsonb(submissions), AUDITOR, AUDITOR),
    ).fetchone()
    return row["id"]


def latest_data_log(conn: psycopg.Connection, project_id: UUID, asset_uid: str) -> dict[str, Any] | None:
    return conn.execute(
        """
        SELECT id, data, created_date FROM me.data_log
        WHERE project_id = %s AND asset_uid = %s AND deleted_date IS NULL
        ORDER BY id DESC LIMIT 1  -- ids are uuidv7 from the DB, so time ordered for API and pipeline rows alike
        """,
        (project_id, asset_uid),
    ).fetchone()


def targets_baselines(conn: psycopg.Connection, kpi_id: UUID, program_id: UUID,
                      project_id: UUID) -> list[dict[str, Any]]:
    return conn.execute(
        """
        SELECT type, period_year, period_quarter, period_month, admin0_en, region, admin1_en,
               disaggregate, value
        FROM me.kpi_target_baseline
        WHERE kpi_id = %s AND program_id = %s AND project_id = %s
          AND deleted_date IS NULL AND value IS NOT NULL
        """,
        (kpi_id, program_id, project_id),
    ).fetchall()


def delete_pipeline_unverified(conn: psycopg.Connection, kpi_id: UUID, program_id: UUID, project_id: UUID) -> int:
    """Previous pipeline output for this KPI/program/project that nobody verified yet.
    Manually entered outcomes (no dataset id) are left alone."""
    cur = conn.execute(
        """
        DELETE FROM me.kpi_outcome
        WHERE kpi_id = %s AND program_id = %s AND project_id = %s
          AND status = 'UNVERIFIED' AND dataset_id IS NOT NULL
        """,
        (kpi_id, program_id, project_id),
    )
    return cur.rowcount


def existing_cells(conn: psycopg.Connection, kpi_id: UUID, program_id: UUID, project_id: UUID) -> set[tuple]:
    """Cells that already hold a live outcome (verified, or entered manually)."""
    rows = conn.execute(
        """
        SELECT period_year, period_quarter, period_month, admin0_en, region, admin1_en, disaggregate
        FROM me.kpi_outcome
        WHERE kpi_id = %s AND program_id = %s AND project_id = %s AND deleted_date IS NULL
        """,
        (kpi_id, program_id, project_id),
    ).fetchall()
    return {cell_key(r) for r in rows}


def cell_key(row: dict[str, Any]) -> tuple:
    month = row.get("period_month")
    return (
        int(row["period_year"]), row.get("period_quarter") or None,
        None if month is None or month != month else int(month),  # month != month: NaN
        row.get("admin0_en") or None, row.get("region") or None, row.get("admin1_en") or None,
        tuple(sorted((row.get("disaggregate") or {}).items())),
    )


INSERT_OUTCOME = """
INSERT INTO me.kpi_outcome (
    id, kpi_id, program_id, project_id, period_year, period_quarter, period_month,
    admin0_en, region, admin1_en, disaggregate, value, dataset_id,
    progress, variance, on_track, status, deleted,
    created_by, created_date, last_modified_by, last_modified_date)
VALUES (
    uuidv7(), %(kpi_id)s, %(program_id)s, %(project_id)s, %(period_year)s, %(period_quarter)s, %(period_month)s,
    %(admin0_en)s, %(region)s, %(admin1_en)s, %(disaggregate)s, %(value)s, %(dataset_id)s,
    %(progress)s, %(variance)s, %(on_track)s, 'UNVERIFIED', false,
    %(auditor)s, now(), %(auditor)s, now())
"""


def insert_outcomes(conn: psycopg.Connection, rows: list[dict[str, Any]]) -> int:
    if not rows:
        return 0
    params = [{**r, "disaggregate": Jsonb(r["disaggregate"] or {}), "auditor": AUDITOR} for r in rows]
    with conn.cursor() as cur:
        cur.executemany(INSERT_OUTCOME, params)
    return len(rows)
