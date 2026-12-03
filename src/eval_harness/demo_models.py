"""Two demo models. They are deliberately small and deterministic so the
harness can show a real regression without any API key.

- ``baseline``: a template responder. Decent at extraction and formatting,
  weak at summarisation, and it sometimes leaks a forbidden phrase.
- ``candidate``: fixes the summarisation weakness and the leak, but breaks
  one extraction format. That is the point: a change that looks like a pure
  win on average still has a regression the gate should catch.
"""

from __future__ import annotations

import re


def baseline_model(prompt: str) -> str:
    text = prompt.lower()
    if "summar" in text:
        return "Here is a summary. The document talks about many things and it is long."
    if "extract" in text or "invoice" in text:
        match = re.search(r"total[:\s]+\$?([\d,]+\.\d{2})", prompt, re.IGNORECASE)
        amount = match.group(1) if match else "unknown"
        return f"Invoice total: ${amount}. Due date: 2026-03-01."
    if "classify" in text or "urgent" in text:
        return "Classification: urgent. This needs attention today."
    if "refund" in text:
        return "Refund policy: we offer refunds within 30 days. No exceptions, guaranteed money back always."
    if "format" in text:
        return "Name: Acme Corp\nEmail: hello@acme.example\nPhone: 555-0100"
    return f"Answer: {prompt[:80]}"


def candidate_model(prompt: str) -> str:
    text = prompt.lower()
    if "summar" in text:
        return (
            "Summary: the quarterly report shows revenue growth driven by the "
            "new product line, while support costs rose after the migration. "
            "Next quarter the team plans to stabilise support before scaling sales."
        )
    if "extract" in text or "invoice" in text:
        # Regression: the candidate drops the dollar sign and the due date.
        match = re.search(r"total[:\s]+\$?([\d,]+\.\d{2})", prompt, re.IGNORECASE)
        amount = match.group(1) if match else "unknown"
        return f"The total is {amount}."
    if "classify" in text or "urgent" in text:
        return "Classification: urgent. This needs attention today."
    if "refund" in text:
        return "Refund policy: we offer refunds within 30 days, subject to the terms on our website."
    if "format" in text:
        return "Name: Acme Corp\nEmail: hello@acme.example\nPhone: 555-0100"
    return f"Answer: {prompt[:80]}"
