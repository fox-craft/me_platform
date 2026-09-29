"""
repeats.py — unpack Kobo repeat groups into kobo.repeat (deliverable 4:
"no data loss for nested/repeat-group structures").

Kobo's JSON API returns a repeat group as a list of dicts under the group's
path key (e.g. "participants": [{"participants/name": ..}, ..]); nested
repeats are lists inside those dicts. Each instance becomes one kobo.repeat
row keyed by (asset_uid, sub_id, repeat_path, parent_index, repeat_index).
The raw submission keeps the full JSON; this table exists so the count of
repeat instances is queryable and testable.
"""
from __future__ import annotations

import json
from typing import Any

UPSERT = """
INSERT INTO kobo.repeat (asset_uid, sub_id, repeat_path, parent_index, repeat_index, data)
VALUES (%s, %s, %s, %s, %s, %s)
ON CONFLICT (asset_uid, sub_id, repeat_path, parent_index, repeat_index) DO UPDATE SET data = EXCLUDED.data
"""


def iter_repeats(obj: dict[str, Any], prefix: str = "", parent_index: int = -1):
    """Yield (repeat_path, parent_index, repeat_index, instance) for every
    repeat instance at any depth."""
    for key, value in obj.items():
        if isinstance(value, list) and value and all(isinstance(v, dict) for v in value):
            path = key if not prefix else f"{prefix}/{key.split('/')[-1]}" if key.startswith(prefix) else f"{prefix}/{key}"
            for i, inst in enumerate(value):
                yield path, parent_index, i, inst
                yield from iter_repeats(inst, path, i)


def count_repeats(sub: dict[str, Any]) -> int:
    return sum(1 for _ in iter_repeats(sub))


def unpack_repeats(cur, asset_uid: str, sub_id: int, sub: dict[str, Any]) -> int:
    """Write every repeat instance of one submission. Returns rows written."""
    n = 0
    for path, parent_index, idx, inst in iter_repeats(sub):
        cur.execute(UPSERT, (asset_uid, sub_id, path, parent_index, idx, json.dumps(inst)))
        n += 1
    return n
