"""Atomic flock-locked append and supersede operations on log.md enforcing Two-Voice format."""
from __future__ import annotations

import fcntl
import os
import re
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


def supersede_entry(
    brain_dir: Path,
    target_id: str,
    *,
    replacement_entry: str | None = None,
    dry_run: bool = False,
) -> dict:
    """Atomically mark an active log.md entry status: superseded, optionally appending its replacement."""
    tid = target_id.strip()
    if not tid:
        raise AppendError("target_id is required")

    log_path = brain_dir / "log.md"
    lock_path = brain_dir / "log.md.lock"
    if not log_path.is_file():
        raise AppendError(f"log.md not found at {log_path}")

    rep_eid: str | None = None
    rep_warns: list[str] = []
    rep_cleaned = (replacement_entry or "").strip("\n")
    if rep_cleaned.strip():
        if not rep_cleaned.lstrip().startswith("### "):
            raise AppendError("replacement_entry must start with '### YYYY-MM-DD-slug · headline'")
        ents = W.entries(rep_cleaned)
        if len(ents) != 1:
            raise AppendError(f"replacement_entry must contain exactly one heading (found {len(ents)})")
        rep_eid, rn, rlines = ents[0]
        probs = W.check_entry(rep_eid, rn, rlines, require_read_label=True)
        probs += W.money(rlines, rep_eid or f"line {rn}", W.meta(rlines))
        hard = [p for p in probs if "tolerated" not in p]
        rep_warns = [p for p in probs if p not in hard]
        if hard:
            raise AppendError("; ".join(hard))
        if tid not in W.supersedes(rlines):
            raise AppendError(f"replacement_entry 'by:' line must cite 'supersedes: {tid}'")
        assert rep_eid is not None

    with open(lock_path, "a", encoding="utf-8") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        raw_log = log_path.read_text(encoding="utf-8")
        log_lines = raw_log.splitlines()
        all_ids = W.known_ids(raw_log)
        if tid not in all_ids:
            raise AppendError(f"unknown target_id: {tid}")
        if rep_eid is not None and rep_eid in all_ids:
            k = 2
            while f"{rep_eid}-{k}" in all_ids:
                k += 1
            raise AppendError(f"replacement id {rep_eid} already exists; use {rep_eid}-{k}")

        found_entry = False
        flipped_line = False
        cur_id: str | None = None
        for idx, line in enumerate(log_lines):
            if line.startswith("### "):
                cur_id = W.head_id(line)
                if cur_id == tid:
                    found_entry = True
                continue
            if cur_id == tid and line.startswith("meta: "):
                if re.search(r"\bstatus:\s*superseded\b", line):
                    raise AppendError(f"{tid} is already status: superseded")
                if re.search(r"\bstatus:\s*active\b", line):
                    log_lines[idx] = re.sub(r"\bstatus:\s*active\b", "status: superseded", line, count=1)
                else:
                    log_lines[idx] = line.rstrip() + " · status: superseded"
                flipped_line = True
                break

        if not found_entry or not flipped_line:
            raise AppendError(f"could not locate active meta: line for {tid}")

        new_text = "\n".join(log_lines) + "\n"
        if rep_cleaned.strip():
            sep = "" if new_text.endswith("\n\n") else "\n"
            new_text = new_text + sep + rep_cleaned + "\n"

        if not dry_run:
            tmp = log_path.with_suffix(".md.tmp")
            tmp.write_text(new_text, encoding="utf-8")
            with open(tmp, "r+", encoding="utf-8") as f:
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, log_path)

    return {
        "superseded_id": tid,
        "replacement_id": rep_eid,
        "warnings": rep_warns,
        "dry_run": dry_run,
    }
