"""Simple file-based conversation memory (no ChromaDB required)."""

import json
import os
from pathlib import Path

from app.config import get_settings

MAX_ENTRIES = 200


def _memory_file(user_id: str) -> Path:
    settings = get_settings()
    base = Path(settings.chroma_persist_dir).parent / "memory"
    base.mkdir(parents=True, exist_ok=True)
    return base / f"{user_id}.json"


def _load(user_id: str) -> list[dict]:
    path = _memory_file(user_id)
    if not path.exists():
        return []
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return []


def _save(user_id: str, entries: list[dict]) -> None:
    path = _memory_file(user_id)
    path.write_text(json.dumps(entries[-MAX_ENTRIES:], ensure_ascii=False, indent=2), encoding="utf-8")


def store_memory(user_id: str, text: str, metadata: dict | None = None):
    entries = _load(user_id)
    entries.append({"text": text, "meta": metadata or {}})
    _save(user_id, entries)


def retrieve_context(user_id: str, query: str, n_results: int = 5) -> str:
    entries = _load(user_id)
    if not entries:
        return ""
    query_words = set(query.lower().split())
    scored = []
    for e in entries:
        text = e.get("text", "")
        overlap = sum(1 for w in query_words if w in text.lower())
        scored.append((overlap, text))
    scored.sort(key=lambda x: x[0], reverse=True)
    top = [t for _, t in scored[:n_results] if _ > 0]
    if not top:
        top = [e.get("text", "") for e in entries[-n_results:]]
    return "\n---\n".join(top)
