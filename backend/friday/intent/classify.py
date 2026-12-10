"""Question -> validated Intent via the D-25 chain (D-14, D-71)."""

from __future__ import annotations

from friday.intent.prompt import SYSTEM, build_prompt
from friday.intent.schema import Intent
from friday.llm.client import ESCALATION, PRIMARY, GeminiClient, StructuredResult


def classify(
    question: str,
    client: GeminiClient,
    history: list[str] | None = None,
    models: tuple[str, ...] = (PRIMARY, PRIMARY, ESCALATION),
) -> StructuredResult:
    return client.structured(SYSTEM, build_prompt(question, history), Intent, models=models)
