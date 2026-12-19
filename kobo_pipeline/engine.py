"""Outcomes of indicators that have a mapping document (mapping.py):

    units -> filter -> identify -> (pool the indicator's sources) -> deduplicate -> break down -> calculate

A *unit* is what is counted: a submission, or one entry of a repeat (which also sees its parents'
answers). The sources of one indicator (same KPI, programme and project) are pooled before anything
is counted, so a person in two forms is one person.

Distinct counts: within the scope's window (submission, quarter, year or the whole project) each
identity is counted once, on its FIRST record, so the rows of a window add up to its distinct total
across periods and places. A person attribute (sex) is the identity's first filled answer in the
window; a record attribute (training topic) counts the identity once per value, so its breakdown can
add up to more than the total.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from itertools import product
from typing import Any, Iterator

import pandas as pd

from kobo_pipeline.geo import find_country, fold
from kobo_pipeline.mapping import Dimension, IdentityField, Mapping, MappingError
from kobo_pipeline.submissions import _is_repeat, _scalars

KEY_COLUMNS = ("period_year", "period_quarter", "period_month", "admin0_en", "region", "admin1_en")
COLUMNS = (*KEY_COLUMNS, "disaggregate", "value", "numerator", "denominator", "lineage")
UNKNOWN = "unknown"


@dataclass
class Report:
    """What happened to the records, for the run log and the preview. Holds no personal data."""
    submissions: int = 0
    units: int = 0
    filtered_out: int = 0
    undated: int = 0
    qualifying: int = 0
    missing_identity: int = 0
    duplicates: int = 0                 # qualifying units not counted again in their window
    fallback_identity: int = 0          # identified by a key other than the first: weaker matches
    attribute_conflicts: int = 0        # identities whose person attribute differs between records
    unmapped_values: Counter = field(default_factory=Counter)  # dimension -> answers outside values/bands
    unknown_countries: int = 0
    rows: int = 0
    warnings: list[str] = field(default_factory=list)

    def summary(self) -> str:
        parts = [f"{self.submissions} submissions", f"{self.units} units", f"{self.filtered_out} filtered out",
                 f"{self.undated} undated", f"{self.qualifying} qualifying"]
        for label, value in (("missing identity", self.missing_identity), ("duplicates", self.duplicates),
                             ("fallback-key matches", self.fallback_identity),
                             ("attribute conflicts", self.attribute_conflicts),
                             ("unmapped answers", sum(self.unmapped_values.values())),
                             ("unrecognised countries", self.unknown_countries)):
            if value:
                parts.append(f"{value} {label}")
        return ", ".join(parts + [f"{self.rows} rows"])


@dataclass
class Source:
    """One ProjectKpi's mapping and the submissions of its form."""
    mapping: Mapping
    submissions: list[dict[str, Any]]
    dataset_id: Any = None
    project_kpi_id: Any = None
    default_country: str | None = None  # the project's only country, for a form that doesn't ask it


# ---------------------------------------------------------------- reading submissions


class Row:
    """A unit's answers (its own and its parents'), looked up by full path. A bare question name is
    accepted only when it names exactly one answer."""

    def __init__(self, answers: dict[str, Any]):
        self.answers = answers

    def get(self, path: str | None) -> Any:
        if not path:
            return None
        if path in self.answers:
            value = self.answers[path]
        elif "/" in path:
            return None
        else:
            matches = [k for k in self.answers if k.rsplit("/", 1)[-1] == path]
            if not matches:
                return None
            if len(matches) > 1:
                raise MappingError(f"question {path!r} is ambiguous ({', '.join(sorted(matches))}): "
                                   "use its full path")
            value = self.answers[matches[0]]
        return None if value == "" else value


@dataclass
class Unit:
    row: Row
    containers: tuple[dict[str, Any], ...]  # the submission and the repeat entries around (and including) the unit
    index: str = ""                          # position in the (nested) repeat, "" for the submission itself


