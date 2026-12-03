from eval_harness import demo_models
from eval_harness.models import Gate
from eval_harness.runner import (
    compare_runs,
    evaluate_gate,
    eval_set_version,
    load_gate,
    run_eval_set,
)
from tests.conftest import EVAL_SET, GATES


def test_baseline_pass_rate(cases):
    run = run_eval_set(cases, demo_models.baseline_model, "baseline", "v1")
    assert len(run.results) == 28
    # baseline: extraction 6/6, classification 6/6, formatting 2/2, short 1/1
    assert run.pass_rate == 15 / 28


def test_candidate_improves_average_but_regresses(cases):
    run = run_eval_set(cases, demo_models.candidate_model, "candidate", "v1")
    # candidate: summarisation 6/6, classification 6/6, refusal 6/6,
    # formatting 2/2, short 1/1 -> 21/28
    assert run.pass_rate == 21 / 28


def test_compare_runs_finds_regressions_and_improvements(cases):
    baseline = run_eval_set(cases, demo_models.baseline_model, "baseline", "v1")
    candidate = run_eval_set(cases, demo_models.candidate_model, "candidate", "v1")
    regressions, improvements = compare_runs(baseline, candidate)
    assert sorted(regressions) == [f"extr-{i:02d}" for i in range(1, 7)]
    assert sorted(improvements) == sorted(
        [f"summ-{i:02d}" for i in range(1, 7)] + [f"refu-{i:02d}" for i in range(1, 7)]
    )


def test_gate_fails_candidate_on_regressions(cases):
    gate = load_gate(GATES)
    baseline = run_eval_set(cases, demo_models.baseline_model, "baseline", "v1")
    candidate = run_eval_set(cases, demo_models.candidate_model, "candidate", "v1")
    verdict = evaluate_gate(candidate, baseline, gate)
    assert verdict.passed is False
    assert len(verdict.regressions) == 6
    assert any("extraction" in failure for failure in verdict.failures)


def test_gate_passes_without_baseline_when_strong(cases):
    gate = Gate(min_pass_rate=0.7, max_regressions=0)
    candidate = run_eval_set(cases, demo_models.candidate_model, "candidate", "v1")
    verdict = evaluate_gate(candidate, None, gate)
    assert verdict.passed is True


def test_gate_fails_on_pass_rate_drop(cases):
    gate = Gate(min_pass_rate=0.0, max_regressions=99, max_pass_rate_drop=0.01)
    baseline = run_eval_set(cases, demo_models.candidate_model, "candidate", "v1")
    worse = run_eval_set(cases, demo_models.baseline_model, "baseline", "v1")
    verdict = evaluate_gate(worse, baseline, gate)
    assert verdict.passed is False
    assert any("dropped" in failure for failure in verdict.failures)


def test_eval_set_version_is_stable():
    assert eval_set_version(EVAL_SET) == eval_set_version(EVAL_SET)
    assert eval_set_version(EVAL_SET).startswith("eval_set.jsonl:")
