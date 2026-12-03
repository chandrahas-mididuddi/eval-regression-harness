# eval-regression-harness

An automated eval suite that runs on every pull request and tells you, in
plain numbers, whether your model got better or worse.

> Portfolio project. Not affiliated with any company, and not used in
> production anywhere. It is a working demo of how I run LLM evals: the
> same cases, the same checks, every time, with a gate that fails the PR
> when quality drops.

## The problem, in plain words

I have watched model changes land that looked fine in a chat window and
quietly broke real behaviour. Someone tweaks a prompt, swaps a model, or
"improves" the system message, and nobody notices that extraction now
drops the due date, because nobody re-ran the same checks.

The happy path is the easy part. The part that matters is catching the
case that used to pass and now fails. So this harness keeps a versioned
set of eval cases, runs them against a candidate model, compares the
result with the last recorded baseline run, and fails the build when
there is a regression. The report it prints is the thing a reviewer
actually reads.

## How it works

```
data/eval_set.jsonl      28 cases: 24 synthetic, 4 hand-built
config/gates.yaml        the pass/fail rules for a PR
src/eval_harness/
  scorers.py    deterministic checks: exact match, keyword coverage,
                forbidden phrases. The score is the weakest link, so a
                forbidden phrase cannot be averaged away.
  demo_models.py  two small local models: a baseline and a candidate.
                The candidate is better on average and still breaks
                something. That is the point.
  runner.py     runs the set, compares with the baseline, applies the gate.
  history.py    append-only JSONL run history. Trends are just reads.
  report.py     the markdown report: verdict first, then the numbers,
                then the cases that changed.
  cli.py        `run`, `report`, `trend`. Exit code 1 when the gate fails.
```

A case is a contract: a prompt, the keywords a good answer must contain,
phrases it must not contain, and a minimum score. Scoring is
deterministic. There is also a mock judge in `scorers.py` — a keyword and
structure heuristic that stands in for an LLM judge — but it is not wired
into the gate, and it says so in its own docstring. A heuristic is not a
judge, and I did not want to pretend otherwise.

## How to run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
PYTHONPATH=src pytest -q

# baseline first, then the candidate, compared against it
python -m eval_harness.cli run --model baseline --no-baseline --run-id demo-b1
python -m eval_harness.cli run --model candidate --baseline-model baseline --run-id demo-c1
# exit code 1: the candidate fails the gate (see below)

python -m eval_harness.cli trend
python -m eval_harness.cli report
```

## What the numbers mean

These are demo numbers from the two local demo models, on the 28-case set
in this repo. They are not production results.

| model | pass rate | what happened |
| --- | --- | --- |
| baseline | 53.6% (15/28) | passes extraction, classification, formatting; fails summarisation and refusal |
| candidate | 75.0% (21/28) | fixes summarisation and refusal, but breaks all 6 extraction cases |

The candidate is better on average and still **fails the gate**, because
the gate allows zero regressions and the extraction drop is 6 cases. That
is the behaviour I wanted to show: a higher average is not the same as a
safe change. The report lists the 6 regressions by case id and the 12
improvements, so the reviewer can see exactly what changed instead of
arguing about a single percentage.

The gates in `config/gates.yaml` are: overall pass rate at least 80%,
per-category minimums, zero regressions allowed, and no more than a 5
point drop against the baseline.

## Failure modes

- **A case that passed now fails.** It shows up as a regression, and if
  the gate allows zero regressions, the PR fails.
- **The eval set changes.** The run records a hash of the eval set file,
  so a report always says which version of the cases it ran against.
- **A case has no expectations.** A case with no keywords, no exact
  answer and no forbidden phrases always passes. That is a hole: it means
  a lazy case can inflate the pass rate. I left it visible rather than
  papering over it — see the limitations.
- **No baseline exists.** The first run has nothing to compare against,
  so it is judged on the absolute gates only, and the report says so.

## Honest limitations

- The "models" are small local functions, not real LLMs. Latency is near
  zero and cost is $0 in the demo. A real adapter would fill those fields
  in, and the report already has the columns for them.
- The scorers are keyword and exact-match checks. They catch real
  regressions in structured output, and they miss subtle quality changes
  in open-ended text. That is what an LLM judge is for, and this repo does
  not include a real one — the mock judge is labelled as a heuristic.
- The history file is a local JSONL file. It works for one repo and one
  person. A team would want the same data in a database with a dashboard,
  and the report format would stay the same.
- Cases with no expectations always pass. If you add cases, give them
  keywords or forbidden phrases, or the pass rate will lie to you.

## What I would do differently with more time

I would wire in a real LLM judge for the open-ended categories, with the
judge's own prompt versioned next to the eval set, and I would add a
per-case latency and cost budget so a model that gets slower or pricier
fails the gate too, not just one that gets dumber.
