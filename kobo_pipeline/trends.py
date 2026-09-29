"""Progress, variance and onTrack for outcome rows.

Mirrors the backend's corev2 TrendCalculator so pipeline and API outcomes agree:
- target:   same admin area and disaggregate, exactly the outcome's period
- baseline: same admin area and disaggregate, the latest one at or before the outcome's year
- progress = (actual - baseline) / (target - baseline) * 100   (None when target == baseline)
- variance = (actual - target) / target * 100                  (None when target == 0)
- onTrack  = actual >= target
Only set when both a target and a baseline match.
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from typing import Any

import pandas as pd

QUARTER_RANK = {None: 0, "Q1": 1, "Q2": 2, "Q3": 3, "Q4": 4}
HUNDRED = Decimal(100)


def _admin(row: Any) -> tuple:
    return tuple(row.get(level) or None for level in ("admin0_en", "region", "admin1_en"))


def _dis(row: Any) -> tuple:
    return tuple(sorted((row.get("disaggregate") or {}).items()))


def _period(row: Any) -> tuple:
    month = row.get("period_month")
    return (int(row["period_year"]), row.get("period_quarter") or None,
            None if month is None or pd.isna(month) else int(month))


def _period_rank(period: tuple) -> tuple:
    year, quarter, month = period
    return year, QUARTER_RANK[quarter], month or 0


def _percent(numerator: Decimal, denominator: Decimal) -> float:
    ratio = (numerator / denominator).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
    return float((ratio * HUNDRED).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def trend(actual: Decimal | None, target: Decimal | None, baseline: Decimal | None) -> dict[str, Any]:
    if actual is None or target is None or baseline is None:
        return {"progress": None, "variance": None, "on_track": None}
    return {
        "progress": None if target == baseline else _percent(actual - baseline, target - baseline),
        "variance": None if target == 0 else _percent(actual - target, target),
        "on_track": actual >= target,
    }


def add_trends(outcomes: pd.DataFrame, targets_baselines: list[dict[str, Any]]) -> pd.DataFrame:
    """Adds progress, variance and on_track columns. `targets_baselines` are the live
    me.kpi_target_baseline rows of the same KPI, program and project."""
    targets: dict[tuple, Decimal] = {}
    baselines: dict[tuple, list[tuple[tuple, Decimal]]] = {}
    for tb in targets_baselines:
        cell = (_admin(tb), _dis(tb))
        if tb["type"] == "TARGET":
            targets[(cell, _period(tb))] = Decimal(tb["value"])
        else:
            baselines.setdefault(cell, []).append((_period(tb), Decimal(tb["value"])))

    results = []
    for row in outcomes.to_dict("records"):
        cell = (_admin(row), _dis(row))
        period = _period(row)
        target = targets.get((cell, period))
        eligible = [b for b in baselines.get(cell, []) if b[0][0] <= period[0]]
        baseline = max(eligible, key=lambda b: _period_rank(b[0]))[1] if eligible else None
        actual = None if row["value"] is None else Decimal(str(row["value"]))
        results.append(trend(actual, target, baseline))

    out = outcomes.copy()
    trends = pd.DataFrame(results, columns=["progress", "variance", "on_track"], index=out.index)
    return pd.concat([out, trends], axis=1)
