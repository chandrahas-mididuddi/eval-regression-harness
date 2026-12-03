"""Run an eval set against a model callable and judge the result against a
baseline run. A regression is a case that passed in the baseline and fails
now. An improvement is the reverse. Both are reported; only regressions can
fail the gate.
"""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Callable
from pathlib import Path

from .models import EvalCase, EvalResult, EvalRun, Gate, GateVerdict
from .scorers import score_case


def load_eval_set(path: Path) -> list[EvalCase]:
    cases = []
    for line in Path(path).read_text().splitlines():
        if line.strip():
            cases.append(EvalCase.model_validate_json(line))
    return cases


def eval_set_version(path: Path) -> str:
    digest = hashlib.sha256(Path(path).read_bytes()).hexdigest()[:12]
    return f"{Path(path).name}:{digest}"


def run_eval_set(
    cases: list[EvalCase],
    model: Callable[[str], str],
    model_id: str,
    eval_set_version: str,
    run_id: str | None = None,
) -> EvalRun:
    results: list[EvalResult] = []
    for case in cases:
        started = time.perf_counter()
        output = model(case.prompt)
        latency_ms = (time.perf_counter() - started) * 1000
        score, passed, notes = score_case(case, output)
        results.append(
            EvalResult(
                case_id=case.case_id,
                category=case.category,
                output=output,
                score=score,
                passed=passed,
                notes=notes,
                latency_ms=round(latency_ms, 2),
                cost_usd=0.0,  # demo models cost nothing; real adapters fill this in
            )
        )
    return EvalRun(
        run_id=run_id or f"run-{int(time.time())}",
        model_id=model_id,
        eval_set_version=eval_set_version,
        results=results,
    )


def compare_runs(baseline: EvalRun, candidate: EvalRun) -> tuple[list[str], list[str]]:
    baseline_by_id = {r.case_id: r for r in baseline.results}
    regressions: list[str] = []
    improvements: list[str] = []
    for result in candidate.results:
        previous = baseline_by_id.get(result.case_id)
        if previous is None:
            continue
        if previous.passed and not result.passed:
            regressions.append(result.case_id)
        elif not previous.passed and result.passed:
            improvements.append(result.case_id)
    return regressions, improvements


def evaluate_gate(
    candidate: EvalRun, baseline: EvalRun | None, gate: Gate
) -> GateVerdict:
    failures: list[str] = []
    regressions: list[str] = []
    improvements: list[str] = []
    if candidate.pass_rate < gate.min_pass_rate:
        failures.append(
            f"pass rate {candidate.pass_rate:.2%} is below the minimum {gate.min_pass_rate:.2%}"
        )
    for category, minimum in gate.min_category_rate.items():
        rate = candidate.category_rate(category)
        if rate < minimum:
            failures.append(
                f"category {category!r} pass rate {rate:.2%} is below {minimum:.2%}"
            )
    if baseline is not None:
        regressions, improvements = compare_runs(baseline, candidate)
        if len(regressions) > gate.max_regressions:
            failures.append(
                f"{len(regressions)} regressions ({', '.join(regressions)}) exceed the "
                f"maximum of {gate.max_regressions}"
            )
        drop = baseline.pass_rate - candidate.pass_rate
        if drop > gate.max_pass_rate_drop:
            failures.append(
                f"pass rate dropped {drop:.2%} vs baseline, over the {gate.max_pass_rate_drop:.2%} limit"
            )
    return GateVerdict(
        passed=not failures,
        failures=failures,
        regressions=regressions,
        improvements=improvements,
    )


def load_gate(path: Path) -> Gate:
    import yaml

    return Gate.model_validate(yaml.safe_load(path.read_text()))
