"""SQL against the backend's corev2 tables (public schema, created by Hibernate).

Rows the backend soft deleted have deleted_date set; they are ignored here, the
same way the backend's @SQLRestriction ignores them. Inserts set id = uuidv7() explicitly:
the backend generates ids in Hibernate, so the id columns have no database default.
"""
from __future__ import annotations

from typing import Any, Iterable
from uuid import UUID

import pandas as pd
import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

AUDITOR = "kobo-pipeline"


def connect(dsn: str) -> psycopg.Connection:
    return psycopg.connect(dsn, autocommit=True, row_factory=dict_row)


def project_kpis(conn: psycopg.Connection, project_codes: Iterable[str] | None = None) -> list[dict[str, Any]]:
    """ProjectKpis with a Kobo block or a mapping document, with their project, program and KPI."""
    codes = list(project_codes or [])
    return conn.execute(
        """
        SELECT pk.id, pk.asset_uid, pk.block_key, pk.value_question, pk.mapping,
               pk.data_source_config,
               -- an indicator that inherits uses its KPI's institution-level config (whose aggregateMethod
               -- is not used: the KPI's own aggregation_method applies)
               CASE WHEN pk.inherit_disaggregator_config THEN k.disaggregator_config - 'aggregateMethod'
                    ELSE pk.disaggregator_config END AS disaggregator_config,
               p.id AS project_id, p.code AS project_code, p.area_admin0 AS project_countries,
               pg.id AS program_id, pg.code AS program_code,
               k.id AS kpi_id, k.code AS kpi_code, k.aggregation_method
        FROM project_kpi pk
        JOIN project p ON p.id = pk.project_id AND p.deleted_date IS NULL
        JOIN program pg ON pg.id = pk.program_id AND pg.deleted_date IS NULL
        JOIN kpi k ON k.id = pk.kpi_id AND k.deleted_date IS NULL
        WHERE pk.deleted_date IS NULL
          AND pk.asset_uid IS NOT NULL AND (pk.block_key IS NOT NULL OR pk.mapping IS NOT NULL)
          AND (cardinality(%(codes)s::text[]) = 0 OR p.code = ANY(%(codes)s::text[]))
        ORDER BY p.code, k.code
        """,
        {"codes": codes},
    ).fetchall()


def form_routings(conn: psycopg.Connection, asset_uids: Iterable[str]) -> dict[str, dict[UUID, dict | None]]:
    """asset uid -> {project id: the project's routing rule on that form, or None}."""
    rows = conn.execute(
        """
        SELECT f.project_id, f.asset_uid, f.routing FROM project_form f
        WHERE f.deleted_date IS NULL AND f.asset_uid = ANY(%s::text[])
        """,
        (list(asset_uids),),
    ).fetchall()
    result: dict[str, dict[UUID, dict | None]] = {}
    for r in rows:
        result.setdefault(r["asset_uid"], {})[r["project_id"]] = r["routing"]
    return result


def insert_data_log(conn: psycopg.Connection, project_id: UUID, program_id: UUID | None, asset_uid: str,
                    submissions: list[dict[str, Any]], auditor: str = AUDITOR) -> UUID:
    row = conn.execute(
        """
        INSERT INTO data_log (id, project_id, program_id, asset_uid, submission_count, data, deleted,
                                 created_by, created_date, last_modified_by, last_modified_date)
        VALUES (uuidv7(), %s, %s, %s, %s, %s, false, %s, now(), %s, now())
        RETURNING id
        """,
        (project_id, program_id, asset_uid, len(submissions), Jsonb(submissions), auditor, auditor),
    ).fetchone()
    return row["id"]


def latest_data_log(conn: psycopg.Connection, project_id: UUID, asset_uid: str) -> dict[str, Any] | None:
    return conn.execute(
        """
        SELECT id, data, created_date FROM data_log
        WHERE project_id = %s AND asset_uid = %s AND deleted_date IS NULL
        ORDER BY id DESC LIMIT 1  -- ids are uuidv7 from the DB, so time ordered for API and pipeline rows alike
        """,
        (project_id, asset_uid),
    ).fetchone()


