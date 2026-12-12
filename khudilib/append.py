"""Atomic flock-locked append to log.md (or inbox-<host>.md) enforcing Two-Voice format."""
from __future__ import annotations

import fcntl
import os
from pathlib import Path

from . import wisdoms as W


class AppendError(Exception):
    """Raised when an entry fails validation or clashes on id."""


def append_entry(
    brain_dir: Path,
    text: str,
    *,
    dry_run: bool = False,
    inbox: str | None = None,
    require_read_label: bool = True,
) -> tuple[str, list[str], list[str]]:
    """Validate and atomically append one Two-Voice entry to log.md (or inbox-<host>.md).

    Returns (entry_id, warnings, superseded_ids). Raises AppendError on refusal.
    """
    cleaned = text.strip("\n")
    if not cleaned.strip():
        raise AppendError("empty entry")
    if not cleaned.lstrip().startswith("### "):
        raise AppendError("entry must start with its '### YYYY-MM-DD-slug · headline' heading")

    ents = W.entries(cleaned)
    if len(ents) != 1:
        raise AppendError(f"exactly one entry per append (found {len(ents)} headings)")

    eid, n, lines = ents[0]
    probs = W.check_entry(eid, n, lines, require_read_label=require_read_label)
    probs += W.money(lines, eid or f"line {n}", W.meta(lines))
    hard = [p for p in probs if "tolerated" not in p]
    warns = [p for p in probs if p not in hard]
    if hard:
        raise AppendError("; ".join(hard))

    assert eid is not None
    log_path = brain_dir / "log.md"
    target_path = brain_dir / f"inbox-{inbox}.md" if inbox else log_path
    lock_path = brain_dir / "log.md.lock"
    brain_dir.mkdir(parents=True, exist_ok=True)
    if not log_path.exists():
        log_path.write_text("# Wisdoms log (L2, canonical)\n\n", encoding="utf-8")

    with open(lock_path, "a", encoding="utf-8") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        cur_log = log_path.read_text(encoding="utf-8")
        cur_target = target_path.read_text(encoding="utf-8") if target_path.exists() else ""
        ids = W.known_ids(cur_log) | (W.known_ids(cur_target) if inbox else set())
        if eid in ids:
            k = 2
            while f"{eid}-{k}" in ids:
                k += 1
            raise AppendError(f"id {eid} already exists; use {eid}-{k}")
        sups = W.supersedes(lines)
        missing = [t for t in sups if t not in ids]
        if missing:
            raise AppendError(f"supersedes unknown id(s): {', '.join(missing)}")

        sep = "" if (not cur_target or cur_target.endswith("\n\n")) else ("\n" if cur_target.endswith("\n") else "\n\n")
        block = sep + cleaned + "\n"
        if dry_run:
            return eid, warns, sups

        with open(target_path, "a", encoding="utf-8") as f:
            f.write(block)
            f.flush()
            os.fsync(f.fileno())

    return eid, warns, sups
