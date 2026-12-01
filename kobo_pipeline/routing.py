"""Which submissions of a shared form belong to a project: the project's link to the form
(project_form.routing) names a question and the answers that mean this project, e.g.
{"field": "evt/evt_project", "values": ["aid_i_moz"]}. Applied before a dump is stored, so a
project's data log, map and drill-down only ever hold its own submissions."""
from __future__ import annotations

from typing import Any

from kobo_pipeline.engine import Row
from kobo_pipeline.submissions import _scalars


class RoutingError(ValueError):
    pass


def _rule(routing: dict[str, Any] | None) -> tuple[str, set[str]] | None:
    if not routing:
        return None
    field, values = routing.get("field"), routing.get("values")
    if not isinstance(field, str) or not field or not isinstance(values, list) or not values:
        raise RoutingError('a routing rule is {"field": question, "values": [answers]}')
    return field, {str(v).strip().casefold() for v in values}


def _answer(submission: dict[str, Any], field: str) -> str | None:
    value = Row(_scalars(submission)).get(field)
    return None if value is None else str(value).strip().casefold()


def route(submissions: list[dict[str, Any]], routing: dict[str, Any] | None) -> list[dict[str, Any]]:
    """The project's submissions; all of them without a rule."""
    rule = _rule(routing)
    if rule is None:
        return submissions
    field, values = rule
    if submissions and all(_answer(s, field) is None for s in submissions):
        raise RoutingError(f"no submission answers the routing question {field!r}: has the form changed?")
    return [s for s in submissions if _answer(s, field) in values]


def unmatched(submissions: list[dict[str, Any]], routings: list[dict[str, Any] | None]) -> int | None:
    """Submissions no linked project takes; None when some project takes them all (no rule)."""
    rules = [_rule(r) for r in routings]
    if not rules or any(r is None for r in rules):
        return None
    return sum(not any(_answer(s, field) in values for field, values in rules) for s in submissions)
