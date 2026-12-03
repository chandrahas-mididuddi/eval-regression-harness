"""Run history: every eval run is appended to a JSONL file, so trends are
just reads, not reconstruction. The newest run is the baseline for the
next one unless a specific run is named.
"""

from __future__ import annotations

import json
from pathlib import Path

from .models import EvalRun


def append_run(history_path: Path, run: EvalRun) -> None:
    history_path.parent.mkdir(parents=True, exist_ok=True)
    with history_path.open("a") as fh:
        fh.write(run.model_dump_json() + "\n")


def load_runs(history_path: Path) -> list[EvalRun]:
    if not history_path.exists():
        return []
    runs = []
    for line in history_path.read_text().splitlines():
        if line.strip():
            runs.append(EvalRun.model_validate_json(line))
    return runs


def latest_run(history_path: Path, model_id: str | None = None) -> EvalRun | None:
    runs = load_runs(history_path)
    if model_id is not None:
        runs = [r for r in runs if r.model_id == model_id]
    return runs[-1] if runs else None
