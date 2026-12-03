from pathlib import Path

import pytest

from eval_harness.runner import load_eval_set

PROJECT_ROOT = Path(__file__).resolve().parents[1]
EVAL_SET = PROJECT_ROOT / "data" / "eval_set.jsonl"
GATES = PROJECT_ROOT / "config" / "gates.yaml"


@pytest.fixture()
def cases():
    return load_eval_set(EVAL_SET)


@pytest.fixture()
def history_path(tmp_path):
    return tmp_path / "history.jsonl"
