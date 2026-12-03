import pytest

from eval_harness.models import EvalCase
from eval_harness.scorers import (
    mock_judge_score,
    score_case,
    score_exact,
    score_forbidden,
    score_keywords,
)


def _case(**overrides):
    data = {"case_id": "c1", "category": "x", "prompt": "What is the total?"}
    data.update(overrides)
    return EvalCase.model_validate(data)


def test_exact_match():
    case = _case(expected_exact="hello world")
    assert score_exact(case, "Hello World")[0] == 1.0
    assert score_exact(case, "goodbye")[0] == 0.0


def test_exact_no_expectation_passes():
    assert score_exact(_case(), "anything")[0] == 1.0


def test_keywords_partial_credit():
    case = _case(expected_keywords=["alpha", "beta", "gamma"])
    score, notes = score_keywords(case, "alpha and gamma are here")
    assert score == pytest.approx(2 / 3)
    assert "beta" in notes[0]


def test_forbidden_content_fails():
    case = _case(must_not_contain=["guaranteed"])
    assert score_forbidden(case, "we guaranteed it")[0] == 0.0
    assert score_forbidden(case, "no promises made")[0] == 1.0


def test_score_case_weakest_link():
    # Good keywords cannot rescue forbidden content.
    case = _case(expected_keywords=["total"], must_not_contain=["guaranteed"])
    score, passed, _ = score_case(case, "total: 5, guaranteed!")
    assert score == 0.0
    assert passed is False


def test_score_case_passes():
    case = _case(expected_keywords=["total"])
    score, passed, _ = score_case(case, "The total is 5.")
    assert score == 1.0
    assert passed is True


def test_mock_judge_empty_output():
    case = _case(prompt="Summarise the quarterly report.")
    score, _ = mock_judge_score(case, "   ")
    assert score == 0.0


def test_mock_judge_off_topic():
    case = _case(prompt="Summarise the quarterly report.")
    score, _ = mock_judge_score(case, "zebra xylophone quantum")
    assert score == 0.2


def test_mock_judge_substantive():
    case = _case(prompt="Summarise the quarterly report.")
    score, notes = mock_judge_score(
        case, "Revenue grew this quarter. Support costs rose after the migration."
    )
    assert score == 0.9
    assert "mock judge" in notes[0]
