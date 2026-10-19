#!/usr/bin/env python3
"""Synthetic submissions and targets: python scripts/synth_data_log.py [--project CODE] [--dry-run] ...
Runs `python -m kobo_pipeline synth` (see kobo_pipeline/synth.py); follow it with `geom` and `extract`,
or run `python -m kobo_pipeline demo` for all of it."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the directory holding the kobo_pipeline package

from kobo_pipeline.__main__ import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main(["synth", *sys.argv[1:]]))
