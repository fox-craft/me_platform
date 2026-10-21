"""Turn one ProjectKpi's survey block into KPI outcome values (pandas).

A ProjectKpi carries (see the backend's corev2 ProjectKpi):
  block_key            the survey group/repeat holding this KPI's questions
  value_question       the answer to aggregate (none for COUNT / DISTINCT_COUNT)
  disaggregator_config {"disaggregatorMappings": {"sex": "rsp_sex"},
                        "adminMappings": {"admin0_en": "adm0", "region": "...", "admin1_en": "adm1"},
                        "filterMappings": {"consent": "yes"},
                        "aggregateMethod": null | override of the KPI's method}
  data_source_config   optional extras, all keys optional:
                        dateQuestion        date used for the period (default "_submission_time")
                        periodLevel         "year" | "quarter" (default) | "month"
                        distinctKey         respondent key for DISTINCT_COUNT (default "_uuid")
                        weightQuestion      weights for WEIGHTED_AVERAGE (default: plain mean)
                        denominatorQuestion denominator for RATIO (default: plain mean)
                        positiveValues      answers counted as "yes" by PERCENTAGE (default yes/true/1)
                        kpiQuestion         question naming the KPI a submission reports on (default "kpi")
                        kpiValue            its answer for this KPI (default: the KPI's code)
                        choiceLabels        {question: {code: label}} applied to admin and
                                            disaggregate answers, e.g. {"adm0": {"NGA": "Nigeria"}}

Output: one row per period × admin area × disaggregate. The total row has
disaggregate {} and one row per value of each disaggregator ({"sex": "female"}).
Rows sit at the finest admin level configured, so totals never double count.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Callable

import pandas as pd

from kobo_pipeline.submissions import RowReader, block_rows

log = logging.getLogger(__name__)

ADMIN_LEVELS = ("admin0_en", "region", "admin1_en")
PERIOD_COLUMNS = ("period_year", "period_quarter", "period_month")
OUTCOME_COLUMNS = (*PERIOD_COLUMNS, *ADMIN_LEVELS, "disaggregate", "value")
COUNT_BASED = {"COUNT", "DISTINCT_COUNT"}
DEFAULT_POSITIVE = ("yes", "true", "1", "y")


@dataclass(frozen=True)
class KpiSource:
    """Extraction settings for one ProjectKpi."""
    block_key: str
    method: str
    value_question: str | None = None
    disaggregators: dict[str, str] = field(default_factory=dict)
    admin: dict[str, str] = field(default_factory=dict)
    filters: dict[str, str] = field(default_factory=dict)
    date_question: str = "_submission_time"
    period_level: str = "quarter"
    distinct_key: str = "_uuid"
    weight_question: str | None = None
    denominator_question: str | None = None
    positive_values: tuple[str, ...] = DEFAULT_POSITIVE
    choice_labels: dict[str, dict[str, str]] = field(default_factory=dict)
    # the KPI the source belongs to: a submission that answers kpi_question with another KPI's code is skipped
    kpi_code: str | None = None
    kpi_question: str = "kpi"
    kpi_value: str | None = None  # the answer naming this KPI when it is not the KPI's code

    @classmethod
    def from_project_kpi(cls, pk: dict[str, Any]) -> KpiSource:
        dis = pk.get("disaggregator_config") or {}
        dsc = pk.get("data_source_config") or {}
        method = dis.get("aggregateMethod") or pk["aggregation_method"]
        level = dsc.get("periodLevel", "quarter")
        if level not in ("year", "quarter", "month"):
            raise ValueError(f"periodLevel must be year, quarter or month, got {level!r}")
        if method not in COUNT_BASED and not pk.get("value_question"):
            raise ValueError(f"{method} needs a value question")
        return cls(
            block_key=pk["block_key"],
            method=method,
            value_question=pk.get("value_question"),
            disaggregators=dis.get("disaggregatorMappings") or {},
            admin={k: v for k, v in (dis.get("adminMappings") or {}).items() if k in ADMIN_LEVELS},
            filters=dis.get("filterMappings") or {},
            date_question=dsc.get("dateQuestion", "_submission_time"),
            period_level=level,
            distinct_key=dsc.get("distinctKey", "_uuid"),
            weight_question=dsc.get("weightQuestion"),
            denominator_question=dsc.get("denominatorQuestion"),
            positive_values=tuple(str(v).lower() for v in dsc.get("positiveValues", DEFAULT_POSITIVE)),
            choice_labels=dsc.get("choiceLabels") or {},
            kpi_code=pk.get("kpi_code"),
            kpi_question=dsc.get("kpiQuestion") or "kpi",
            kpi_value=dsc.get("kpiValue") or None,
        )


# --------------------------------------------------------------------------- frame


def build_frame(submissions: list[dict[str, Any]], src: KpiSource) -> pd.DataFrame:
    """One row per block row (submission, or repeat instance) that passes the filters."""
    records = []
    for sub in submissions:
        if not reports_kpi(sub, src):
            continue
        for row in block_rows(sub, src.block_key):
            r = RowReader(row, src.block_key)
            if not _passes(r, src.filters):
                continue
            rec = {
                "date": r.get(src.date_question),
                "value": r.get(src.value_question),
                "weight": r.get(src.weight_question),
                "denominator": r.get(src.denominator_question),
                "distinct": r.get(src.distinct_key),
            }
            for level in ADMIN_LEVELS:
                question = src.admin.get(level)
                rec[level] = _label(src, question, r.get(question))
            for name, question in src.disaggregators.items():
                rec[f"dis:{name}"] = _label(src, question, r.get(question))
            records.append(rec)

    columns = ["date", "value", "weight", "denominator", "distinct", *ADMIN_LEVELS,
               *(f"dis:{n}" for n in src.disaggregators)]
    frame = pd.DataFrame.from_records(records, columns=columns)
    frame["date"] = pd.to_datetime(frame["date"], errors="coerce", utc=True, format="mixed")
    undated = frame["date"].isna().sum()
    if undated:
        log.warning("block %s: %d rows without a usable %s dropped", src.block_key, undated, src.date_question)
        frame = frame[frame["date"].notna()]
    return _add_period(frame, src.period_level)


def reports_kpi(submission: dict[str, Any], src: KpiSource) -> bool:
    """A submission names the KPI it reports on by answering the KPI question (default "kpi") with the KPI's
    code; one that names another KPI is not this source's. Without an answer (or a known code) it may be any."""
    expected = src.kpi_value or src.kpi_code
    if not expected:
        return True
    answer = RowReader(submission, "").get(src.kpi_question)
    return answer in (None, "") or str(answer).strip().lower() == expected.strip().lower()


