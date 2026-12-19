"""The versioned mapping document of a ProjectKpi (project_kpi.mapping): what is counted, how, and
how it is broken down. A ProjectKpi without one is extracted the old way (extract.py).

{
  "schemaVersion": 2,
  "unit": {"level": "submission"} | {"level": "repeat", "path": "evt/evt_participants"},
  "filters": {"all": [condition, ...]} | {"any": [...]},          groups nest
      condition: {"field": path, "op": op, "value": v}
                 {"repeat": path, "where": group}                  some entry of that repeat matches
      op: eq ne in contains gt gte lt lte between blank filled
  "measure": {"type": count | distinct_count | sum | average | weighted_average | percentage | ratio | latest,
              "field": path, "weightField": path, "denominatorField": path,
              "positiveValues": [...], "excludeValues": [...],
              distinct_count only:
              "scope": submission | quarter | year | project,
              "identity": [{"fields": [{"field": path, "clean": text|code|phone|id_or_phone}]}, ...],
              "onMissing": exclude | count_each | fail},
  "period": {"date": path (default _submission_time), "grain": year | quarter | month},
  "geography": {"country": path, "admin1": path, "region": path,
                "labels": {"country": {code: name}, "admin1": {code: name}, "region": {code: name}},
                "defaultCountry": "Nigeria"},       the country when the form has no country question
  "dimensions": [{"name": "sex", "field": path | "fields": [path, ...], "type": person | record,
                  "values": {code: label}, "bands": [{"min": 15, "max": 24, "label": "15-24"}],
                  "missing": unknown | omit, "multiple": split | single}],
  "combinations": [["sex"], ["sex", "age_band"]]                  default: each dimension alone
}

The backend validates the same rules when the indicator is saved (MappingValidator.java).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

SCHEMA_VERSION = 2
MEASURES = ("count", "distinct_count", "sum", "average", "weighted_average", "percentage", "ratio", "latest")
# these read a number or answer from each unit, so at repeat level it must be the entry's own, not a repeated parent value
OWN_VALUE_MEASURES = ("sum", "average", "weighted_average", "percentage", "ratio")
SCOPES = ("submission", "quarter", "year", "project")
OPERATORS = ("eq", "ne", "in", "contains", "gt", "gte", "lt", "lte", "between", "blank", "filled")
CLEANERS = ("text", "code", "phone", "id_or_phone")
ON_MISSING = ("exclude", "count_each", "fail")
GRAINS = ("year", "quarter", "month")
DEFAULT_EXCLUDED = ("-97", "-98", "-99")  # the vocabulary's not applicable / refused / don't know
DEFAULT_POSITIVE = ("yes", "true", "1", "y")
MAX_DIMENSIONS = 8
MAX_COMBINATIONS = 20


class MappingError(ValueError):
    pass


@dataclass(frozen=True)
class IdentityField:
    field: str
    clean: str = "text"


@dataclass(frozen=True)
class Dimension:
    name: str
    fields: tuple[str, ...]
    type: str = "person"
    values: dict[str, str] = field(default_factory=dict)
    bands: tuple[tuple[float, float, str], ...] = ()
    missing: str = "unknown"
    multiple: str = "single"


@dataclass(frozen=True)
class Mapping:
    unit_path: str | None  # None: the whole submission is the unit
    measure: str
    filters: dict[str, Any] | None = None
    value_field: str | None = None
    weight_field: str | None = None
    denominator_field: str | None = None
    positive_values: tuple[str, ...] = DEFAULT_POSITIVE
    excluded_values: tuple[str, ...] = DEFAULT_EXCLUDED
    scope: str | None = None
    identity: tuple[tuple[IdentityField, ...], ...] = ()
    on_missing: str = "exclude"
    date_field: str = "_submission_time"
    grain: str = "quarter"
    country_field: str | None = None
    admin1_field: str | None = None
    region_field: str | None = None
    geography_labels: dict[str, dict[str, str]] = field(default_factory=dict)  # level -> {stored code: name}
    default_country: str | None = None
    dimensions: tuple[Dimension, ...] = ()
    combinations: tuple[tuple[str, ...], ...] = ()

    def signature(self) -> tuple:
        """What two sources of one indicator must share to be pooled (question paths may differ)."""
        return (self.measure, self.scope, self.on_missing if self.measure == "distinct_count" else None,
                tuple(tuple(f.clean for f in key) for key in self.identity), self.grain,
                tuple(sorted((d.name, d.type, d.multiple, d.missing) for d in self.dimensions)),
                tuple(sorted(tuple(sorted(c)) for c in self.combinations)),
                self.country_field is not None, self.admin1_field is not None)


def _require(condition: Any, message: str) -> None:
    if not condition:
        raise MappingError(message)


def _text(value: Any, where: str) -> str:
    _require(isinstance(value, str) and value.strip(), f"{where} is required")
    return value.strip()


def _optional(value: Any, where: str) -> str | None:
    return None if value in (None, "") else _text(value, where)


def _one_of(value: Any, allowed: tuple[str, ...], where: str) -> str:
    _require(value in allowed, f"{where} must be one of {', '.join(allowed)}, got {value!r}")
    return value


def _check_filters(group: Any, depth: int = 0) -> None:
    _require(depth < 4, "filters are nested too deeply")
    _require(isinstance(group, dict) and len(group) == 1 and next(iter(group)) in ("all", "any"),
             'a filter group is {"all": [...]} or {"any": [...]}')
    conditions = next(iter(group.values()))
    _require(isinstance(conditions, list), "a filter group holds a list")
    for condition in conditions:
        _require(isinstance(condition, dict), "a filter condition is an object")
        if "all" in condition or "any" in condition:
            _check_filters(condition, depth + 1)
        elif "repeat" in condition:
            _text(condition.get("repeat"), "a condition's repeat")
            _check_filters(condition.get("where"), depth + 1)
        else:
            _text(condition.get("field"), "a condition's field")
            op = _one_of(condition.get("op"), OPERATORS, "a condition's op")
            value = condition.get("value")
            if op in ("in",):
                _require(isinstance(value, list) and value, "'in' needs a list of values")
            elif op == "between":
                _require(isinstance(value, list) and len(value) == 2, "'between' needs [from, to]")
            elif op not in ("blank", "filled"):
                _require(value not in (None, "") and not isinstance(value, (list, dict)), f"'{op}' needs a value")


def _own_value(path: str | None, unit_path: str | None, what: str) -> None:
    """At repeat level a full path outside the repeat is a parent (or foreign) value: it would be counted
    once per entry (a training's attendance once per participant)."""
    if path and unit_path and "/" in path:
        _require(path.startswith(unit_path + "/"),
                 f"{what} {path!r} is not inside the repeat {unit_path!r}: it would be repeated for every entry. "
                 "Count the whole submission instead.")


def check_latest(spec: Mapping, kpi_method: str | None) -> None:
    """A "latest value" KPI shows its latest period only. A distinct count puts each identity in the
    period it was first seen, so unless a period is a whole window the latest one holds just the
    newcomers."""
    if kpi_method == "LATEST" and spec.measure == "distinct_count":
        _require(spec.scope in ("quarter", "year") and spec.grain == spec.scope,
                 "this KPI shows its latest period only: count distinct per quarter with quarterly periods, "
                 "or per year with yearly periods")


def parse(raw: Any) -> Mapping:
    _require(isinstance(raw, dict), "the mapping must be an object")
    _require(raw.get("schemaVersion") == SCHEMA_VERSION, f"schemaVersion must be {SCHEMA_VERSION}")
    unit = raw.get("unit") or {}
    level = _one_of(unit.get("level"), ("submission", "repeat"), "unit.level")
    unit_path = _text(unit.get("path"), "unit.path (the repeat)") if level == "repeat" else None

    filters = raw.get("filters") or None
    if filters is not None:
        _check_filters(filters)

    measure = raw.get("measure") or {}
    kind = _one_of(measure.get("type"), MEASURES, "measure.type")
    value_field = _optional(measure.get("field"), "measure.field")
    weight_field = _optional(measure.get("weightField"), "measure.weightField")
    denominator_field = _optional(measure.get("denominatorField"), "measure.denominatorField")
    if kind in ("count", "distinct_count"):
        _require(value_field is None, f"{kind} takes no value field")
    else:
        _require(value_field, f"{kind} needs measure.field")
    _require(kind != "ratio" or denominator_field, "ratio needs measure.denominatorField")
    _require(kind != "weighted_average" or weight_field, "weighted_average needs measure.weightField")
    if kind in OWN_VALUE_MEASURES:
        for path, what in ((value_field, "the value"), (weight_field, "the weight"),
                           (denominator_field, "the denominator")):
            _own_value(path, unit_path, what)

    scope, identity, on_missing = None, (), "exclude"
    if kind == "distinct_count":
        scope = _one_of(measure.get("scope"), SCOPES, "measure.scope (what 'distinct' covers)")
        keys = measure.get("identity")
        _require(isinstance(keys, list) and keys, "distinct_count needs measure.identity")
        parsed = []
        for key in keys:
            fields = key.get("fields") if isinstance(key, dict) else None
            _require(isinstance(fields, list) and fields, "each identity key lists its fields")
            parsed.append(tuple(
                IdentityField(_text(f.get("field"), "an identity field"),
                              _one_of(f.get("clean", "text"), CLEANERS, "an identity field's clean")) for f in fields))
        identity = tuple(parsed)
        on_missing = _one_of(measure.get("onMissing", "exclude"), ON_MISSING, "measure.onMissing")

    period = raw.get("period") or {}
    geography = raw.get("geography") or {}
    labels = geography.get("labels") or {}
    _require(isinstance(labels, dict), "geography.labels is an object")
    geography_labels: dict[str, dict[str, str]] = {}
    for level, by_code in labels.items():
        _require(level in ("country", "admin1", "region"), f"geography.labels: {level!r} is not country, admin1 or region")
        _require(isinstance(by_code, dict), f"geography.labels.{level} is an object of code: name")
        if by_code:
            geography_labels[level] = {str(k): str(v) for k, v in by_code.items()}

    dimensions = []
    for spec in raw.get("dimensions") or []:
        name = _text(spec.get("name"), "a dimension's name")
        _require(name.replace("_", "").isalnum() and name == name.lower(),
                 f"dimension name {name!r}: use lower case letters, digits and _")
        fields = spec.get("fields") or ([spec["field"]] if spec.get("field") else [])
        _require(isinstance(fields, list) and fields, f"dimension {name} needs a field")
        bands = []
        for band in spec.get("bands") or []:
            try:
                low, high = float(band["min"]), float(band["max"])
            except (KeyError, TypeError, ValueError):
                raise MappingError(f"dimension {name}: each band needs a numeric min and max") from None
            _require(low <= high, f"dimension {name}: a band's min is above its max")
            bands.append((low, high, _text(band.get("label"), "a band's label")))
        values = spec.get("values") or {}
        _require(isinstance(values, dict), f"dimension {name}: values is an object")
        dimensions.append(Dimension(
            name=name, fields=tuple(_text(f, f"dimension {name}'s field") for f in fields),
            type=_one_of(spec.get("type", "person"), ("person", "record"), f"dimension {name}'s type"),
            values={str(k): str(v) for k, v in values.items()}, bands=tuple(bands),
            missing=_one_of(spec.get("missing", "unknown"), ("unknown", "omit"), f"dimension {name}'s missing"),
            multiple=_one_of(spec.get("multiple", "single"), ("single", "split"), f"dimension {name}'s multiple")))
    names = [d.name for d in dimensions]
    _require(len(set(names)) == len(names), "dimension names must be unique")
    _require(len(names) <= MAX_DIMENSIONS, f"at most {MAX_DIMENSIONS} dimensions")

    combinations = raw.get("combinations")
    if combinations is None:
        combinations = [[n] for n in names]
    seen, combos = set(), []
    for combo in combinations:
        _require(isinstance(combo, list) and combo and all(c in names for c in combo) and len(set(combo)) == len(combo),
                 f"combination {combo!r} must list different, defined dimensions")
        key = tuple(sorted(combo))
        if key not in seen:
            seen.add(key)
            combos.append(tuple(combo))
    _require(len(combos) <= MAX_COMBINATIONS, f"at most {MAX_COMBINATIONS} combinations")

    return Mapping(
        unit_path=unit_path, measure=kind, filters=filters, value_field=value_field, weight_field=weight_field,
        denominator_field=denominator_field,
        positive_values=tuple(str(v).strip().lower() for v in measure.get("positiveValues") or DEFAULT_POSITIVE),
        excluded_values=tuple(str(v).strip() for v in measure.get("excludeValues", DEFAULT_EXCLUDED)),
        scope=scope, identity=identity, on_missing=on_missing,
        date_field=_optional(period.get("date"), "period.date") or "_submission_time",
        grain=_one_of(period.get("grain", "quarter"), GRAINS, "period.grain"),
        country_field=_optional(geography.get("country"), "geography.country"),
        admin1_field=_optional(geography.get("admin1"), "geography.admin1"),
        region_field=_optional(geography.get("region"), "geography.region"),
        geography_labels=geography_labels,
        default_country=_optional(geography.get("defaultCountry"), "geography.defaultCountry"),
        dimensions=tuple(dimensions), combinations=tuple(combos))