def _entries(obj: dict[str, Any], path: str, answers: dict[str, Any], containers: tuple,
             index: str = "") -> Iterator[Unit]:
    for key, value in obj.items():
        if not _is_repeat(value) or (key != path and not path.startswith(key + "/")):
            continue
        for i, entry in enumerate(value):
            merged = {**answers, **_scalars(entry)}
            position = f"{index}.{i}" if index else str(i)
            if key == path:
                yield Unit(Row(merged), (*containers, entry), position)
            else:
                yield from _entries(entry, path, merged, (*containers, entry), position)


def units(submission: dict[str, Any], unit_path: str | None) -> list[Unit]:
    top = _scalars(submission)
    if unit_path is None:
        return [Unit(Row(top), (submission,))]
    return list(_entries(submission, unit_path, top, (submission,)))


def repeat_paths(submissions: list[dict[str, Any]]) -> set[str]:
    found: set[str] = set()

    def walk(obj: dict[str, Any]) -> None:
        for key, value in obj.items():
            if _is_repeat(value) and not key.startswith("_"):
                found.add(key)
                for entry in value:
                    walk(entry)

    for submission in submissions:
        walk(submission)
    return found


# ---------------------------------------------------------------- conditions


def _number(value: Any) -> float | None:
    try:
        number = float(str(value).strip())
    except (TypeError, ValueError):
        return None
    return None if number != number or number in (float("inf"), float("-inf")) else number


def _comparable(answer: Any, wanted: Any) -> tuple[Any, Any] | None:
    """Numbers compared as numbers, ISO dates as text."""
    a, b = _number(answer), _number(wanted)
    if a is not None and b is not None:
        return a, b
    a_text, b_text = str(answer).strip(), str(wanted).strip()
    if re.match(r"\d{4}-\d{2}-\d{2}", a_text) and re.match(r"\d{4}-\d{2}-\d{2}", b_text):
        return a_text[:10], b_text[:10]
    return None


def _same(answer: Any, wanted: Any) -> bool:
    return str(answer).strip().casefold() == str(wanted).strip().casefold()


def _test(answer: Any, op: str, wanted: Any) -> bool:
    if op == "blank":
        return answer is None
    if op == "filled":
        return answer is not None
    if answer is None:
        return op == "ne"
    if op == "eq":
        return _same(answer, wanted)
    if op == "ne":
        return not _same(answer, wanted)
    if op == "in":
        return any(_same(answer, w) for w in wanted)
    if op == "contains":  # a select_multiple answer is space separated codes
        return str(wanted).strip().casefold() in str(answer).casefold().split()
    if op == "between":
        return _test(answer, "gte", wanted[0]) and _test(answer, "lte", wanted[1])
    pair = _comparable(answer, wanted)
    if pair is None:
        return False
    a, b = pair
    return {"gt": a > b, "gte": a >= b, "lt": a < b, "lte": a <= b}[op]


def matches(unit: Unit, group: dict[str, Any] | None) -> bool:
    if not group:
        return True
    mode, conditions = next(iter(group.items()))
    results = (_condition(unit, c) for c in conditions)
    return all(results) if mode == "all" else any(results)


def _condition(unit: Unit, condition: dict[str, Any]) -> bool:
    if "all" in condition or "any" in condition:
        return matches(unit, condition)
    if "repeat" in condition:
        path = condition["repeat"]
        for depth, container in enumerate(unit.containers):
            outer: dict[str, Any] = {}
            for c in unit.containers[:depth + 1]:
                outer.update(_scalars(c))
            if any(matches(entry, condition["where"]) for entry in _entries(container, path, outer, (container,))):
                return True
        return False
    return _test(unit.row.get(condition["field"]), condition["op"], condition.get("value"))


# ---------------------------------------------------------------- identity


def _digits(value: str) -> str:
    return re.sub(r"\D", "", value)


def clean_phone(value: str, dial: str | None) -> str:
    """One form for one number: country code + national number when the country is known
    ("0803 123 4567", "+234 803 123 4567" and "00234..." in Nigeria are the same)."""
    text = str(value).strip()
    digits = _digits(text)
    if not digits:
        return ""
    international = text.startswith("+") or digits.startswith("00")
    if digits.startswith("00"):
        digits = digits[2:]
    if dial:
        if digits.startswith(dial) and (international or len(digits) > 10):
            national = digits[len(dial):].lstrip("0")
        elif international:
            return digits                       # another country's number
        else:
            national = digits.lstrip("0")
        return dial + national if national else ""
    return digits if international else digits.lstrip("0")


