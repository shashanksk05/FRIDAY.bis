"""File cache for passage embeddings, so a restart does not re-embed every chunk.

Neo4j still stores the vectors and runs the search. This file only remembers "text -> vector" for the
embedding model in use: at start-up FRIDAY embeds just the chunks whose text is new or changed.

  VECTOR_CACHE_DIR/<model>.npz   keys: sha256 of each passage text, vecs: float32 matrix

The file is written atomically (temp file + rename), so a crash mid-save leaves the old cache intact.
Delete the folder at any time; it is rebuilt on the next start.
"""
from __future__ import annotations

import hashlib
import os
import re
import tempfile
import threading
from pathlib import Path

import numpy as np

CACHE_DIR = Path(os.getenv("VECTOR_CACHE_DIR") or Path(__file__).parent / "cache" / "vectors")


def _key(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class CachedEmbedder:
    """Drop-in wrapper around an Embedder: same methods and attributes, passages served from the file."""

    def __init__(self, embedder, model_name: str, directory: Path | None = None):
        self.inner = embedder
        self.dim = embedder.dim
        self.min_relevance = getattr(embedder, "min_relevance", 0.0)
        self.path = Path(directory or CACHE_DIR) / (re.sub(r"[^A-Za-z0-9._-]+", "_", model_name) + ".npz")
        self._lock = threading.Lock()
        self._vecs: dict[str, np.ndarray] = {}
        self.hits = self.misses = 0
        self._load()

    def _load(self):
        try:
            with np.load(self.path, allow_pickle=False) as f:
                keys, vecs = f["keys"], f["vecs"]
            if vecs.ndim == 2 and vecs.shape[1] == self.dim and len(keys) == len(vecs):
                self._vecs = {str(k): v for k, v in zip(keys, vecs)}
        except (OSError, KeyError, ValueError):
            self._vecs = {}   # missing or unreadable: start empty, it is only a cache

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        keys = np.array(list(self._vecs), dtype="U64")
        vecs = np.stack(list(self._vecs.values())).astype(np.float32) if self._vecs else np.zeros((0, self.dim), np.float32)
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, suffix=".npz")
        try:
            with os.fdopen(fd, "wb") as f:
                np.savez(f, keys=keys, vecs=vecs)
            os.replace(tmp, self.path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)

    def __len__(self):
        return len(self._vecs)

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        keys = [_key(t) for t in texts]
        with self._lock:
            missing = list(dict.fromkeys(k for k in keys if k not in self._vecs))
            self.misses += len(missing)
            self.hits += len(keys) - len(missing)
            if missing:
                todo = {k: t for k, t in zip(keys, texts) if k in set(missing)}
                new = self.inner.embed_passages([todo[k] for k in missing])
                for k, v in zip(missing, new):
                    self._vecs[k] = np.asarray(v, dtype=np.float32)
                self._save()
            return [self._vecs[k].astype(float).tolist() for k in keys]

    def embed_query(self, text: str) -> list[float]:
        return self.inner.embed_query(text)   # questions are not cached: each one is new

    def prune(self, keep_texts: list[str]):
        """Drop vectors for texts no longer in the dataset (edited records, deleted uploads)."""
        keep = {_key(t) for t in keep_texts}
        with self._lock:
            if set(self._vecs) - keep:
                self._vecs = {k: v for k, v in self._vecs.items() if k in keep}
                self._save()
