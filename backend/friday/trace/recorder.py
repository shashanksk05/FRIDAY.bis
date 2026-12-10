import dataclasses
import json
import os
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from friday.config.settings import REPO_ROOT

DEFAULT_TRACE_DIR = REPO_ROOT / "traces"


def _jsonable(obj: Any) -> Any:
    if hasattr(obj, "model_dump"):
        return obj.model_dump()
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        return dataclasses.asdict(obj)
    if isinstance(obj, set | frozenset | tuple):
        return list(obj)
    return str(obj)


class Trace:
    """One request's record: every layer adds a step with its inputs, outputs, timing and any error."""

    def __init__(self, question: str | None = None, trace_dir: Path = DEFAULT_TRACE_DIR):
        now = datetime.now(UTC)
        self.id = f"{now:%Y%m%dT%H%M%S}-{uuid.uuid4().hex[:6]}"
        self.started_at = now.isoformat()
        self.question = question
        self.trace_dir = trace_dir
        self.steps: list[dict[str, Any]] = []

    @contextmanager
    def step(self, name: str, **inputs: Any) -> Iterator[dict[str, Any]]:
        """Record one step. Put results in the yielded dict; an exception is recorded, then re-raised."""
        output: dict[str, Any] = {}
        record: dict[str, Any] = {"name": name, "inputs": inputs, "output": output}
        self.steps.append(record)
        start = time.perf_counter()
        try:
            yield output
            record["status"] = "ok"
        except BaseException as e:
            record["status"] = "error"
            record["error"] = f"{type(e).__name__}: {e}"
            raise
        finally:
            record["duration_ms"] = round((time.perf_counter() - start) * 1000, 2)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "started_at": self.started_at,
            "question": self.question,
            "total_ms": round(sum(s.get("duration_ms", 0) for s in self.steps), 2),
            "steps": self.steps,
        }

    def save(self) -> Path:
        path = self.trace_dir / self.id[:8] / f"{self.id}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(self.to_dict(), indent=2, default=_jsonable, ensure_ascii=False))
        os.replace(tmp, path)
        return path


def list_traces(trace_dir: Path = DEFAULT_TRACE_DIR) -> list[Path]:
    """Trace files, newest first."""
    return sorted(trace_dir.glob("*/*.json"), key=lambda p: p.stem, reverse=True)


def load_trace(trace_id: str, trace_dir: Path = DEFAULT_TRACE_DIR) -> dict[str, Any]:
    matches = [p for p in list_traces(trace_dir) if p.stem.startswith(trace_id)]
    if not matches:
        raise FileNotFoundError(f"No trace matching {trace_id!r} in {trace_dir}")
    if len(matches) > 1:
        raise FileNotFoundError(f"{trace_id!r} matches {len(matches)} traces; give more characters")
    return json.loads(matches[0].read_text())
