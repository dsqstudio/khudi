"""Core memory block: Core Principles plus active rules and tastes, sent whole at session start.

Keyword search cannot link "what should I cook tonight" to "vegan meals only", so standing
preferences are listed outright. Once a log outgrows the block, the topic list lets the AI pick the
right playbook by meaning and load it whole; `khudi hydrate` search covers the long tail.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

from .store import BrainObject, _parse_log_file, _parse_playbooks_file, _parse_wisdom_file

# Claude Code moves hook output above 10,000 characters into a file, so stay well below it.
CORE_BUDGET_BYTES = 8000
STARTER_PREFIX = "2026-01-01-starter-"
_PRIORITY = {"rule": 0, "taste": 1, "wisdom": 2, "decision": 3}
_CITE_TAIL = re.compile(r"\s*\((?:from|overrules):[^)]*\)")
_CALL = re.compile(r"^\*\*Call:\*\*\s*(.+)$", re.M)


def _clip(text: str, limit: int = 220) -> str:
    flat = " ".join(text.split())
    return flat if len(flat) <= limit else flat[: limit - 3].rstrip() + "..."


def _in_scope(obj: BrainObject, scope: str | None) -> bool:
    own = (obj.scope or "global").strip() or "global"
    return own == "global" or own == scope


def build_core(
    brain_dir: Path, *, scope: str | None = None, budget_bytes: int = CORE_BUDGET_BYTES
) -> tuple[str, set[str]]:
    """Return (block, ids it covers). Principles always fit; log entries fill the rest by type, newest first."""
    wisdom = _parse_wisdom_file(brain_dir / "WISDOM.md") if (brain_dir / "WISDOM.md").is_file() else []
    log = _parse_log_file(brain_dir / "log.md") if (brain_dir / "log.md").is_file() else []
    standing = [
        o
        for o in log
        if o.status != "superseded"
        and o.entry_type in _PRIORITY
        and not o.id.startswith(STARTER_PREFIX)  # starters are already stated by WISDOM.md
        and _in_scope(o, scope)
    ]
    standing.sort(key=lambda o: o.date, reverse=True)
    standing.sort(key=lambda o: _PRIORITY[o.entry_type])
    topics = playbook_topics(brain_dir)
    if not wisdom and not standing:
        return "", set()

    ids: set[str] = set()
    lines: list[str] = []
    if wisdom:
        lines.append("Core Principles (WISDOM.md):")
        for o in wisdom:
            lines.append(f"{o.id.split(':', 1)[1]}. {_clip(_CITE_TAIL.sub('', o.body), 260)}")
            ids.add(o.id)
    if topics:
        lines.append(
            "Topic playbooks: " + ", ".join(topics) + ". When a request touches one, even loosely, "
            "load it first with `khudi hydrate --task <topic> \"<request>\"` (or MCP `khudi_hydrate` with `task`)."
        )
    used = len("\n".join(lines).encode("utf-8")) + 320  # room for the closing lines below
    left_out = 0
    entries: list[str] = []
    for o in standing:
        m = _CALL.search(o.body)
        line = f"- {o.entry_type}: {_clip(m.group(1) if m else o.title)} [{o.id}]"
        size = len(line.encode("utf-8")) + 1
        if left_out or used + size > budget_bytes:
            left_out += 1  # stop at the first overflow so priority order stays honest
            continue
        entries.append(line)
        ids.add(o.id)
        used += size
    if entries:
        lines.append("Standing rules and tastes in the user's log:")
        lines.extend(entries)
    if left_out:
        lines.append(f"({left_out} more entries not listed: search with `khudi hydrate \"<topic>\"`.)")
    lines.append("When the user corrects you or states a lasting preference, log it with `khudi append`: their exact words, then your labelled reading.")
    return "\n".join(lines), ids


def playbook_topics(brain_dir: Path) -> list[str]:
    """Topic names from playbooks.md, as accepted by `khudi hydrate --task`."""
    p = brain_dir / "playbooks.md"
    return [o.tasks[0] for o in _parse_playbooks_file(p) if len(o.tasks[0]) <= 40] if p.is_file() else []


def playbook_text(brain_dir: Path, task: str | None) -> str:
    """One topic's full playbook: recall snippets are clipped, settled rulings must not be."""
    p = brain_dir / "playbooks.md"
    if not task or not p.is_file():
        return ""
    want = f"playbook:{task.strip().lower()}"
    return next((f"{o.title}\n{o.body}" for o in _parse_playbooks_file(p) if o.id == want), "")


def core_digest(block: str) -> str:
    """Short fingerprint, so a session receives the block again only when it changes."""
    return hashlib.sha256(block.encode("utf-8")).hexdigest()[:16]

