from eval_harness import demo_models
from eval_harness.history import append_run, latest_run, load_runs
from eval_harness.runner import evaluate_gate, load_gate, run_eval_set
from tests.conftest import GATES


def test_append_and_load(history_path, cases):
    run = run_eval_set(cases, demo_models.baseline_model, "baseline", "v1", run_id="r1")
    append_run(history_path, run)
    loaded = load_runs(history_path)
    assert len(loaded) == 1
    assert loaded[0].run_id == "r1"
    assert loaded[0].pass_rate == 15 / 28


def test_latest_run_filters_by_model(history_path, cases):
    r1 = run_eval_set(cases, demo_models.baseline_model, "baseline", "v1", run_id="r1")
    r2 = run_eval_set(cases, demo_models.candidate_model, "candidate", "v1", run_id="r2")
    append_run(history_path, r1)
    append_run(history_path, r2)
    assert latest_run(history_path).run_id == "r2"
    assert latest_run(history_path, model_id="baseline").run_id == "r1"
    assert latest_run(history_path, model_id="nope") is None


def test_load_empty_history(tmp_path):
    assert load_runs(tmp_path / "missing.jsonl") == []
