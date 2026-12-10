"""Where FRIDAY keeps what users create: uploaded documents and chat history.

MongoDB is optional. With MONGODB_URI set (and reachable) both live in MongoDB; otherwise they are
JSON files on the server's disk. Both backends have the same methods, so the rest of the app does
not care which one is in use. Neo4j stays the home of the official data and the vector search.

Chat history has no login behind it: a conversation belongs to a random client id the browser
keeps in localStorage. Anyone who learns a conversation id can read it, so this suits a single
user or a demo, not a public multi-user deployment.
"""
from __future__ import annotations

import json
import logging
import os
import re
import tempfile
import threading
import time
from pathlib import Path

log = logging.getLogger("friday")

BASE_DIR = Path(__file__).parent
ID_RE = re.compile(r"^[a-f0-9]{12,32}$")      # upload keys, conversation ids and client ids
MAX_CONVERSATIONS = 100   # per client: the oldest are dropped
MAX_MESSAGES = 60         # per conversation: the oldest are dropped


def valid_id(value: str | None) -> bool:
    return bool(value) and bool(ID_RE.match(value))


def _write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def _read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


# ------------------------------------------------------------------ uploaded documents
class FileDocStore:
    name = "Files"

    def __init__(self, directory: Path | None = None):
        self.dir = Path(directory or os.getenv("UPLOADS_DIR") or BASE_DIR / "uploads")

    def all(self) -> list[dict]:
        out = [_read_json(f) for f in sorted(self.dir.glob("*.json"))] if self.dir.is_dir() else []
        return [r for r in out if isinstance(r, dict) and valid_id(r.get("key"))]

    def put(self, rec: dict) -> None:
        _write_json(self.dir / f"{rec['key']}.json", rec)

    def delete(self, key: str) -> None:
        if valid_id(key):
            (self.dir / f"{key}.json").unlink(missing_ok=True)


class MongoDocStore:
    name = "MongoDB"

    def __init__(self, db):
        self.col = db["uploads"]
        self.col.create_index("key", unique=True)

    def all(self) -> list[dict]:
        return list(self.col.find({}, {"_id": 0}))

    def put(self, rec: dict) -> None:
        self.col.replace_one({"key": rec["key"]}, dict(rec), upsert=True)

    def delete(self, key: str) -> None:
        self.col.delete_one({"key": key})


# ------------------------------------------------------------------ chat history
def _summary(c: dict) -> dict:
    return {"id": c["id"], "title": c.get("title", ""), "updated_at": c.get("updated_at", 0),
            "messages": len(c.get("messages", []))}


class FileChatStore:
    name = "Files"

    def __init__(self, directory: Path | None = None):
        self.dir = Path(directory or os.getenv("HISTORY_DIR") or BASE_DIR / "history")
        self._lock = threading.Lock()

    def _path(self, client: str, conv: str) -> Path:
        return self.dir / client / f"{conv}.json"

    def list(self, client: str) -> list[dict]:
        if not valid_id(client) or not (self.dir / client).is_dir():
            return []
        convs = [c for c in (_read_json(f) for f in (self.dir / client).glob("*.json")) if isinstance(c, dict)]
        return sorted((_summary(c) for c in convs), key=lambda c: c["updated_at"], reverse=True)

    def get(self, client: str, conv: str) -> dict | None:
        if not (valid_id(client) and valid_id(conv)):
            return None
        return _read_json(self._path(client, conv))

    def append(self, client: str, conv: str, message: dict, title: str) -> None:
        if not (valid_id(client) and valid_id(conv)):
            return
        with self._lock:
            c = self.get(client, conv) or {"id": conv, "client": client, "title": title[:80], "messages": []}
            c["messages"] = (c["messages"] + [message])[-MAX_MESSAGES:]
            c["updated_at"] = time.time()
            _write_json(self._path(client, conv), c)
            older = self.list(client)[MAX_CONVERSATIONS:]
            for o in older:
                self._path(client, o["id"]).unlink(missing_ok=True)

    def delete(self, client: str, conv: str) -> bool:
        if not (valid_id(client) and valid_id(conv)):
            return False
        p = self._path(client, conv)
        existed = p.exists()
        p.unlink(missing_ok=True)
        return existed


class MongoChatStore:
    name = "MongoDB"

    def __init__(self, db):
        self.col = db["conversations"]
        self.col.create_index([("client", 1), ("updated_at", -1)])
        self.col.create_index([("client", 1), ("id", 1)], unique=True)

    def list(self, client: str) -> list[dict]:
        if not valid_id(client):
            return []
        cur = self.col.find({"client": client}, {"_id": 0, "id": 1, "title": 1, "updated_at": 1, "messages": 1}) \
                      .sort("updated_at", -1).limit(MAX_CONVERSATIONS)
        return [_summary(c) for c in cur]

    def get(self, client: str, conv: str) -> dict | None:
        if not (valid_id(client) and valid_id(conv)):
            return None
        return self.col.find_one({"client": client, "id": conv}, {"_id": 0})

    def append(self, client: str, conv: str, message: dict, title: str) -> None:
        if not (valid_id(client) and valid_id(conv)):
            return
        self.col.update_one(
            {"client": client, "id": conv},
            {"$setOnInsert": {"title": title[:80]}, "$set": {"updated_at": time.time()},
             "$push": {"messages": {"$each": [message], "$slice": -MAX_MESSAGES}}},
            upsert=True)
        old = [c["id"] for c in self.col.find({"client": client}, {"id": 1}).sort("updated_at", -1)
               .skip(MAX_CONVERSATIONS)]
        if old:
            self.col.delete_many({"client": client, "id": {"$in": old}})

    def delete(self, client: str, conv: str) -> bool:
        if not (valid_id(client) and valid_id(conv)):
            return False
        return self.col.delete_one({"client": client, "id": conv}).deleted_count > 0


# ------------------------------------------------------------------ choose a backend
def connect_mongo(uri: str, db_name: str, client_factory=None):
    """Returns (db, note). db is None when MongoDB is not configured or not reachable."""
    if not uri:
        return None, "MongoDB not configured - uploads and chat history are saved as files."
    try:
        if client_factory is None:
            from pymongo import MongoClient as client_factory
        client = client_factory(uri, serverSelectionTimeoutMS=4000)
        client.admin.command("ping")
        return client[db_name], "Connected to MongoDB"
    except Exception as e:  # noqa: BLE001 - any failure means: use files
        log.warning("MongoDB unavailable (%s) - using files", type(e).__name__)
        return None, f"MongoDB unavailable ({type(e).__name__}) - uploads and chat history are saved as files."


def build_persistence(cfg, client_factory=None):
    db, note = connect_mongo(cfg.mongodb_uri, cfg.mongodb_db, client_factory)
    if db is not None:
        return MongoDocStore(db), MongoChatStore(db), note
    return FileDocStore(), FileChatStore(), note