# Dumps the pipeline wrote that a newer dump of the same project and form replaces, and that nothing points
# to any more: no live outcome (dataset_id), no live outcome's lineage and no map row.
SUPERSEDED_DUMPS = """
WITH counted_from AS (
    SELECT DISTINCT unit ->> 'd' AS dataset_id
    FROM outcome_lineage l
    JOIN kpi_outcome o ON o.id = l.outcome_id AND o.deleted_date IS NULL
    CROSS JOIN LATERAL jsonb_array_elements(l.units) AS unit
    WHERE unit ->> 'd' IS NOT NULL
),
superseded AS (
    SELECT d.id, d.asset_uid, p.code AS project_code
    FROM data_log d
    LEFT JOIN project p ON p.id = d.project_id
    WHERE d.created_by = %(by)s AND d.deleted_date IS NULL
      AND (cardinality(%(codes)s::text[]) = 0 OR p.code = ANY(%(codes)s::text[]))
      AND EXISTS (SELECT 1 FROM data_log n
                  WHERE n.project_id IS NOT DISTINCT FROM d.project_id AND n.asset_uid = d.asset_uid
                    AND n.deleted_date IS NULL AND n.id > d.id)  -- uuidv7: a greater id is a newer dump
),
prunable AS (
    SELECT s.* FROM superseded s
    WHERE NOT EXISTS (SELECT 1 FROM kpi_outcome o WHERE o.dataset_id = s.id AND o.deleted_date IS NULL)
      AND NOT EXISTS (SELECT 1 FROM submission m WHERE m.dataset_id = s.id)
      AND s.id::text NOT IN (SELECT dataset_id FROM counted_from)
)
"""


def superseded_dumps(conn: psycopg.Connection, project_codes: Iterable[str] | None = None,
                     delete: bool = False, auditor: str = AUDITOR) -> list[dict[str, Any]]:
    """Per project and form: how many superseded dumps there are that can go, and how many are kept because
    something still refers to them. With delete, removes the former for good."""
    params = {"by": auditor, "codes": list(project_codes or [])}
    summary = """
        SELECT s.project_code, s.asset_uid,
               count(x.id) AS prunable, count(*) - count(x.id) AS referenced
        FROM superseded s LEFT JOIN {source} x ON x.id = s.id
        GROUP BY s.project_code, s.asset_uid ORDER BY s.project_code, s.asset_uid
    """
    if not delete:
        return conn.execute(SUPERSEDED_DUMPS + summary.format(source="prunable"), params).fetchall()
    with conn.transaction():
        return conn.execute(
            SUPERSEDED_DUMPS
            + ", gone AS (DELETE FROM data_log WHERE id IN (SELECT id FROM prunable) RETURNING id)"
            + summary.format(source="gone"), params).fetchall()


def targets_baselines(conn: psycopg.Connection, kpi_id: UUID, program_id: UUID,
                      project_id: UUID) -> list[dict[str, Any]]:
    return conn.execute(
        """
        SELECT type, period_year, period_quarter, period_month, admin0_en, region, admin1_en,
               disaggregate, value
        FROM kpi_target_baseline
        WHERE kpi_id = %s AND program_id = %s AND project_id = %s
          AND deleted_date IS NULL AND value IS NOT NULL
        """,
        (kpi_id, program_id, project_id),
    ).fetchall()


def delete_pipeline_unverified(conn: psycopg.Connection, kpi_id: UUID, program_id: UUID, project_id: UUID) -> int:
    """Previous pipeline output for this KPI/program/project that nobody verified yet.
    Manually entered outcomes (no dataset id) are left alone."""
    params = (kpi_id, program_id, project_id)
    where = """kpi_id = %s AND program_id = %s AND project_id = %s
               AND status = 'UNVERIFIED' AND dataset_id IS NOT NULL AND deleted_date IS NULL"""
    conn.execute(f"DELETE FROM outcome_lineage WHERE outcome_id IN (SELECT id FROM kpi_outcome WHERE {where})", params)
    return conn.execute(f"DELETE FROM kpi_outcome WHERE {where}", params).rowcount


