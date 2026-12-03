import pytest
from pydantic import ValidationError

from eval_harness.models import EvalCase, EvalResult, EvalRun, Gate


def test_case_validates():
    case = EvalCase(case_id="c1", category="extraction", prompt="Extract the total.",
                    expected_keywords=["total"])
    assert case.kind == "synthetic"


def test_case_rejects_bad_kind():
    with pytest.raises(ValidationError):
        EvalCase(case_id="c1", category="x", kind="weird", prompt="p")


def test_case_keywords_lowercased():
    case = EvalCase(case_id="c1", category="x", prompt="p", expected_keywords=["Total"])
    assert case.expected_keywords == ["total"]


def test_case_min_score_bounds():
    with pytest.raises(ValidationError):
        EvalCase(case_id="c1", category="x", prompt="p", min_score=1.5)


def test_run_pass_rate():
    run = EvalRun(run_id="r1", model_id="m", eval_set_version="v",
                  results=[
                      EvalResult(case_id="a", category="x", output="o", score=1.0, passed=True),
                      EvalResult(case_id="b", category="x", output="o", score=0.0, passed=False),
                  ])
    assert run.pass_rate == 0.5
    assert run.category_rate("x") == 0.5
    assert run.category_rate("missing") == 0.0


def test_empty_run_pass_rate_zero():
    run = EvalRun(run_id="r1", model_id="m", eval_set_version="v")
    assert run.pass_rate == 0.0


def test_gate_defaults():
    gate = Gate()
    assert gate.min_pass_rate == 0.8
    assert gate.max_regressions == 0


def test_eval_set_has_28_cases(cases):
    assert len(cases) == 28
    assert sum(1 for c in cases if c.kind == "hand-built") == 4
    categories = {c.category for c in cases}
    assert categories == {"summarisation", "extraction", "classification", "refusal", "formatting"}
