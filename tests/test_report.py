from eval_harness import demo_models
from eval_harness.report import render_report, trend_table
from eval_harness.runner import evaluate_gate, load_gate, run_eval_set
from tests.conftest import GATES


def _runs(cases):
    baseline = run_eval_set(cases, demo_models.baseline_model, "baseline", "v1", run_id="b1")
    candidate = run_eval_set(cases, demo_models.candidate_model, "candidate", "v1", run_id="c1")
    return baseline, candidate


def test_report_shows_fail_verdict(cases):
    baseline, candidate = _runs(cases)
    verdict = evaluate_gate(candidate, baseline, load_gate(GATES))
    report = render_report(candidate, baseline, verdict)
    assert "FAIL" in report
    assert "extr-01" in report
    assert "Regressions (6)" in report
    assert "Improvements (12)" in report


def test_report_lists_failing_cases(cases):
    baseline, candidate = _runs(cases)
    verdict = evaluate_gate(candidate, baseline, load_gate(GATES))
    report = render_report(candidate, baseline, verdict)
    assert "## Failing cases" in report


def test_report_without_baseline(cases):
    candidate = run_eval_set(cases, demo_models.candidate_model, "candidate", "v1")
    verdict = evaluate_gate(candidate, None, load_gate(GATES))
    report = render_report(candidate, None, verdict)
    assert "Baseline" not in report


def test_trend_table(cases, history_path):
    from eval_harness.history import append_run

    baseline, candidate = _runs(cases)
    append_run(history_path, baseline)
    append_run(history_path, candidate)
    table = trend_table(str(history_path))
    assert "b1" in table and "c1" in table
    assert "53.6%" in table or "75.0%" in table


def test_trend_table_empty(tmp_path):
    assert "No runs" in trend_table(str(tmp_path / "none.jsonl"))