def _looks_like_phone(value: str) -> bool:
    return bool(re.fullmatch(r"\+?[\d\s\-().]+", value.strip())) and len(_digits(value)) >= 9


def clean(value: Any, how: str, dial: str | None) -> str:
    text = str(value).strip()
    if how == "phone":
        return clean_phone(text, dial)
    if how == "id_or_phone":
        if _looks_like_phone(text):
            return "tel:" + clean_phone(text, dial)
        return "id:" + re.sub(r"\s+", "", fold(text))
    if how == "code":
        return re.sub(r"\s+", "", fold(text))
    return fold(re.sub(r"[^\w\s'’]", " ", text))


def identity_of(row: Row, keys: tuple[tuple[IdentityField, ...], ...],
                dial: str | None) -> tuple[tuple, int] | None:
    """(the identity, which key gave it): the first key whose fields are all filled."""
    for priority, key in enumerate(keys):
        parts = []
        for f in key:
            answer = row.get(f.field)
            cleaned = "" if answer is None else clean(answer, f.clean, dial)
            if cleaned in ("", "id:", "tel:"):
                break
            parts.append(cleaned)
        else:
            # keys with the same cleaners compare with each other (same kind of identifier)
            return (tuple(f.clean for f in key), *parts), priority
    return None


def identity_hash(identity: tuple, secret: str | None) -> str | None:
    """A keyed hash to recognise an identity later; without a secret nothing is stored."""
    if not secret:
        return None
    return hmac.new(secret.encode(), json.dumps(identity, ensure_ascii=False).encode(), hashlib.sha256).hexdigest()


# ---------------------------------------------------------------- records


def _dimension_values(dim: Dimension, row: Row, report: Report) -> list[str]:
    answer = next((a for a in (row.get(f) for f in dim.fields) if a is not None), None)
    if answer is None:
        return []
    parts = str(answer).split() if dim.multiple == "split" else [str(answer).strip()]
    values = []
    for part in parts:
        if dim.bands:
            number = _number(part)
            label = None if number is None else next(
                (label for low, high, label in dim.bands if low <= number <= high), None)
            if label is None:
                report.unmapped_values[dim.name] += 1
                continue
        elif dim.values:
            label = dim.values.get(part)
            if label is None:
                report.unmapped_values[dim.name] += 1
                label = part
        else:
            label = part
        if label not in values:
            values.append(label)
    return values


def _submission_id(submission: dict[str, Any], position: int) -> str:
    for key in ("_id", "_uuid", "meta/instanceID"):
        if submission.get(key) not in (None, ""):
            return str(submission[key])
    return f"#{position}"


def relabel(labels: dict[str, str] | None, text: str) -> str:
    """The name for a stored code (exact, else ignoring case); the text itself when there is none."""
    if not labels:
        return text
    if text in labels:
        return labels[text]
    folded = {k.casefold(): v for k, v in labels.items()}
    return folded.get(text.casefold(), text)


def _geography(mapping: Mapping, row: Row, report: Report,
               fallback_country: str | None = None) -> tuple[dict[str, str | None], str | None]:
    """Admin areas of a unit: the answers, with the form's labels for their codes. The country, when the form
    has no country question (or it is unanswered), is the mapping's defaultCountry, else the project's own."""
    labels = mapping.geography_labels
    raw = row.get(mapping.country_field)
    answer = None if raw is None else relabel(labels.get("country"), str(raw).strip())
    if answer is None:
        answer = mapping.default_country or fallback_country
    country = find_country(answer)
    if raw is not None and country is None:
        report.unknown_countries += 1
    region = row.get(mapping.region_field)
    admin1 = row.get(mapping.admin1_field)
    return ({"admin0_en": country.name if country else answer,
             "region": relabel(labels.get("region"), str(region).strip()) if region is not None
             else (country.region if country else None),
             "admin1_en": None if admin1 is None else relabel(labels.get("admin1"), " ".join(str(admin1).split()))},
            country.dial if country else None)