def selects(submission: dict[str, Any], src: KpiSource) -> bool:
    """Whether the submission feeds this KPI: it answered the KPI's block and a row of it
    passes the filters (the rows build_frame turns into outcome values)."""
    return reports_kpi(submission, src) and any(
        _passes(RowReader(row, src.block_key), src.filters) for row in block_rows(submission, src.block_key))


def _passes(r: RowReader, filters: dict[str, str]) -> bool:
    for question, wanted in filters.items():
        answer = r.get(question)
        # select_multiple answers are space separated codes
        if answer is None or str(wanted).lower() not in str(answer).lower().split():
            return False
    return True


def _label(src: KpiSource, question: str | None, answer: Any) -> str | None:
    if answer is None or answer == "":
        return None
    labels = src.choice_labels.get(question or "", {})
    return labels.get(str(answer), str(answer))


def _add_period(frame: pd.DataFrame, level: str) -> pd.DataFrame:
    frame = frame.copy()
    dates = frame["date"]
    frame["period_year"] = dates.dt.year.astype("Int64")
    frame["period_quarter"] = ("Q" + dates.dt.quarter.astype(str)) if level != "year" else None
    frame["period_month"] = dates.dt.month.astype("Int64") if level == "month" else pd.NA
    return frame


# ----------------------------------------------------------------------- aggregate


