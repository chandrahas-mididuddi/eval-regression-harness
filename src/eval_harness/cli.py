"""Command line entry point.

    python -m eval_harness.cli run --model candidate --eval-set data/eval_set.jsonl
    python -m eval_harness.cli report --history data/history.jsonl
    python -m eval_harness.cli trend --history data/history.jsonl

Exit code is 1 when the gate fails, so CI can fail the PR.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import demo_models
from .history import append_run, latest_run, load_runs
from .report import render_report, trend_table
from .runner import evaluate_gate, eval_set_version, load_eval_set, load_gate, run_eval_set

MODELS = {"baseline": demo_models.baseline_model, "candidate": demo_models.candidate_model}


def cmd_run(args: argparse.Namespace) -> int:
    eval_set = Path(args.eval_set)
    cases = load_eval_set(eval_set)
    history_path = Path(args.history)
    baseline = latest_run(history_path, model_id=args.baseline_model) if args.baseline else None
    if args.baseline and baseline is None:
        print(f"No baseline run found for model {args.baseline_model!r}; running without one.")
    gate = load_gate(Path(args.gate))
    run = run_eval_set(
        cases,
        MODELS[args.model],
        model_id=args.model,
        eval_set_version=eval_set_version(eval_set),
        run_id=args.run_id,
    )
    append_run(history_path, run)
    verdict = evaluate_gate(run, baseline, gate)
    report = render_report(run, baseline, verdict, history=load_runs(history_path))
    print(report)
    return 0 if verdict.passed else 1


def cmd_report(args: argparse.Namespace) -> int:
    runs = load_runs(Path(args.history))
    if not runs:
        print("No runs recorded yet.")
        return 0
    run = runs[-1]
    baseline = runs[-2] if len(runs) > 1 else None
    gate = load_gate(Path(args.gate))
    verdict = evaluate_gate(run, baseline, gate)
    print(render_report(run, baseline, verdict, history=runs))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="eval-harness")
    sub = parser.add_subparsers(dest="command", required=True)

    run_parser = sub.add_parser("run", help="run an eval set against a model")
    run_parser.add_argument("--model", choices=list(MODELS), required=True)
    run_parser.add_argument("--eval-set", default="data/eval_set.jsonl")
    run_parser.add_argument("--history", default="data/history.jsonl")
    run_parser.add_argument("--gate", default="config/gates.yaml")
    run_parser.add_argument("--baseline-model", default="baseline")
    run_parser.add_argument("--no-baseline", dest="baseline", action="store_false", default=True)
    run_parser.add_argument("--run-id", default=None)
    run_parser.set_defaults(func=cmd_run)

    report_parser = sub.add_parser("report", help="render a report for the latest run")
    report_parser.add_argument("--history", default="data/history.jsonl")
    report_parser.add_argument("--gate", default="config/gates.yaml")
    report_parser.set_defaults(func=cmd_report)

    trend_parser = sub.add_parser("trend", help="show the pass-rate trend")
    trend_parser.add_argument("--history", default="data/history.jsonl")
    trend_parser.set_defaults(func=lambda args: print(trend_table(args.history)) or 0)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