def build_records(source: Source, report: Report) -> list[dict[str, Any]]:
    """The qualifying units of one source (undated ones included; _date_records drops them)."""
    mapping = source.mapping
    repeats = repeat_paths(source.submissions)
    _check_paths(mapping, repeats)
    records: list[dict[str, Any]] = []
    for position, submission in enumerate(source.submissions):
        report.submissions += 1
        submission_id = _submission_id(submission, position)
        for unit in units(submission, mapping.unit_path):
            report.units += 1
            if not matches(unit, mapping.filters):
                report.filtered_out += 1
                continue
            row = unit.row
            geography, dial = _geography(mapping, row, report, source.default_country)
            record = {
                **geography,
                "date": row.get(mapping.date_field),
                "value": row.get(mapping.value_field),
                "weight": row.get(mapping.weight_field),
                "denominator": row.get(mapping.denominator_field),
                "dims": {d.name: _dimension_values(d, row, report) for d in mapping.dimensions},
                "submission": submission_id, "index": unit.index,
                "dataset_id": source.dataset_id, "project_kpi_id": source.project_kpi_id,
                "identity": None, "priority": 0,
            }
            if mapping.measure == "distinct_count":
                found = identity_of(row, mapping.identity, dial)
                if found:
                    record["identity"], record["priority"] = found
            records.append(record)
    return records


def _check_paths(mapping: Mapping, repeats: set[str]) -> None:
    """A field may come from the unit or its parents, never from another repeat."""
    if not repeats:
        return
    used = [mapping.date_field, mapping.value_field, mapping.weight_field, mapping.denominator_field,
            mapping.country_field, mapping.admin1_field, mapping.region_field,
            *(f for d in mapping.dimensions for f in d.fields), *(f.field for key in mapping.identity for f in key)]
    unit = mapping.unit_path or ""
    for path in filter(None, used):
        for repeat in repeats:
            if path.startswith(repeat + "/") and not (unit == repeat or unit.startswith(repeat + "/")):
                raise MappingError(f"{path!r} is inside the repeat {repeat!r}, which the counted unit is not part of")


def _date_records(records: list[dict[str, Any]], mapping: Mapping, report: Report) -> list[dict[str, Any]]:
    if not records:
        return []
    dates = pd.to_datetime(pd.Series([r["date"] for r in records], dtype=object), errors="coerce", utc=True,
                           format="mixed")
    dated = []
    for record, when in zip(records, dates):
        if pd.isna(when):
            report.undated += 1
            continue
        quarter = f"Q{(when.month - 1) // 3 + 1}"
        record.update(when=when, year=int(when.year), quarter=quarter,
                      period_year=int(when.year), period_quarter=None if mapping.grain == "year" else quarter,
                      period_month=int(when.month) if mapping.grain == "month" else None)
        dated.append(record)
    return dated


def _check_present(records: list[dict[str, Any]], mapping: Mapping) -> None:
    """A mapped date or value nobody has answered usually means the form changed: fail, rather than
    publish nothing and clear the earlier results."""
    if not records:
        return
    if all(r["date"] is None for r in records):
        raise MappingError(f"no record has the date question {mapping.date_field!r}: has the form changed?")
    if mapping.value_field and all(r["value"] is None for r in records):
        raise MappingError(f"no record has the value question {mapping.value_field!r}: has the form changed?")


# ---------------------------------------------------------------- deduplicate


def _window(record: dict[str, Any], scope: str) -> tuple:
    if scope == "submission":
        return record["dataset_id"], record["submission"]
    if scope == "quarter":
        return record["year"], record["quarter"]
    if scope == "year":
        return (record["year"],)
    return ()


def _order(record: dict[str, Any]) -> tuple:
    number = _number(record["submission"])
    index = tuple(int(i) for i in record["index"].split(".")) if record["index"] else ()
    return record["when"], number if number is not None else 0, str(record["submission"]), index


