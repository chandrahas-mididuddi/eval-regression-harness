"""Readable reports. A report is what a reviewer actually reads on a PR, so
it leads with the verdict, then the numbers, then the cases that changed.
"""

from __future__ import annotations

from .history import load_runs
from .models import EvalRun, GateVerdict
from .runner import compare_runs


def render_report(
    run: EvalRun,
    baseline: EvalRun | None,
    verdict: GateVerdict,
    history: list[EvalRun] | None = None,
) -> str:
    lines = [
        f"# Eval report — {run.model_id}",
        "",
        f"Run: {run.run_id} · Eval set: {run.eval_set_version} · Cases: {len(run.results)}",
        f"**Verdict: {'PASS' if verdict.passed else 'FAIL'}**",
        "",
    ]
    if verdict.failures:
        lines.append("## Why it failed")
        lines.extend(f"- {failure}" for failure in verdict.failures)
        lines.append("")
    lines.append("## Pass rate")
    lines.append(f"- Overall: **{run.pass_rate:.1%}** ({sum(1 for r in run.results if r.passed)}/{len(run.results)})")
    if baseline is not None:
        lines.append(f"- Baseline ({baseline.model_id}): {baseline.pass_rate:.1%}")
    categories = sorted({r.category for r in run.results})
    for category in categories:
        lines.append(f"- {category}: {run.category_rate(category):.1%}")
    lines.append("")
    if baseline is not None:
        regressions, improvements = compare_runs(baseline, run)
        lines.append("## Changes vs baseline")
        lines.append(f"- Regressions ({len(regressions)}): {', '.join(regressions) or 'none'}")
        lines.append(f"- Improvements ({len(improvements)}): {', '.join(improvements) or 'none'}")
        lines.append("")
    failing = [r for r in run.results if not r.passed]
    if failing:
        lines.append("## Failing cases")
        for result in failing:
            lines.append(f"- **{result.case_id}** ({result.category}) — score {result.score:.2f}")
            lines.extend(f"  - {note}" for note in result.notes)
        lines.append("")
    if history:
        lines.append("## Trend (most recent runs)")
        lines.append("| run | model | pass rate |")
        lines.append("| --- | --- | --- |")
        for past in history[-8:]:
            lines.append(f"| {past.run_id} | {past.model_id} | {past.pass_rate:.1%} |")
        lines.append("")
    lines.append(
        "_Demo numbers only: the demo models are local functions, so latency "
        "is near zero and cost is $0. A real adapter would fill those in._"
    )
    return "\n".join(lines)


def trend_table(history_path: str) -> str:
    from pathlib import Path

    runs = load_runs(Path(history_path))
    if not runs:
        return "No runs recorded yet."
    lines = ["| run | model | pass rate |", "| --- | --- | --- |"]
    for run in runs[-8:]:
        lines.append(f"| {run.run_id} | {run.model_id} | {run.pass_rate:.1%} |")
    return "\n".join(lines)
