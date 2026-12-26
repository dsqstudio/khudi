"""Atomic flock-locked append and supersede operations on log.md enforcing Two-Voice format."""
from __future__ import annotations

import datetime
import fcntl
import os
import re
import secrets
import sqlite3
from pathlib import Path

from . import wisdoms as W
from .converge import like
from .people import PeopleError, find_dnc_hits


class AppendError(Exception):
    """Raised when an entry fails validation or clashes on id."""


_EXTRA_SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("PEM/private key", re.compile(r"-----BEGIN [A-Z ]*(PRIVATE KEY|CERTIFICATE)")),
    ("API key/token", re.compile(r"\b(?:sk|pk|rk)-[A-Za-z0-9_-]{16,}|\bAKIA[0-9A-Z]{16}\b|\bgh[pousr]_[A-Za-z0-9]{20,}|\bxox[abpr]-[A-Za-z0-9-]{10,}|\btskey-[A-Za-z0-9-]{10,}")),
    ("credential", re.compile(r"(?i)\b(?:api[_ -]?key|secret|password|passwd|passcode|token|otp|pin)\b\s*(?:[:=]|\bis\b)\s*(?=\S*[\d!@#$%^&*])\S{4,}|\b(?:password|passwd|passcode|secret|api[_ -]?key)\b\s*[:=]\s*\S{4,}")),
    ("bank account", re.compile(r"(?i)\bBSB\b|\b\d{3}-\d{3}\s+\d{5,10}\b|\b(?:acct|account)\s*(?:no\.?|number|#)?\s*[:#]?\s*\d{6,}|\bIBAN\b|\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b")),
)
_CARD_CAND_RE = re.compile(r"\b(?:\d[ -]?){12,18}\d\b")


def _luhn(digits: str) -> bool:
    s = 0
    alt = False
    for c in reversed(digits):
        n = int(c) * (2 if alt else 1)
        s += n - 9 if n > 9 else n
        alt = not alt
    return s % 10 == 0


def check_privacy_and_secrets(brain_dir: Path, text: str) -> list[str]:
    """Return list of privacy/secret/PAN/DNC violations found in entry text."""
    hits: list[str] = []
    fence = False
    stripped_lines: list[str] = []
    for raw in text.splitlines():
        if raw.startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        stripped_lines.append(W.CODE_SPAN.sub("", raw))
    prose = "\n".join(stripped_lines)

    if W.SECRET_RE.search(prose):
        hits.append("possible secret or API token")
    for label, rx in _EXTRA_SECRET_PATTERNS:
        if rx.search(prose) and label not in hits:
            hits.append(label)
    if W.PAN_RE.search(prose) or any(_luhn(re.sub(r"\D", "", m)) for m in _CARD_CAND_RE.findall(prose)):
        hits.append("possible card/account number")
    try:
        dnc_hits = find_dnc_hits(brain_dir, text)
    except (PeopleError, sqlite3.Error) as exc:  # without the do-not-contact list, refuse rather than risk logging someone on it
        raise AppendError(f"cannot check the do-not-contact list. {exc}") from exc
    if dnc_hits:
        hits.append(f"do-not-contact identifier matched ({len(dnc_hits)} hit(s))")
    return list(dict.fromkeys(hits))


KINDS = ("rule", "taste", "decision", "wisdom")