def _identify(records: list[dict[str, Any]], mapping: Mapping, report: Report) -> list[dict[str, Any]]:
    """Drops or keeps the unidentified per onMissing, and gives each identity's records its person
    attributes (the first filled answer in the window)."""
    kept = []
    for number, record in enumerate(records):
        if record["identity"] is None:
            report.missing_identity += 1
            if mapping.on_missing == "exclude":
                continue
            if mapping.on_missing == "count_each":
                record["identity"] = ("unidentified", number)
        elif record["priority"] > 0:
            report.fallback_identity += 1
        kept.append(record)
    if mapping.on_missing == "fail" and report.missing_identity:
        raise MappingError(f"{report.missing_identity} records have no identity (onMissing is 'fail')")
    kept.sort(key=_order)
    people: dict[tuple, list[dict[str, Any]]] = defaultdict(list)
    for record in kept:
        people[(_window(record, mapping.scope), record["identity"])].append(record)
    person_dims = [d.name for d in mapping.dimensions if d.type == "person"]
    for group in people.values():
        for name in person_dims:
            answers = [tuple(r["dims"][name]) for r in group if r["dims"][name]]
            if len(set(answers)) > 1:
                report.attribute_conflicts += 1
            if answers:
                for record in group:
                    record["dims"][name] = list(answers[0])
    report.duplicates += len(kept) - len(people)
    return kept


# ---------------------------------------------------------------- calculate


def _values_of(record: dict[str, Any], dim: Dimension) -> list[str]:
    values = record["dims"][dim.name]
    if values:
        return values
    return [UNKNOWN] if dim.missing == "unknown" else []


def _expand(records: list[dict[str, Any]], combo: tuple[str, ...],
            mapping: Mapping) -> Iterator[tuple[dict[str, str], dict[str, Any]]]:
    """(disaggregate, record) pairs; a record with several values of a dimension appears under each."""
    dims = {d.name: d for d in mapping.dimensions}
    for record in records:
        for values in product(*(_values_of(record, dims[name]) for name in combo)):
            yield dict(zip(combo, values)), record


def _winners(pairs: list[tuple[dict[str, str], dict[str, Any]]],
             mapping: Mapping) -> list[tuple[dict[str, str], dict[str, Any]]]:
    """Distinct counting: the first record of each identity in its window (and, per record attribute
    in the breakdown, per value of it). Records are already in time order."""
    record_dims = {d.name for d in mapping.dimensions if d.type == "record"}
    seen, first = set(), []
    for disaggregate, record in pairs:
        key = (_window(record, mapping.scope), record["identity"],
               tuple(sorted((k, v) for k, v in disaggregate.items() if k in record_dims)),
               # several values of a multiple-choice person attribute: the person counts under each
               tuple(sorted((k, v) for k, v in disaggregate.items() if k not in record_dims)))
        if key not in seen:
            seen.add(key)
            first.append((disaggregate, record))
    return first


def _numbers(records: list[dict[str, Any]], name: str, mapping: Mapping) -> list[float | None]:
    out = []
    for record in records:
        answer = record[name]
        excluded = answer is None or str(answer).strip() in mapping.excluded_values
        out.append(None if excluded else _number(answer))
    return out


