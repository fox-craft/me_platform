import os
from pathlib import Path
import subprocess

import pytest


@pytest.mark.parametrize("failed_stage", [None, "dump", "extract"])
def test_runner_runs_every_stage_and_reports_a_failure(tmp_path, failed_stage):
    python = tmp_path / "python"
    python.write_text(
        '#!/bin/sh\n'
        'printf "%s\\n" "$*" >> "$RUNNER_LOG"\n'
        'if [ "$*" = "-m kobo_pipeline $FAILED_STAGE" ]; then exit 7; fi\n'
    )
    python.chmod(0o755)
    log = tmp_path / "calls"
    runner = Path(__file__).resolve().parents[1] / "run_pipeline.sh"
    result = subprocess.run(["sh", str(runner)], capture_output=True, text=True, env={
        **os.environ, "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}",
        "RUNNER_LOG": str(log), "FAILED_STAGE": failed_stage or "",
    })
    expected = ["-m kobo_pipeline dump", "-m kobo_pipeline extract", "-m kobo_pipeline.extract_geom",
                "-m kobo_pipeline prune"]
    assert log.read_text().splitlines() == expected
    assert result.returncode == (7 if failed_stage else 0)
