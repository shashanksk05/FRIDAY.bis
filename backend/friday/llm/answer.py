"""The answer step (D-16, D-25, D-26, D-81): Gemini writes the verdict card from the assembled records only.

Every sentence is a claim that cites the node ids it relies on (ids appear in [brackets] in the context).
The fact check (friday.factcheck) then removes any claim that does not match its nodes (D-82).
"""

from __future__ import annotations

import datetime as dt

from pydantic import BaseModel, Field

from friday.llm.client import ESCALATION, PRIMARY, GeminiClient, StructuredResult


class Claim(BaseModel):
    text: str = Field(description="one plain sentence")
    node_ids: list[str] = Field(default_factory=list, description="ids from the context that support it")


class Answer(BaseModel):
    verdict: Claim = Field(description="the direct answer in one short sentence, e.g. 'Yes, ...' or 'No, ...'")
    explanation: list[Claim] = Field(default_factory=list, description="2-4 short supporting sentences")
    what_to_do: list[Claim] = Field(default_factory=list, description="0-3 practical steps for the buyer")
    not_in_data: list[str] = Field(default_factory=list, description="things asked about that the data lacks")


SYSTEM = """You are FRIDAY. You explain Bureau of Indian Standards (BIS) rules for cement, steel and gold to
ordinary buyers in India, in plain, friendly English.

Use ONLY the facts in the CONTEXT. Do not use your own knowledge, even if you are sure. If the context does not
contain the answer, say so in the verdict and list what is missing in not_in_data. Never guess a number.

Rules:
- Every claim cites the ids (the text inside [brackets] in the context) of every line it uses, in node_ids.
- Copy numbers and units exactly as the context gives them; do not round, convert or combine them.
- Answer with the specific values that settle the question: state the numbers with their conditions, exclusions
  and dates. For a comparison, give each side's value and say what the difference means.
- Never say the data lacks something if the context has values that answer it.
- Start the verdict with a direct answer ("Yes", "No", "It depends", or the value asked for).
- If a line is marked "BIS guidance, not law", say it is BIS guidance.
- If something is deferred or not enforced today, say so with the date.
- If a name is listed under "Not in the data", say it does not exist in FRIDAY's data.
- No prices, brands, shops or legal advice beyond what the context states. Keep sentences short."""


def build_prompt(
    question: str,
    context: str,
    history: list[str] | None = None,
    errors: list[str] | None = None,
    today: str | None = None,
) -> str:
    today = today or dt.date.today().isoformat()
    earlier = "".join(f"- {h}\n" for h in (history or [])[-3:])
    parts = [f"Today is {today}."]
    if earlier:
        parts.append(f"Earlier questions:\n{earlier}")
    parts.append(f"CONTEXT:\n{context}")
    if errors:
        parts.append(
            "Your previous answer failed the fact check. Fix these problems:\n" + "\n".join(f"- {e}" for e in errors)
        )
    parts.append(f"QUESTION: {question}")
    return "\n\n".join(parts)


def generate(
    question: str,
    context: str,
    client: GeminiClient,
    history: list[str] | None = None,
    errors: list[str] | None = None,
    models: tuple[str, ...] = (PRIMARY, PRIMARY, ESCALATION),
    today: str | None = None,
) -> StructuredResult:
    return client.structured(
        SYSTEM, build_prompt(question, context, history, errors, today), Answer, models=models, max_tokens=1500
    )
