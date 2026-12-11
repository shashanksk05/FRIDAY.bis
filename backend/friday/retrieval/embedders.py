"""Embedding models for search (D-22, D-67). Each turns texts into unit-length vectors.

Queries and passages are embedded differently where the model expects it (e5 prefixes, bge query instruction,
Gemini task types). Vectors are cached on disk by text hash (git-ignored data/build/embeddings/), so comparing
models or reloading the graph never re-embeds unchanged text.
"""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from friday.config.settings import REPO_ROOT

CACHE_DIR = REPO_ROOT / "data" / "build" / "embeddings"
GEMINI_PER_MINUTE = 90  # free-tier limit is 100 texts per minute per model


@dataclass(frozen=True)
class ModelSpec:
    key: str  # short name used for the Neo4j property and index, e.g. bge_small
    name: str
    kind: str  # local | gemini
    dim: int
    query_prefix: str = ""
    passage_prefix: str = ""


MODELS = {
    "bge_small": ModelSpec(
        "bge_small",
        "BAAI/bge-small-en-v1.5",
        "local",
        384,
        query_prefix="Represent this sentence for searching relevant passages: ",
    ),
    "bge_base": ModelSpec(
        "bge_base",
        "BAAI/bge-base-en-v1.5",
        "local",
        768,
        query_prefix="Represent this sentence for searching relevant passages: ",
    ),
    "e5_small": ModelSpec(
        "e5_small", "intfloat/e5-small-v2", "local", 384, query_prefix="query: ", passage_prefix="passage: "
    ),
    "gemini": ModelSpec("gemini", "gemini-embedding-001", "gemini", 768),
}


class Embedder:
    def __init__(self, spec: ModelSpec, cache_dir: Path = CACHE_DIR):
        self.spec = spec
        self.cache_path = cache_dir / f"{spec.key}.jsonl"
        self._cache: dict[str, list[float]] = {}
        if self.cache_path.exists():
            for line in self.cache_path.open():
                row = json.loads(line)
                self._cache[row["h"]] = row["v"]
        self._model = None

    # ---- public
    def passages(self, texts: list[str]) -> np.ndarray:
        return self._embed(texts, "passage")

    def query(self, text: str) -> np.ndarray:
        return self._embed([text], "query")[0]

    # ---- internals
    def _key(self, text: str, mode: str) -> str:
        return hashlib.sha256(f"{self.spec.key}|{mode}|{text}".encode()).hexdigest()[:32]

    def _embed(self, texts: list[str], mode: str) -> np.ndarray:
        keys = [self._key(t, mode) for t in texts]
        todo = [(k, t) for k, t in zip(keys, texts, strict=True) if k not in self._cache]
        # API models are computed (and cached) chunk by chunk, so a quota stop keeps the finished work.
        chunk = len(todo) if self.spec.kind == "local" else GEMINI_PER_MINUTE
        for i in range(0, len(todo), max(1, chunk)):
            part = todo[i : i + chunk]
            vecs = [[round(float(x), 6) for x in v] for v in self._compute([t for _, t in part], mode)]
            for (k, _), v in zip(part, vecs, strict=True):
                self._cache[k] = v
            if mode == "query" and self.spec.kind == "local":
                # live questions are never written to disk (D-27); local vectors are cheap to recompute. The
                # Gemini model is used only by the eval (golden questions), where the cache saves quota.
                continue
            try:
                self.cache_path.parent.mkdir(parents=True, exist_ok=True)
                with self.cache_path.open("a") as f:
                    for (k, _), v in zip(part, vecs, strict=True):
                        f.write(json.dumps({"h": k, "v": v}) + "\n")
            except OSError:  # read-only data folder (the API container): keep the vectors in memory only
                pass
            if self.spec.kind != "local" and i + chunk < len(todo):
                time.sleep(61)  # free tier: 100 texts per minute
        out = np.array([self._cache[k] for k in keys], dtype=np.float32)
        return out / np.linalg.norm(out, axis=1, keepdims=True)

    def _compute(self, texts: list[str], mode: str) -> list[list[float]]:
        if self.spec.kind == "local":
            return self._local(texts, mode)
        return self._gemini(texts, mode)

    def _local(self, texts: list[str], mode: str) -> list[list[float]]:
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self.spec.name, device="cpu")
        prefix = self.spec.query_prefix if mode == "query" else self.spec.passage_prefix
        return self._model.encode([prefix + t for t in texts], batch_size=32, normalize_embeddings=True).tolist()

    def _gemini(self, texts: list[str], mode: str) -> list[list[float]]:
        if self._model is None:
            from google import genai

            from friday.config.settings import load_settings

            self._model = genai.Client(api_key=load_settings().gemini_api_key)
        from google.genai import types

        task = "RETRIEVAL_QUERY" if mode == "query" else "RETRIEVAL_DOCUMENT"
        from google.genai import errors

        for attempt in range(5):
            try:
                resp = self._model.models.embed_content(
                    model=self.spec.name,
                    contents=texts,
                    config=types.EmbedContentConfig(task_type=task, output_dimensionality=self.spec.dim),
                )
                return [e.values for e in resp.embeddings]
            except errors.ClientError as e:
                if e.code != 429 or attempt == 4:
                    raise
                time.sleep(30 * (attempt + 1))
        raise RuntimeError("unreachable")