def aggregate(frame: pd.DataFrame, src: KpiSource) -> pd.DataFrame:
    """Outcome rows: totals, then one breakdown per disaggregator value."""
    combine = _AGGREGATORS[src.method]
    keys = [*PERIOD_COLUMNS, *ADMIN_LEVELS]
    parts = [_grouped(frame, keys, combine, src, None)]
    for name in src.disaggregators:
        parts.append(_grouped(frame[frame[f"dis:{name}"].notna()], keys, combine, src, name))
    out = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=OUTCOME_COLUMNS)
    return out.loc[out["value"].notna(), list(OUTCOME_COLUMNS)].reset_index(drop=True)


def _grouped(frame: pd.DataFrame, keys: list[str], combine, src: KpiSource, dis_name: str | None) -> pd.DataFrame:
    if frame.empty:
        return pd.DataFrame(columns=OUTCOME_COLUMNS)
    by = keys + ([f"dis:{dis_name}"] if dis_name else [])
    rows = []
    for group_key, group in frame.groupby(by, dropna=False, sort=True):
        values = dict(zip(by, group_key))
        rows.append({
            **{k: _none_if_na(values[k]) for k in keys},
            "disaggregate": {dis_name: values[f"dis:{dis_name}"]} if dis_name else {},
            "value": combine(group, src),
        })
    return pd.DataFrame(rows, columns=OUTCOME_COLUMNS)


def _numeric(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce")


def _count(g: pd.DataFrame, src: KpiSource) -> float:
    return float(len(g))


def _distinct_count(g: pd.DataFrame, src: KpiSource) -> float:
    return float(g["distinct"].dropna().nunique())


def _sum(g: pd.DataFrame, src: KpiSource) -> float | None:
    v = _numeric(g["value"]).dropna()
    return float(v.sum()) if len(v) else None


def _mean(g: pd.DataFrame, src: KpiSource) -> float | None:
    v = _numeric(g["value"]).dropna()
    return float(v.mean()) if len(v) else None


def _weighted_average(g: pd.DataFrame, src: KpiSource) -> float | None:
    if not src.weight_question:
        return _mean(g, src)
    both = pd.DataFrame({"v": _numeric(g["value"]), "w": _numeric(g["weight"])}).dropna()
    total = both["w"].sum()
    return float((both["v"] * both["w"]).sum() / total) if total else None


def _percentage(g: pd.DataFrame, src: KpiSource) -> float | None:
    answered = g["value"].dropna().astype(str).str.strip().str.lower()
    answered = answered[answered != ""]
    if answered.empty:
        return None
    return float(answered.isin(src.positive_values).mean() * 100)


def _ratio(g: pd.DataFrame, src: KpiSource) -> float | None:
    if not src.denominator_question:
        return _mean(g, src)
    both = pd.DataFrame({"n": _numeric(g["value"]), "d": _numeric(g["denominator"])}).dropna()
    denominator = both["d"].sum()
    return float(both["n"].sum() / denominator) if denominator else None


def _latest(g: pd.DataFrame, src: KpiSource) -> float | None:
    dated = pd.DataFrame({"date": g["date"], "v": _numeric(g["value"])}).dropna()
    return float(dated.sort_values("date")["v"].iloc[-1]) if len(dated) else None


_AGGREGATORS: dict[str, Callable[[pd.DataFrame, KpiSource], float | None]] = {
    "COUNT": _count,
    "DISTINCT_COUNT": _distinct_count,
    "SUM": _sum,
    "AVERAGE": _mean,
    "WEIGHTED_AVERAGE": _weighted_average,
    "PERCENTAGE": _percentage,
    "RATIO": _ratio,
    "LATEST": _latest,
}


def _none_if_na(value: Any) -> Any:
    if value is None or (not isinstance(value, (list, dict)) and pd.isna(value)):
        return None
    if hasattr(value, "item"):  # numpy scalar -> python
        return value.item()
    return value


def to_decimal(value: float | None) -> Decimal | None:
    return None if value is None else Decimal(str(round(value, 4)))