def live_outcomes(conn: psycopg.Connection, kpi_id: UUID, program_id: UUID, project_id: UUID) -> dict[tuple, dict]:
    """Cells that already hold a live outcome (verified, flagged or entered manually)."""
    rows = conn.execute(
        """
        SELECT id, period_year, period_quarter, period_month, admin0_en, region, admin1_en, disaggregate,
               value, status, dataset_id, pending_value
        FROM kpi_outcome
        WHERE kpi_id = %s AND program_id = %s AND project_id = %s AND deleted_date IS NULL
        """,
        (kpi_id, program_id, project_id),
    ).fetchall()
    return {cell_key(r): r for r in rows}


def rejected_cells(conn: psycopg.Connection, kpi_id: UUID, program_id: UUID, project_id: UUID) -> dict[tuple, Any]:
    """Cells whose pipeline outcome a reviewer rejected (soft deleted) -> the value last rejected."""
    rows = conn.execute(
        """
        SELECT period_year, period_quarter, period_month, admin0_en, region, admin1_en, disaggregate, value
        FROM kpi_outcome
        WHERE kpi_id = %s AND program_id = %s AND project_id = %s
          AND deleted_date IS NOT NULL AND dataset_id IS NOT NULL
        ORDER BY deleted_date
        """,
        (kpi_id, program_id, project_id),
    ).fetchall()
    return {cell_key(r): r["value"] for r in rows}


def set_pending_value(conn: psycopg.Connection, outcome_id: UUID, value: Any) -> None:
    """What the data now says about a reviewed outcome that differs from it (NULL: it agrees)."""
    conn.execute(
        "UPDATE kpi_outcome SET pending_value = %s, last_modified_by = %s, last_modified_date = now() WHERE id = %s",
        (value, AUDITOR, outcome_id),
    )


def cell_key(row: dict[str, Any]) -> tuple:
    month = row.get("period_month")
    return (
        int(row["period_year"]), row.get("period_quarter") or None,
        None if pd.isna(month) else int(month),  # None, NaN or pandas NA
        row.get("admin0_en") or None, row.get("region") or None, row.get("admin1_en") or None,
        tuple(sorted((row.get("disaggregate") or {}).items())),
    )


INSERT_OUTCOME = """
INSERT INTO kpi_outcome (
    id, kpi_id, program_id, project_id, period_year, period_quarter, period_month,
    admin0_en, region, admin1_en, disaggregate, value, numerator, denominator, dataset_id,
    progress, variance, on_track, status, deleted,
    created_by, created_date, last_modified_by, last_modified_date)
VALUES (
    %(id)s, %(kpi_id)s, %(program_id)s, %(project_id)s, %(period_year)s, %(period_quarter)s, %(period_month)s,
    %(admin0_en)s, %(region)s, %(admin1_en)s, %(disaggregate)s, %(value)s, %(numerator)s, %(denominator)s,
    %(dataset_id)s, %(progress)s, %(variance)s, %(on_track)s, 'UNVERIFIED', false,
    %(auditor)s, now(), %(auditor)s, now())
"""

INSERT_LINEAGE = """
INSERT INTO outcome_lineage (id, outcome_id, units, deleted,
    created_by, created_date, last_modified_by, last_modified_date)
VALUES (uuidv7(), %(outcome_id)s, %(units)s, false, %(auditor)s, now(), %(auditor)s, now())
"""


