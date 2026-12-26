"""Host-local rolling session state for multi-turn query expansion and novelty damping."""
from __future__ import annotations

import hashlib
import json
import re
import time
from pathlib import Path

from .config import khudi_home
from .store import STOPWORDS, TOKEN_RE

DEFAULT_TTL_SECONDS = 45 * 60


def conversation(brain_dir: Path, scope: str, key: str | None) -> str:
    """A directory or a server process can host many unrelated conversations."""
    return f"{brain_dir.resolve()}\0{scope}\0{key}" if key else ""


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
    empty = {"recent_queries": [], "turns": [], "recent_ids": [], "seen_ids": [], "core": "", "focus": "", "repo_notice": "", "updated_at": cur_now}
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
            "focus": str(data.get("focus") or ""),
            "repo_notice": str(data.get("repo_notice") or ""),
            "updated_at": float(data.get("updated_at", cur_now)),
        }
    except (OSError, ValueError, TypeError):
        return empty


# A short new subject ("train times") is still a new subject. A long request to
# reconsider can have no subject of its own. Never infer one from length alone.
_CONVERSATION = frozenset("""
    please thanks thank yes yeah ok okay sure go ahead now again still really
    actually much more less too very think want need give make try take look
    another different differently better same way instead previous last one
    change fix redo revise rethink reconsider work wrong right improve
    mean meant miss missing missed understood understand earlier before back
    done did doing been were am about all anything something else any even
    don doesn didn won isn tell explain mind feel seems seem like
""".split())


def subject(prompt: str) -> list[str]:
    return list(dict.fromkeys(t for t in _substantive_tokens(prompt) if t not in _CONVERSATION))


def follow_up(prompt: str) -> bool:
    """A request for another look. A bare acknowledgement needs no reminder."""
    if re.search(r"\b(thanks?|finished|unrelated|new topic|something else|never mind|forget that)\b", prompt, re.I):
        return False
    reference = re.search(r"\b(it|that|this|those|these|them|again|earlier|before|instead)\b", prompt, re.I)
    request = re.search(r"\b(do|fix|try|revise|change|improve|make|rethink|reconsider|meant|wrong|missed)\b", prompt, re.I)
    return bool(reference and ("?" in prompt or request)
                or re.fullmatch(r"\s*(why|rethink|reconsider|redo|try again)[?!. ]*", prompt, re.I))


def build_turn_query(prompt: str, session: dict) -> str:
    """The raw search interface can also expand an explicit follow-up."""
    prior = session.get("recent_queries") or []
    clean = " ".join(prompt.split())
    return (f"{clean} {prior[-1]}" if prior and not subject(clean) and follow_up(clean) else clean)[:400]


def record_turn(
    session_key: str,
    prompt: str,
    hit_ids: list[str],
    *,
    ttl_seconds: int = DEFAULT_TTL_SECONDS,
    now: float | None = None,
    core: str | None = None,
    focus: str = "",
    repo_notice: str | None = None,
    restart: bool = False,
) -> None:
    """Persist rolling queries and shown IDs cleanly on host-local disk."""
    if not session_key:
        return
    cur_now = time.time() if now is None else now
    state = load_session("" if restart else session_key, ttl_seconds=ttl_seconds, now=cur_now)

    clean = " ".join(prompt.split())
    if not clean:
        state["recent_queries"] = []
    if len(_substantive_tokens(clean)) >= 3 and subject(clean):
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
        "focus": focus,
        "repo_notice": state["repo_notice"] if repo_notice is None else repo_notice,
        "updated_at": cur_now,
    }
    sdir = _sessions_dir()
    try:
        sdir.mkdir(parents=True, exist_ok=True, mode=0o700)
        _session_path(session_key).write_text(json.dumps(payload), encoding="utf-8")
        # Opportunistic cleanup of stale session files
        for old in sdir.glob("*.json"):
            if cur_now - old.stat().st_mtime > ttl_seconds * 2:
                old.unlink(missing_ok=True)
    except OSError:
        pass  # A read-only host can still return the evidence it found.