def calculate(records: list[dict[str, Any]], mapping: Mapping) -> tuple[float | None, float | None, float | None,
                                                                          list[dict[str, Any]]]:
    """(value, numerator, denominator, the records used). Numerator and denominator are kept for
    averages and ratios, so dashboards can combine rows by adding them."""
    kind = mapping.measure
    if kind in ("count", "distinct_count"):
        return float(len(records)), None, None, records
    if kind == "percentage":
        used = [r for r in records if r["value"] is not None
                and str(r["value"]).strip() not in mapping.excluded_values]
        if not used:
            return None, None, None, []
        yes = sum(str(r["value"]).strip().lower() in mapping.positive_values for r in used)
        return 100.0 * yes / len(used), float(yes), float(len(used)), used
    values = _numbers(records, "value", mapping)
    if kind in ("sum", "average"):
        used = [(r, v) for r, v in zip(records, values) if v is not None]
        if not used:
            return None, None, None, []
        total = sum(v for _, v in used)
        if kind == "sum":
            return total, None, None, [r for r, _ in used]
        return total / len(used), total, float(len(used)), [r for r, _ in used]
    if kind == "latest":
        used = [(r, v) for r, v in zip(records, values) if v is not None]
        if not used:
            return None, None, None, []
        record, value = max(used, key=lambda pair: _order(pair[0]))
        return value, None, None, [record]
    other = _numbers(records, "weight" if kind == "weighted_average" else "denominator", mapping)
    used = [(r, v, o) for r, v, o in zip(records, values, other) if v is not None and o is not None]
    if not used:
        return None, None, None, []
    numerator = sum(v * o for _, v, o in used) if kind == "weighted_average" else sum(v for _, v, _ in used)
    denominator = sum(o for _, _, o in used)
    if not denominator:
        return None, None, None, []
    return numerator / denominator, numerator, denominator, [r for r, _, _ in used]


def run(sources: list[Source], secret: str | None = None) -> tuple[pd.DataFrame, Report]:
    """The outcome rows of one indicator, from all its sources together."""
    if not sources:
        raise MappingError("no source")
    mapping = sources[0].mapping
    if len({s.mapping.signature() for s in sources}) > 1:
        raise MappingError("the indicator's sources differ in measure, identity rules, scope, reporting period or "
                           "disaggregations, so they cannot be combined")
    report = Report()
    records: list[dict[str, Any]] = []
    for source in sources:
        built = build_records(source, report)
        _check_present(built, source.mapping)
        records.extend(_date_records(built, source.mapping, report))
    if mapping.measure == "distinct_count":
        records = _identify(records, mapping, report)
    else:
        records.sort(key=_order)
    report.qualifying = len(records)

    rows = []
    for combo in ((), *mapping.combinations):
        pairs = list(_expand(records, combo, mapping))
        if mapping.measure == "distinct_count":
            pairs = _winners(pairs, mapping)
        groups: dict[tuple, list[dict[str, Any]]] = defaultdict(list)
        for disaggregate, record in pairs:
            groups[(*(record[k] for k in KEY_COLUMNS), tuple(sorted(disaggregate.items())))].append(record)
        for key, members in sorted(groups.items(), key=lambda item: str(item[0])):
            value, numerator, denominator, used = calculate(members, mapping)
            if value is None:
                continue
            rows.append({
                **dict(zip(KEY_COLUMNS, key[:-1])), "disaggregate": dict(key[-1]), "value": value,
                "numerator": numerator, "denominator": denominator,
                "lineage": [{"d": None if r["dataset_id"] is None else str(r["dataset_id"]),
                             "k": None if r["project_kpi_id"] is None else str(r["project_kpi_id"]),
                             "s": r["submission"], "i": r["index"],
                             "h": None if r["identity"] is None else identity_hash(r["identity"], secret)}
                            for r in used],
            })
    for source in sources:
        _filter_warnings(source, report)
    report.rows = len(rows)
    frame = pd.DataFrame(rows, columns=list(COLUMNS))
    frame["period_month"] = frame["period_month"].astype("Int64")
    return frame, report


def _filter_warnings(source: Source, report: Report) -> None:
    names: set[str] = set()

    def collect(group: dict[str, Any] | None) -> None:
        for condition in next(iter(group.values())) if group else []:
            if "field" in condition and condition["op"] != "blank":
                names.add(condition["field"])
            elif "all" in condition or "any" in condition:
                collect(condition)

    collect(source.mapping.filters)
    rows = [u.row for s in source.submissions for u in units(s, source.mapping.unit_path)]
    for name in sorted(names):
        if rows and all(row.get(name) is None for row in rows):
            report.warnings.append(f"no record answers the filter question {name!r}")


def selects(submission: dict[str, Any], mapping: Mapping) -> bool:
    """Whether the submission has a unit the indicator counts (for the map's KPI)."""
    return any(matches(unit, mapping.filters) for unit in units(submission, mapping.unit_path))