def insert_outcomes(conn: psycopg.Connection, rows: list[dict[str, Any]]) -> int:
    """Inserts the outcomes, and for those with a lineage (mapped indicators) what they were computed from."""
    if not rows:
        return 0
    ids = [r["id"] for r in conn.execute("SELECT uuidv7() AS id FROM generate_series(1, %s)", (len(rows),)).fetchall()]
    params = [{**r, "id": i, "numerator": r.get("numerator"), "denominator": r.get("denominator"),
               "disaggregate": Jsonb(r["disaggregate"] or {}), "auditor": AUDITOR} for i, r in zip(ids, rows)]
    lineage = [{"outcome_id": i, "units": Jsonb(r["lineage"]), "auditor": AUDITOR}
               for i, r in zip(ids, rows) if r.get("lineage")]
    with conn.cursor() as cur:
        cur.executemany(INSERT_OUTCOME, params)
        if lineage:
            cur.executemany(INSERT_LINEAGE, lineage)
    return len(rows)


# ---------------------------------------------------------------- submissions (extract_geom)


def submission_table_exists(conn: psycopg.Connection) -> bool:
    return conn.execute("SELECT to_regclass('public.submission') IS NOT NULL AS found").fetchone()["found"]


def dumps_to_explode(conn: psycopg.Connection, dataset_ids: list[UUID], project_codes: list[str],
                     only_missing: bool) -> list[dict[str, Any]]:
    """The data_logs whose submissions to (re)build. Without dataset ids that is the latest
    dump of each project asset: older dumps repeat the same submissions. only_missing skips
    dumps that already have submission rows."""
    return conn.execute(
        """
        SELECT d.id, d.project_id, d.program_id, d.asset_uid, p.code AS project_code
        FROM data_log d
        LEFT JOIN project p ON p.id = d.project_id
        WHERE d.deleted_date IS NULL
          AND (cardinality(%(ids)s::uuid[]) = 0 OR d.id = ANY(%(ids)s::uuid[]))
          AND (cardinality(%(ids)s::uuid[]) > 0 OR d.id = (
                SELECT l.id FROM data_log l
                WHERE l.project_id IS NOT DISTINCT FROM d.project_id AND l.asset_uid = d.asset_uid
                  AND l.deleted_date IS NULL
                ORDER BY l.id DESC LIMIT 1))  -- uuidv7: the greatest id is the newest dump
          AND (cardinality(%(codes)s::text[]) = 0 OR p.code = ANY(%(codes)s::text[]))
          AND (NOT %(only_missing)s OR NOT EXISTS (SELECT 1 FROM submission s WHERE s.dataset_id = d.id))
        ORDER BY d.id
        """,
        {"ids": dataset_ids, "codes": project_codes, "only_missing": only_missing},
    ).fetchall()


def data_log_data(conn: psycopg.Connection, dataset_id: UUID) -> list[dict[str, Any]]:
    return conn.execute("SELECT data FROM data_log WHERE id = %s", (dataset_id,)).fetchone()["data"] or []


INSERT_SUBMISSION = """
INSERT INTO submission (
    id, dataset_id, project_id, program_id, submission_id, submission_uuid, submission_time, submission_index,
    kpi_id, admin0_en, region, admin1_en, admin2_en, geom, deleted,
    created_by, created_date, last_modified_by, last_modified_date)
VALUES (
    uuidv7(), %(dataset_id)s, %(project_id)s, %(program_id)s, %(submission_id)s, %(submission_uuid)s,
    %(submission_time)s, %(submission_index)s,
    %(kpi_id)s, %(admin0_en)s, %(region)s, %(admin1_en)s, %(admin2_en)s,
    CASE WHEN %(lon)s::float8 IS NULL THEN NULL
         ELSE ST_SetSRID(ST_MakePoint(%(lon)s::float8, %(lat)s::float8), 4326) END,
    false, %(auditor)s, now(), %(auditor)s, now())
"""


