"""Models for the eval harness.

An eval case is a contract: a prompt, what a good answer must contain, and
how strict the check is. A run is a timestamped record of one model against
one version of the eval set. Nothing here is clever on purpose — the value
is that the same cases run the same way every time, so a regression is a
fact, not an argument.
"""

from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, Field, field_validator


class EvalCase(BaseModel):
    case_id: str = Field(min_length=1)
    category: str = Field(min_length=1)
    kind: str = Field(default="synthetic")  # synthetic | hand-built
    prompt: str = Field(min_length=1)
    expected_keywords: list[str] = Field(default_factory=list)
    must_not_contain: list[str] = Field(default_factory=list)
    expected_exact: str | None = None
    min_score: float = Field(default=1.0, ge=0.0, le=1.0)

    @field_validator("kind")
    @classmethod
    def kind_must_be_known(cls, value: str) -> str:
        if value not in {"synthetic", "hand-built"}:
            raise ValueError("kind must be 'synthetic' or 'hand-built'")
        return value

    @field_validator("expected_keywords", "must_not_contain")
    @classmethod
    def keywords_must_be_lowercase(cls, value: list[str]) -> list[str]:
        return [item.lower() for item in value]


class EvalResult(BaseModel):
    case_id: str
    category: str
    output: str
    score: float = Field(ge=0.0, le=1.0)
    passed: bool
    notes: list[str] = Field(default_factory=list)
    latency_ms: float = Field(default=0.0, ge=0.0)
    cost_usd: float = Field(default=0.0, ge=0.0)


class EvalRun(BaseModel):
    run_id: str
    model_id: str
    eval_set_version: str
    git_ref: str = "uncommitted"
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    results: list[EvalResult] = Field(default_factory=list)

    @property
    def pass_rate(self) -> float:
        if not self.results:
            return 0.0
        return sum(1 for r in self.results if r.passed) / len(self.results)

    def category_rate(self, category: str) -> float:
        rows = [r for r in self.results if r.category == category]
        if not rows:
            return 0.0
        return sum(1 for r in rows if r.passed) / len(rows)


class Gate(BaseModel):
    """Pass/fail rules for a run, compared against a baseline run."""

    min_pass_rate: float = Field(default=0.8, ge=0.0, le=1.0)
    min_category_rate: dict[str, float] = Field(default_factory=dict)
    max_regressions: int = Field(default=0, ge=0)
    max_pass_rate_drop: float = Field(default=0.05, ge=0.0, le=1.0)


class GateVerdict(BaseModel):
    passed: bool
    failures: list[str] = Field(default_factory=list)
    regressions: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
