"""Conversation sessions, kept in the API's memory only (D-87, D-88).

A session holds the *redacted* questions (D-27) and the answer cards' graphs. Its earlier answered questions are
the history for follow-ups, so the page never sends history itself. Its graph is every answer graph merged, each
node and edge tagged with the question numbers it came from, so the page can show all of them or one question's
path. Sessions vanish after 24 h without use or when the server restarts; nothing is written to disk.
"""

from __future__ import annotations

import threading
import time
import uuid
from dataclasses import dataclass, field

IDLE_SECONDS = 24 * 3600
MAX_SESSIONS = 1000
MAX_QUESTIONS = 50
HISTORY_TURNS = 3


@dataclass
class Session:
    id: str
    created: float
    last: float
    questions: list[dict] = field(default_factory=list)
    nodes: dict[str, dict] = field(default_factory=dict)
    edges: dict[str, dict] = field(default_factory=dict)

    def history(self) -> list[str]:
        """Earlier answered questions, newest last; refused ones never become context."""
        return [q["question"] for q in self.questions if q["status"] == "answered"][-HISTORY_TURNS:]

    def add(self, card: dict) -> int:
        n = len(self.questions) + 1
        self.questions.append(
            {
                "n": n,
                "question": card.get("question", ""),
                "status": card.get("status", ""),
                "verdict": card.get("verdict") or card.get("message", ""),
                "trace_id": card.get("trace_id", ""),
                "at": time.strftime("%Y-%m-%dT%H:%M:%S"),
            }
        )
        if len(self.questions) > MAX_QUESTIONS:
            self.questions = self.questions[-MAX_QUESTIONS:]
        graph = card.get("graph") or {}
        for node in graph.get("nodes", []):
            have = self.nodes.get(node["id"])
            if have is None:
                self.nodes[node["id"]] = node | {"questions": [n], "why": list(node.get("why", []))}
            else:
                have["questions"].append(n)
                have["why"] += [w for w in node.get("why", []) if w not in have["why"]]
                have["highlight"] = have.get("highlight") or node.get("highlight")
                if node.get("role") in ("cited", "named"):
                    have["role"] = node["role"]
                have["data"] = node.get("data", {}) | have.get("data", {})
        for edge in graph.get("edges", []):
            eid = edge.get("id") or f"{edge['from']}|{edge['rel']}|{edge['to']}"
            self.edges.setdefault(eid, edge | {"id": eid, "questions": []})["questions"].append(n)
        return n

    def view(self) -> dict:
        return {
            "session_id": self.id,
            "questions": self.questions,
            "graph": {"nodes": list(self.nodes.values()), "edges": list(self.edges.values())},
        }


class SessionStore:
    def __init__(self, idle: float = IDLE_SECONDS, max_sessions: int = MAX_SESSIONS):
        self.idle, self.max = idle, max_sessions
        self._s: dict[str, Session] = {}
        self._lock = threading.Lock()

    def _expire(self, now: float) -> None:
        for sid in [k for k, s in self._s.items() if now - s.last > self.idle]:
            del self._s[sid]
        while len(self._s) >= self.max:  # drop the least recently used
            del self._s[min(self._s, key=lambda k: self._s[k].last)]

    def create(self) -> Session:
        now = time.time()
        with self._lock:
            self._expire(now)
            s = Session(uuid.uuid4().hex, now, now)
            self._s[s.id] = s
            return s

    def get(self, sid: str | None) -> Session | None:
        if not sid:
            return None
        now = time.time()
        with self._lock:
            s = self._s.get(sid)
            if s is None or now - s.last > self.idle:
                self._s.pop(sid, None)
                return None
            s.last = now
            return s

    def add(self, sid: str, card: dict) -> int | None:
        with self._lock:
            s = self._s.get(sid)
            return s.add(card) if s else None

    def view(self, sid: str) -> dict | None:
        s = self.get(sid)
        if s is None:
            return None
        with self._lock:
            return s.view()

    def delete(self, sid: str) -> bool:
        with self._lock:
            return self._s.pop(sid, None) is not None
