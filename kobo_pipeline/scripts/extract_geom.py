#!/usr/bin/env python3
"""Runs kobo_pipeline.extract_geom (see its docstring) from a checkout: python scripts/extract_geom.py --help"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the directory holding the kobo_pipeline package

from kobo_pipeline.extract_geom import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
