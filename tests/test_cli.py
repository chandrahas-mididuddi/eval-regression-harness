from eval_harness.cli import main
from tests.conftest import EVAL_SET, GATES


def test_cli_run_baseline_passes_gate_check(tmp_path):
    history = tmp_path / "history.jsonl"
    code = main([
        "run", "--model", "baseline", "--eval-set", str(EVAL_SET),
        "--history", str(history), "--gate", str(GATES),
        "--no-baseline", "--run-id", "cli-b1",
    ])
    # baseline pass rate 15/28 = 53.6% < 0.8 gate -> exit 1
    assert code == 1
    assert history.exists()


def test_cli_run_candidate_then_baseline(tmp_path):
    history = tmp_path / "history.jsonl"
    code_b = main([
        "run", "--model", "baseline", "--eval-set", str(EVAL_SET),
        "--history", str(history), "--gate", str(GATES),
        "--no-baseline", "--run-id", "cli-b1",
    ])
    assert code_b == 1
    code_c = main([
        "run", "--model", "candidate", "--eval-set", str(EVAL_SET),
        "--history", str(history), "--gate", str(GATES),
        "--baseline-model", "baseline", "--run-id", "cli-c1",
    ])
    # candidate regresses on extraction -> gate fails
    assert code_c == 1


def test_cli_report_and_trend(tmp_path, capsys):
    history = tmp_path / "history.jsonl"
    main([
        "run", "--model", "baseline", "--eval-set", str(EVAL_SET),
        "--history", str(history), "--gate", str(GATES),
        "--no-baseline", "--run-id", "cli-b1",
    ])
    assert main(["report", "--history", str(history), "--gate", str(GATES)]) == 0
    assert main(["trend", "--history", str(history)]) == 0
    out = capsys.readouterr().out
    assert "cli-b1" in out
