"""Core memory block: Core Principles plus active rules and tastes, sent whole at session start.

Keyword search cannot link "what should I cook tonight" to "vegan meals only", so standing
preferences are listed outright. Once a log outgrows the block, the topic list lets the AI pick the
right playbook by meaning and load it whole; `khudi hydrate` search covers the long tail.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

from .store import BrainObject, _log_fields, _parse_log_file, _parse_playbooks_file, _parse_wisdom_file
from .wisdoms import CASE_ONLY

# Claude Code moves hook output above 10,000 characters into a file, so stay well below it.
CORE_BUDGET_BYTES = 8000
REALIGN = (
    "Judge suggestions against the user's aim across the conversation. "
    "On a correction, quietly reconsider which assumption failed and whether the aim changed. "
    "Revise affected work now. Keep what still fits. Check why a past decision might apply differently today. "
    "Past cases are evidence. A guess never overrides today's request."
)
_REMINDER = (
    f"{REALIGN}\n"
    'Use `khudi hydrate --ref wisdom:N`, then --ref ID.\n'
    'Log corrections or tastes via `khudi remember "<exact words>"` or khudi_append. '
    'Give --did and --source. Only settled --call.'
)
STARTER_PREFIX = "2026-01-01-starter-"
_PRIORITY = {"rule": 0, "taste": 1, "wisdom": 2, "decision": 3}
_CITE_TAIL = re.compile(r"\s*\((?:from|overrules):[^)]*\)")


_ID = re.compile(r"\b\d{4}-\d{2}-\d{2}-[\w-]+")


def cited(path: Path) -> set[str]:
    """The entries that this file already speaks for."""
    if path.name == "playbooks.md":
        return {eid for book in _parse_playbooks_file(path) for eid in book.citations}
    return set(_ID.findall(path.read_text(encoding="utf-8", errors="replace"))) if path.is_file() else set()


def _in_scope(obj: BrainObject, scope: str | None) -> bool:
    own = (obj.scope or "global").strip() or "global"
    return own == "global" or own == scope


_EDGE = re.compile(r"(?im)^\W*(Limits|Counterexample):\W*(\S.*)$")


def edges(body: str) -> str:
    """Where a principle or rule stops. Without this an AI follows it too far."""
    fields = _log_fields(body)
    found = [(k.capitalize(), fields.get(k.capitalize(), v.strip())) for k, v in _EDGE.findall(body)]
    return "".join(f" {k}: {v.rstrip('.')}." for k, v in found if not v.lower().startswith(("none", "—")))


def build_core(
    brain_dir: Path,
    *,
    scope: str | None = None,
    budget_bytes: int = CORE_BUDGET_BYTES,
    exclude_ids: set[str] | None = None,
) -> tuple[str, set[str]]:
    """Return (block, ids it covers). Principles always fit; log entries fill the rest by type, newest first.

    When there is more than fits, an entry that a principle already speaks for gives up its place first, and then one
    that its topic's playbook holds, because the AI opens that topic when it needs it. So Dreaming makes room here.
    """
    excluded = exclude_ids or set()
    wisdom = _parse_wisdom_file(brain_dir / "WISDOM.md") if (brain_dir / "WISDOM.md").is_file() else []
    books = _parse_playbooks_file(brain_dir / "playbooks.md")
    log = _active_log(brain_dir)
    standing = [
        o
        for o in log
        if o.entry_type in _PRIORITY
        and _call_of(o) != CASE_ONLY
        and not o.id.startswith(STARTER_PREFIX)  # starters are already stated by WISDOM.md
        and o.id not in excluded
        and _in_scope(o, scope)
    ]
    standing.reverse()  # within one day, the later line in the log is the newer one
    standing.sort(key=lambda o: o.date, reverse=True)
    in_principle = cited(brain_dir / "WISDOM.md")
    in_topic = {eid for book in books for eid in book.citations}
    standing.sort(key=lambda o: (o.id in in_principle, _PRIORITY[o.entry_type], o.id in in_topic))
    names = _topics(books, log, lambda o: _in_scope(o, scope) and o.id not in excluded)
    if not wisdom and not standing and not names:
        return "", set()

    ids: set[str] = set()
    lines: list[str] = []
    if wisdom:
        lines.append("Core Principles (WISDOM.md):")
        for o in wisdom:
            lines.append(f"{o.id.split(':', 1)[1]}. {_CITE_TAIL.sub('', o.body.splitlines()[0]).strip()}{edges(o.body)}")
            ids.add(o.id)
    if names:
        lines.append(
            "Topics: " + ", ".join(names) + ". When a request touches one, even loosely, "
            "load what is settled first with `khudi hydrate --task <topic> \"<request>\"` (or MCP `khudi_hydrate` with `task`)."
        )
    used = len("\n".join([*lines, _REMINDER]).encode("utf-8")) + 130  # log heading and overflow count
    left_out = 0
    entries: list[str] = []
    for o in standing:
        # A short prefix can give the opposite advice if the exception comes last.
        line = f"- {o.entry_type}: {_call_of(o)}{edges(o.body)} [{o.id}]"
        size = len(line.encode("utf-8")) + 1
        if used + size > budget_bytes:
            left_out += 1
            continue
        entries.append(line)
        ids.add(o.id)
        used += size
    if entries:
        lines.append("Standing rules and tastes in the user's log:")
        lines.extend(entries)
    if left_out:
        lines.append(f"({left_out} more entries not listed: search with `khudi hydrate \"<topic>\"`.)")
    lines.append(_REMINDER)
    return "\n".join(lines), ids


def _active_log(brain_dir: Path) -> list[BrainObject]:
    p = brain_dir / "log.md"
    return [o for o in _parse_log_file(p) if o.status != "superseded"] if p.is_file() else []


def _call_of(o: BrainObject) -> str:
    return _log_fields(o.body).get("Call") or o.title


def _next_of(o: BrainObject) -> str:
    """What the AI that was corrected decided to do before the next such task."""
    step = _log_fields(o.body).get("Next time")
    return f" Next time: {step.rstrip('.')}." if step else ""


def topics(brain_dir: Path, only=lambda o: True) -> list[str]:
    """Topics the user has settled something about: playbook headings first, then topics used in the log."""
    return _topics(_parse_playbooks_file(brain_dir / "playbooks.md"), _active_log(brain_dir), only)


def _topics(books: list[BrainObject], log: list[BrainObject], only) -> list[str]:
    named = [o.tasks[0] for o in books]
    logged = [t for o in reversed(log) if not o.id.startswith(STARTER_PREFIX) and only(o) for t in o.tasks]
    return [t for t in dict.fromkeys([*named, *logged]) if t != "global" and len(t) <= 40][:40]


def topic_text(
    brain_dir: Path,
    topic: str | None,
    *,
    scope: str | None = None,
    exclude_ids: set[str] | None = None,
) -> str:
    """Everything settled on one topic: its playbook in full, then log entries the playbook does not cite yet."""
    want = (topic or "").strip().lower()
    if not want:
        return ""
    excluded = exclude_ids or set()
    book = next((o for o in _parse_playbooks_file(brain_dir / "playbooks.md") if o.tasks[0] == want), None)
    out = [f"Playbook: {want}\n{book.body}"] if book else []
    loose = [
        o
        for o in _active_log(brain_dir)
        if want in {t.lower() for t in o.tasks}
        and o.id not in excluded
        and _in_scope(o, scope)
        and _call_of(o) != CASE_ONLY
        and not (book and o.id in book.body)
    ]
    if loose:
        out.append(f"In the log on {want}:\n" + "\n".join(f"- {o.entry_type}: {_call_of(o)}{_next_of(o)}{edges(o.body)} [{o.id}]" for o in reversed(loose[-40:])))
    return "\n\n".join(out)


def core_digest(block: str) -> str:
    """Short fingerprint, so a session receives the block again only when it changes."""
    return hashlib.sha256(block.encode("utf-8")).hexdigest()[:16]