def replace_submissions(conn: psycopg.Connection, dataset_id: UUID, project_id: UUID | None, asset_uid: str,
                        rows: list[dict[str, Any]]) -> int:
    """Store a dump's submissions in place of the earlier ones: its own rows and those of the
    older dumps of the same project asset (the same submissions, dumped before), in one transaction."""
    with conn.transaction():
        conn.execute(
            """
            DELETE FROM submission s USING data_log d
            WHERE s.dataset_id = d.id AND (d.id = %(id)s OR (
                  d.project_id IS NOT DISTINCT FROM %(project)s AND d.asset_uid = %(asset)s AND d.id < %(id)s))
            """,
            {"id": dataset_id, "project": project_id, "asset": asset_uid},
        )
        if rows:
            params = [{**r, "dataset_id": dataset_id, "project_id": project_id, "auditor": AUDITOR} for r in rows]
            with conn.cursor() as cur:
                cur.executemany(INSERT_SUBMISSION, params)
    return len(rows)


# ---------------------------------------------------------------- synthetic data (synth.py)


def project_synth_meta(conn: psycopg.Connection, project_ids: list[UUID]) -> dict[UUID, dict[str, Any]]:
    """Active years and countries (the project's area_admin0) of the projects."""
    rows = conn.execute(
        "SELECT id, start_year, end_year, area_admin0 FROM project WHERE id = ANY(%s::uuid[])", (project_ids,)
    ).fetchall()
    return {r["id"]: {"start_year": r["start_year"], "end_year": r["end_year"], "countries": r["area_admin0"] or []}
            for r in rows}


def wipe_synthetic(conn: psycopg.Connection, project_id: UUID) -> None:
    """Remove a project's synthetic data and what was derived from it: outcomes of its synthetic dumps,
    their submission rows and the dumps, and the synthetic targets and baselines."""
    ids = [r["id"] for r in conn.execute(
        "SELECT id FROM data_log WHERE project_id = %s AND created_by = 'synth'", (project_id,)).fetchall()]
    conn.execute("DELETE FROM kpi_outcome WHERE dataset_id = ANY(%s::uuid[])", (ids,))
    conn.execute("DELETE FROM submission WHERE dataset_id = ANY(%s::uuid[])", (ids,))
    conn.execute("DELETE FROM data_log WHERE id = ANY(%s::uuid[])", (ids,))
    conn.execute("DELETE FROM kpi_target_baseline WHERE project_id = %s AND created_by = 'synth'", (project_id,))


INSERT_TARGET_BASELINE = """
INSERT INTO kpi_target_baseline (
    id, kpi_id, program_id, project_id, period_year, period_quarter, period_month,
    admin0_en, region, admin1_en, disaggregate, value, type, deleted,
    created_by, created_date, last_modified_by, last_modified_date)
VALUES (
    uuidv7(), %(kpi_id)s, %(program_id)s, %(project_id)s, %(period_year)s, %(period_quarter)s, %(period_month)s,
    %(admin0_en)s, %(region)s, %(admin1_en)s, %(disaggregate)s, %(value)s, %(type)s, false,
    %(auditor)s, now(), %(auditor)s, now())
"""


def insert_targets_baselines(conn: psycopg.Connection, rows: list[dict[str, Any]], auditor: str = AUDITOR) -> int:
    if not rows:
        return 0
    params = [{**r, "disaggregate": Jsonb(r["disaggregate"] or {}), "auditor": auditor} for r in rows]
    with conn.cursor() as cur:
        cur.executemany(INSERT_TARGET_BASELINE, params)
    return len(rows)


def verify_outcomes_before(conn: psycopg.Connection, year: int, dataset_auditor: str = "synth") -> int:
    """Mark the UNVERIFIED outcomes of years before `year` that came from synthetic dumps as VERIFIED."""
    cur = conn.execute(
        """
        UPDATE kpi_outcome o SET status = 'VERIFIED', verified_by = %(by)s, verified_date = now(),
               last_modified_by = %(by)s, last_modified_date = now()
        WHERE o.status = 'UNVERIFIED' AND o.period_year < %(year)s AND o.deleted_date IS NULL
          AND o.dataset_id IN (SELECT id FROM data_log WHERE created_by = %(by)s)
        """,
        {"year": year, "by": dataset_auditor},
    )
    return cur.rowcount