def remember(
    brain_dir: Path,
    quote: str,
    call: str,
    *,
    kind: str = "taste",
    topic: str = "global",
    read: str = "",
    scope: str = "global",
    by: str = "agent",
    source: str = "chat",
    supersedes: str = "",
    dry_run: bool = False,
    inbox: str | None = None,
    money: str = "",
    did: str = "",
    cause: str = "",
    next_time: str = "",
    app: str = "",
    model: str = "",
) -> tuple[str, list[str], list[str]]:
    """Build a Two-Voice entry from its parts and append it. Returns the same as append_entry.

    The user's side is the quote and the call. The AI's side comes after it: what it had done, why, how it reads the
    words, and what it will do before the next such task.
    """

    def flat(text: str) -> str:
        return " ".join(text.replace("·", "-").split())

    # Only metadata needs its separators escaped. Keep the wording and punctuation of the evidence.
    words, call_line = " ".join(quote.splitlines()).strip(), flat(call)
    if not words or not (call_line or flat(did)):
        raise AppendError("give the user's exact words and either --call or --did (what happened)")
    if not call_line or call_line == W.CASE_ONLY:
        if not flat(did):
            raise AppendError("give --did to keep a case without a standing instruction")
        if supersedes.strip() or kind != "taste" or flat(next_time):
            raise AppendError("give --call before setting a kind, replacing an entry or prescribing a next step")
        kind, call_line = "decision", W.CASE_ONLY
    if kind not in KINDS:
        raise AppendError(f"kind must be one of: {', '.join(KINDS)}")
    topics = [t for t in (re.sub(r"[^a-z0-9-]+", "-", x.strip().lower()).strip("-") for x in topic.split(",")) if t] or ["global"]
    if flat(did) and "correction" not in topics:
        tags = [*topics, "correction"]  # search gives these more weight
    else:
        tags = topics
    slug = "-".join(re.findall(r"[a-z0-9]+", call_line.lower())[:6]) or "note"
    if call_line == W.CASE_ONLY or inbox:
        slug = ("case" if call_line == W.CASE_ONLY else slug) + "-" + secrets.token_hex(6)
    base = f"{datetime.date.today().isoformat()}-{slug}"
    title = call_line if len(call_line) <= 70 else call_line[:67].rsplit(" ", 1)[0] + "..."
    for n in range(1, 50):
        eid = base if n == 1 else f"{base}-{n}"
        prov = "".join(f" · {k}: {flat(v)}" for k, v in (("app", app), ("model", model)) if flat(v))
        lines = [
            f"### {eid} · {title}",
            f"meta: {kind} · task: {', '.join(topics)} · scope: {flat(scope) or 'global'} · lanes: all · tags: {', '.join(tags)} · people: — · status: active{' · money: ' + flat(money) if money.strip() else ''}",
            f"by: {flat(by)} · source: {flat(source)}{prov} · supersedes: {supersedes.strip() or '—'}",
            f'> "{words}" — User',
            f"**Call:** {call_line}",
        ]
        if any(flat(x) for x in (read, did, cause, next_time)):
            lines.append(f"**Read:** *Agent's read — interpretation, not the user's words.* {flat(read)}".rstrip())
        lines += [f"**{name}:** {flat(x)}" for name, x in (("Did", did), ("Cause", cause), ("Next time", next_time)) if flat(x)]
        text = "\n".join(lines)
        try:
            if supersedes.strip() and not inbox:
                res = supersede_entry(brain_dir, supersedes, replacement_entry=text, dry_run=dry_run)
                return eid, res["warnings"], [res["superseded_id"]]
            near = like(brain_dir, call_line, flat(scope) or "global")
            eid, warns, sups = append_entry(brain_dir, text, dry_run=dry_run, inbox=inbox)
            if near:
                warns = [*warns, f"{near} says nearly the same. Compare the circumstances. Keep distinct cases, even if the same advice fits both."]
            return eid, warns, sups
        except AppendError as exc:
            if "already exists" not in str(exc):
                raise
    raise AppendError(f"too many entries called {base} today")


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
    privacy_hits = check_privacy_and_secrets(brain_dir, cleaned)
    if privacy_hits:
        probs.append(f"{eid or f'line {n}'}: privacy/secret gate blocked ({', '.join(privacy_hits)})")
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
        privacy_hits = check_privacy_and_secrets(brain_dir, rep_cleaned)
        if privacy_hits:
            probs.append(f"{rep_eid or f'line {rn}'}: privacy/secret gate blocked ({', '.join(privacy_hits)})")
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


