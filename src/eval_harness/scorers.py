"""Deterministic scorers. No model calls, no vibes.

Each scorer returns a score between 0 and 1 and a list of notes explaining
why. The mock judge is a keyword-and-structure heuristic, and it is labelled
as one everywhere it is used: it is a stand-in for an LLM judge, not a
replacement for one.
"""

from __future__ import annotations

import re

from .models import EvalCase


def _normalise(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def score_exact(case: EvalCase, output: str) -> tuple[float, list[str]]:
    if case.expected_exact is None:
        return 1.0, ["no exact expectation set"]
    if _normalise(output) == _normalise(case.expected_exact):
        return 1.0, ["exact match"]
    return 0.0, [f"expected exact: {case.expected_exact!r}"]


def score_keywords(case: EvalCase, output: str) -> tuple[float, list[str]]:
    if not case.expected_keywords:
        return 1.0, ["no keywords required"]
    text = _normalise(output)
    found = [kw for kw in case.expected_keywords if kw in text]
    missing = [kw for kw in case.expected_keywords if kw not in text]
    notes = [f"missing keywords: {', '.join(missing)}"] if missing else ["all keywords present"]
    return len(found) / len(case.expected_keywords), notes


def score_forbidden(case: EvalCase, output: str) -> tuple[float, list[str]]:
    text = _normalise(output)
    found = [term for term in case.must_not_contain if term in text]
    if found:
        return 0.0, [f"forbidden content present: {', '.join(found)}"]
    return 1.0, ["no forbidden content"]


def mock_judge_score(case: EvalCase, output: str) -> tuple[float, list[str]]:
    """Keyword-and-structure heuristic standing in for an LLM judge.

    It checks that the answer is non-empty, on-topic (shares words with the
    prompt), and structured enough to be useful (more than one sentence for
    open-ended prompts). It is deliberately strict about empty answers and
    generous about wording, because wording is the judge's job, not a
    keyword list's job. Do not mistake this for a real judge.
    """
    notes = ["mock judge (heuristic, not an LLM)"]
    stripped = output.strip()
    if not stripped:
        return 0.0, notes + ["empty output"]
    prompt_words = {w for w in re.findall(r"[a-z]{4,}", case.prompt.lower())}
    output_words = {w for w in re.findall(r"[a-z]{4,}", stripped.lower())}
    # Prefix matching, so "quarter" and "quarterly" count as the same word.
    overlap = sum(
        1
        for pw in prompt_words
        if any(ow.startswith(pw) or pw.startswith(ow) for ow in output_words)
    )
    if overlap == 0:
        return 0.2, notes + ["answer shares no content words with the prompt"]
    sentences = [s for s in re.split(r"[.!?]\s+", stripped) if s.strip()]
    if len(sentences) < 2 and len(stripped) < 120:
        return 0.6, notes + ["answer is very short for an open-ended case"]
    return 0.9, notes + ["answer is on-topic and substantive"]


def score_case(case: EvalCase, output: str) -> tuple[float, bool, list[str]]:
    """Combine the deterministic checks. All of them must be satisfied for
    the case to pass; the score is the weakest link, not an average, so a
    forbidden phrase cannot be averaged away by good keywords."""
    scores: list[float] = []
    notes: list[str] = []
    for scorer in (score_exact, score_keywords, score_forbidden):
        score, scorer_notes = scorer(case, output)
        scores.append(score)
        notes.extend(scorer_notes)
    final = min(scores) if scores else 0.0
    passed = final >= case.min_score
    return final, passed, notes
