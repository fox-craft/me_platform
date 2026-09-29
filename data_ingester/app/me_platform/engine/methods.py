"""
engine/methods.py — the six aggregation strategies as SQL fragments, keyed by
org.kpi.agg_rule. The live views (0007–0009) inline these; the contribution
builder (engine/contributions.py) uses them to roll project contributions up
without ever summing percentages or re-counting a deduplicated entity.

    method            project contribution                 roll-up
    sum               count(*) / sum(value)                sum(contributions)
    count_distinct    count(DISTINCT entity)               count(DISTINCT entity) over the union of records
    percentage        numerator, denominator               sum(num) / sum(den)
    ratio             numerator, denominator               sum(num) / sum(den)
    weighted_average  Σ w·x, Σ w                           Σ w·x / Σ w
    cumulative        this period's increment              prior cumulative + increment
    latest_status     latest validated observation         latest across contributors
"""
from __future__ import annotations

ROLLUP = {
    "sum": "sum(numerator)",
    "count_distinct": "count(DISTINCT entity_id)",
    "percentage": "round(100.0 * sum(numerator) / nullif(sum(denominator), 0), 1)",
    "ratio": "round(sum(numerator) / nullif(sum(denominator), 0), 2)",
    "average": "round(avg(numerator), 2)",
    "weighted_average": "round(sum(numerator) / nullif(sum(denominator), 0), 2)",
    "cumulative": "sum(numerator)",   # over periods <= the target period
    "latest_status": "max(numerator) FILTER (WHERE rn = 1)",
}


def value_expr(agg_rule: str) -> str:
    try:
        return ROLLUP[agg_rule]
    except KeyError:
        raise ValueError(f"unknown aggregation method {agg_rule!r}") from None
