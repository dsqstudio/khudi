"""Host-local rolling session state for multi-turn query expansion and novelty damping."""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from .config import khudi_home
from .store import STOPWORDS, TOKEN_RE

DEFAULT_TTL_SECONDS = 45 * 60


def _sessions_dir() -> Path:
    return khudi_home() / "sessions"


def _session_path(session_key: str) -> Path:
    digest = hashlib.sha256(session_key.encode("utf-8")).hexdigest()[:16]
    return _sessions_dir() / f"{digest}.json"


def _substantive_tokens(text: str) -> list[str]:
    return [t.lower() for t in TOKEN_RE.findall(text) if len(t) >= 2 and t.lower() not in STOPWORDS]


def load_session(session_key: str, *, ttl_seconds: int = DEFAULT_TTL_SECONDS, now: float | None = None) -> dict:
    """Load rolling session state, returning fresh empty structure if missing or expired."""
    cur_now = time.time() if now is None else now
    empty = {"recent_queries": [], "turns": [], "recent_ids": [], "seen_ids": [], "core": "", "updated_at": cur_now}
    if not session_key:
        return empty
    p = _session_path(session_key)
    if not p.is_file():
        return empty
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        if cur_now - float(data.get("updated_at", 0)) > ttl_seconds:
            return empty
        turns = [t for t in (data.get("turns") or []) if isinstance(t, list)][-3:]
        recent_ids = list(dict.fromkeys(x for t in turns for x in t))
        return {
            "recent_queries": [str(q) for q in (data.get("recent_queries") or [])][-4:],
            "turns": turns,
            "recent_ids": recent_ids,
            "seen_ids": [str(x) for x in (data.get("seen_ids") or [])][-120:],
            "core": str(data.get("core") or ""),
            "updated_at": float(data.get("updated_at", cur_now)),
        }
    except (OSError, ValueError, TypeError):
        return empty


def build_turn_query(prompt: str, session: dict) -> str:
    """Expand sparse multi-turn prompts ('yes', 'do it', 'fix that') with recent substantive queries."""
    clean = " ".join(prompt.split())
    if not clean:
        prior = session.get("recent_queries") or []
        return " ".join(prior[-2:])[:400] or "global principles active rules"
    tokens = _substantive_tokens(clean)
    if len(tokens) >= 3:
        return clean[:400]
    prior = session.get("recent_queries") or []
    if not prior:
        return clean[:400]
    blended = " ".join([clean, *prior[-2:]])
    return blended[:400]


def record_turn(
    session_key: str,
    prompt: str,
    hit_ids: list[str],
    *,
    ttl_seconds: int = DEFAULT_TTL_SECONDS,
    now: float | None = None,
    core: str | None = None,
) -> None:
    """Persist rolling queries and shown IDs cleanly on host-local disk."""
    if not session_key:
        return
    cur_now = time.time() if now is None else now
    state = load_session(session_key, ttl_seconds=ttl_seconds, now=cur_now)

    clean = " ".join(prompt.split())
    if len(_substantive_tokens(clean)) >= 3:
        rq = [q for q in state["recent_queries"] if q != clean]
        rq.append(clean[:240])
        state["recent_queries"] = rq[-4:]

    turns = list(state["turns"])[-2:]
    turns.append([str(i) for i in hit_ids if i])
    seen = list(dict.fromkeys([*state["seen_ids"], *(str(i) for i in hit_ids if i)]))[-120:]

    payload = {
        "recent_queries": state["recent_queries"],
        "turns": turns,
        "recent_ids": list(dict.fromkeys(x for t in turns for x in t)),
        "seen_ids": seen,
        "core": state["core"] if core is None else core,
        "updated_at": cur_now,
    }
    sdir = _sessions_dir()
    sdir.mkdir(parents=True, exist_ok=True)
    _session_path(session_key).write_text(json.dumps(payload), encoding="utf-8")

    # Opportunistic cleanup of stale session files
    try:
        for old in sdir.glob("*.json"):
            if cur_now - old.stat().st_mtime > ttl_seconds * 2:
                old.unlink(missing_ok=True)
    except OSError:
        pass