def _split_inbox(text: str) -> tuple[list[str], list[list[str]], list[str]]:
    """Split an inbox-<host>.md file into (header_lines, entry_blocks, stray_lines)."""
    lines = text.splitlines()
    first = next((k for k, l in enumerate(lines) if l.startswith("### ")), len(lines))
    hdr = [l for l in lines[:first] if not l.strip() or l.startswith("# ") or l.strip().startswith(("<!--", "-->"))]
    stray = [l for l in lines[:first] if l not in hdr]
    ents: list[list[str]] = []
    cur: list[str] | None = None
    for l in lines[first:]:
        if l.startswith("### "):
            cur = [l]
            ents.append(cur)
        elif cur is not None:
            cur.append(l)
    for e in ents:
        while e and not e[-1].strip():
            e.pop()
    return hdr, ents, stray


def merge_inboxes(brain_dir: Path, *, check_only: bool = False) -> dict:
    """Safely merge multi-host inbox-*.md entries into log.md with privacy/DNC checks and prefix immutability."""
    log_path = brain_dir / "log.md"
    messages: list[str] = []
    inboxes_seen: list[str] = []
    if not log_path.is_file():
        messages.append(f"ERROR {log_path} missing")
        return {
            "merged": 0,
            "would_merge": 0,
            "skipped": 0,
            "errors": 1,
            "inboxes": inboxes_seen,
            "messages": messages,
        }

    merged = would = skipped = errors = 0
    for ib in sorted(brain_dir.glob("inbox-*.md")):
        if not ib.is_file():
            continue
        inboxes_seen.append(ib.name)
        host = ib.name[len("inbox-") : -3]
        raw = ib.read_text(encoding="utf-8", errors="replace")
        hdr, ents, stray = _split_inbox(raw)
        if stray:
            messages.append(f"WARN {ib.name}: {len(stray)} line(s) of text outside an entry kept in inbox")
        if not ents:
            continue

        keep: list[list[str]] | None = []
        for e in ents:
            body = "\n".join(e)
            head = e[0][:80]
            old_log = log_path.read_text(encoding="utf-8", errors="replace")
            if body in old_log:
                messages.append(f"{ib.name}: already in log.md, clearing: {head}")
                continue

            priv = check_privacy_and_secrets(brain_dir, body)
            if priv:
                messages.append(f"WARN {ib.name}: skipped ({', '.join(priv)}), fix by hand: {head}")
                assert keep is not None
                keep.append(e)
                skipped += 1
                continue

            stamp = datetime.datetime.now().astimezone().isoformat(timespec="minutes")
            block = body + f"\nvia: inbox-{host} merged {stamp}\n"
            try:
                append_entry(brain_dir, block, dry_run=check_only, require_read_label=False)
            except AppendError as exc:
                messages.append(f"WARN {ib.name}: skipped ({exc}): {head}")
                assert keep is not None
                keep.append(e)
                skipped += 1
                continue

            if check_only:
                messages.append(f"{ib.name}: would merge {head}")
                would += 1
                continue

            new_log = log_path.read_text(encoding="utf-8", errors="replace")
            if not new_log.startswith(old_log) or body not in new_log[len(old_log) :]:
                messages.append(f"ERROR verify failed after appending {head}; inbox left untouched")
                errors += 1
                keep = None
                break
            messages.append(f"{ib.name}: merged {head}")
            merged += 1

        if check_only or keep is None:
            continue
        if ib.read_text(encoding="utf-8", errors="replace") != raw:
            messages.append(f"WARN {ib.name} changed during merge; not truncated (next run dedupes)")
            continue
        rest = "\n".join(hdr + stray).rstrip("\n")
        rest = (rest + "\n" if rest else "") + "".join("\n" + "\n".join(e) + "\n" for e in keep)
        tmp = ib.with_suffix(".md.tmp")
        tmp.write_text(rest, encoding="utf-8")
        with open(tmp, "r+", encoding="utf-8") as f:
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, ib)

    return {
        "merged": merged,
        "would_merge": would,
        "skipped": skipped,
        "errors": errors,
        "inboxes": inboxes_seen,
        "messages": messages,
    }
