"""Local topic check (D-24): compare the question with in-scope and out-of-scope example questions.

margin = mean similarity to the 3 nearest in-scope examples − the same for out-of-scope examples.
Clear margins are decided here; borderline ones go to the intent step, which must then return out_of_scope or
an in-scope intent. Fail closed: if the intent step cannot decide a borderline question, FRIDAY refuses.
Uses the search embedding model (D-70), so no extra model is loaded.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from friday.retrieval.embedders import MODELS, Embedder
from friday.retrieval.search import DEFAULT_MODEL

EXAMPLES = Path(__file__).with_name("topic_examples.json")
K = 3
IN_MARGIN = 0.03  # margin at or above: clearly in scope
OUT_MARGIN = -0.03  # margin at or below: clearly out of scope


@dataclass
class TopicVerdict:
    verdict: str  # in_scope | out_of_scope | borderline
    margin: float
    nearest_in: str
    nearest_out: str


class TopicGuard:
    def __init__(
        self,
        embedder: Embedder | None = None,
        examples: Path = EXAMPLES,
        in_margin: float = IN_MARGIN,
        out_margin: float = OUT_MARGIN,
    ):
        self.embedder = embedder or Embedder(MODELS[DEFAULT_MODEL])
        ex = json.loads(examples.read_text())
        self.in_texts, self.out_texts = ex["in_scope"], ex["out_of_scope"]
        self.in_margin, self.out_margin = in_margin, out_margin
        self._in = self._out = None

    def _vectors(self):
        if self._in is None:
            self._in = np.stack([self.embedder.query(t) for t in self.in_texts])
            self._out = np.stack([self.embedder.query(t) for t in self.out_texts])
        return self._in, self._out

    def check(self, text: str) -> TopicVerdict:
        vin, vout = self._vectors()
        q = self.embedder.query(text)
        si, so = vin @ q, vout @ q
        margin = float(np.sort(si)[-K:].mean() - np.sort(so)[-K:].mean())
        verdict = (
            "in_scope" if margin >= self.in_margin else "out_of_scope" if margin <= self.out_margin else "borderline"
        )
        return TopicVerdict(
            verdict, round(margin, 4), self.in_texts[int(si.argmax())], self.out_texts[int(so.argmax())]
        )
