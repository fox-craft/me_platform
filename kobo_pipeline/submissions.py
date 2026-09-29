"""Reading Kobo submission JSON.

Kobo returns groups as "/"-joined keys ("adm/adm_adm1") and repeat groups as a
list of dicts under the group's path, each instance keyed by full paths
("training/trainees": [{"training/trainees/sex": "female"}, ...]).
"""
from __future__ import annotations

from collections import defaultdict
from typing import Any, Iterator


def _is_repeat(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(v, dict) for v in value) and len(value) > 0


def _name(path: str) -> str:
    return path.rsplit("/", 1)[-1]


def _scalars(obj: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in obj.items() if not _is_repeat(v)}


def _block_instances(obj: dict[str, Any], block: str, context: dict[str, Any]) -> Iterator[dict[str, Any]]:
    """Instances of the repeat group named `block` at any depth, each merged over the
    scalar fields of its enclosing submission/instances."""
    for key, value in obj.items():
        if not _is_repeat(value):
            continue
        for inst in value:
            merged = {**context, **_scalars(inst)}
            if _name(key) == block:
                yield merged
            else:
                yield from _block_instances(inst, block, merged)


def block_rows(submission: dict[str, Any], block: str) -> list[dict[str, Any]]:
    """The rows one submission contributes to a ProjectKpi's block.

    - repeat block: one row per instance (with the submission's own fields inherited)
    - plain group: one row when any of the block's questions was answered, else none
      (Kobo omits unanswered questions, so a skipped block has no keys under it)
    """
    top = _scalars(submission)
    instances = list(_block_instances(submission, block, top))
    if instances:
        return instances
    if any(block in path.split("/")[:-1] for path in top):
        return [top]
    return []


class RowReader:
    """Looks up question keys in a flattened row by full path or by bare question name."""

    def __init__(self, row: dict[str, Any], block: str):
        self.row = row
        self.block = block
        self.by_name: dict[str, list[str]] = defaultdict(list)
        for path in row:
            self.by_name[_name(path)].append(path)

    def get(self, key: str | None) -> Any:
        if not key:
            return None
        if key in self.row:
            return self.row[key]
        paths = self.by_name.get(_name(key), [])
        if not paths:
            return None
        in_block = [p for p in paths if self.block in p.split("/")[:-1]]
        return self.row[(in_block or paths)[0]]
