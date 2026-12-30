"""Local playbook checks. The caller holds the brain's writer lock for every edit."""
from __future__ import annotations

import datetime
import hashlib
import json
import re
import sqlite3
import tempfile
from pathlib import Path

from . import wisdoms as W
from .config import atomic_write
from .people import PeopleError, scrub_dnc_text
from .session import load_session
from .store import (
    SQLiteFTSStore, playbook_blocks, playbook_ids, playbook_issue, playbook_slug, playbook_sources, sync_from_brain,
)


def revision(*parts: str) -> str:
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode()).hexdigest()[:24]


def _read(path: Path) -> str:
    # Retain CRLF, whitespace and the final newline of every unrelated line.
    return path.read_bytes().decode() if path.exists() else ""


def _visible(brain: Path, text: str) -> bool:
    try:
        return scrub_dnc_text(brain, text, strict=True) == text
    except (PeopleError, sqlite3.Error) as exc:
        raise ValueError("Cannot check blocked contacts. Preview withheld.") from exc


def _wording(row: str) -> str:
    text = re.sub(r"\((?:from|overrules):[^)]*\)", "", row, flags=re.I)
    return " ".join(re.findall(r"\w+", W.CITE.sub("", text).casefold()))


def _refusals(brain: Path):
    for row in _read(brain / "dreams.md").splitlines():
        if row.startswith("- Withdrawn from "):
            _, marker, text = row.partition("Do not infer this again. ")
            if marker:
                yield set(playbook_ids(text)), _wording(text)


def check_proposal(brain: Path, row: str, ids: list[str], confirmed: bool) -> None:
    cases = playbook_sources(brain)
    if issue := playbook_issue(row, cases):
        raise ValueError(issue)
    proposed = set(ids)
    if set(playbook_ids(row)) != proposed or not proposed <= cases.keys():
        raise ValueError("Use only the supplied active, global cases as sources.")
    if not _visible(brain, row) or any(not _visible(brain, cases[i].body) for i in ids):
        raise ValueError("This line or its evidence contains a blocked contact.")
    if len(proposed) < 2 and cases[ids[0]].entry_type != "rule":
        raise ValueError("A playbook line needs two distinct cases or one explicit rule.")
    wording = _wording(row)
    for refused, prior in _refusals(brain):
        if (refused & proposed or wording == prior) and (not confirmed or not proposed - refused):
            raise ValueError("The person withdrew guidance based on these cases. Reopen only with new evidence and their explicit approval.")


def withdraw(brain: Path, topic: str, line_id: str, expected: str, confirmed: bool, dry_run: bool) -> dict:
    """Select one complete line, never a substring. No confirmation means preview."""
    book, journal = brain / "playbooks.md", brain / "dreams.md"
    if not re.fullmatch(r"[a-z0-9-]+", topic):
        raise ValueError("Give the exact topic name.")
    if book.is_symlink() or journal.is_symlink():
        raise ValueError("Review linked playbooks or Dream notes at their source.")
    old = _read(book)
    lines = old.splitlines(keepends=True)
    key = str(brain.resolve())
    log = _read(brain / "log.md")
    version = revision(key, topic, old, log)
    cases = playbook_sources(brain)
    options, manual = [], []
    here = False
    for n, raw in playbook_blocks(old):
        line = raw.rstrip("\r\n")
        if line.startswith("## "):
            here = playbook_slug(line[3:]) == topic
            continue
        if not here or not line.strip() or playbook_issue(line, cases) or not _visible(brain, line):
            continue
        ids = playbook_ids(line)
        if not ids or not line.startswith("- "):
            manual.append(f"playbooks.md:{n + 1}")
            continue
        options.append((n, {"line_id": revision(key, topic, raw), "text": line, "sources": ids}))
    effect = "Only the selected interpretation will go. The original cases and any independent instructions remain available."
    if not confirmed or dry_run:
        if not confirmed and (expected or line_id) and not dry_run:
            raise ValueError("Review the preview and confirm the exact line before withdrawing it.")
        return {"topic": topic, "expected": version, "lines": [item for _, item in options],
                "review_manually": manual, "effect": effect}
    if not line_id or not expected:
        raise ValueError("Preview the topic first and supply both line_id and expected.")
    matches = [(n, item) for n, item in options if item["line_id"] == line_id]
    if version != expected or len(matches) != 1:
        raise ValueError("The preview is stale, missing or ambiguous. Nothing changed. Preview the topic again.")
    n, item = matches[0]
    text = " ".join(item["text"][2:].split())
    record = f"- Withdrawn from {topic} [{line_id}] on {datetime.date.today()}. Do not infer this again. {text}"
    notes = _read(journal)
    if _read(book) != old or _read(brain / "log.md") != log:
        raise ValueError("The sources changed. Preview the topic again.")
    # Save the objection first. If replacement fails, a retry must not add it twice.
    if not any(row.startswith(f"- Withdrawn from {topic} [{line_id}] ") for row in notes.splitlines()):
        title = "## Withdrawn guidance"
        header = re.search(r"(?m)^## Withdrawn guidance[ \t]*\r?$", notes)
        if header:
            updated = notes[:header.end()] + "\n" + record + notes[header.end():]
        else:
            updated = notes.rstrip() + f"\n\n{title}\n{record}\n"
        atomic_write(journal, updated, private=True)
    try:
        if _read(book) != old or _read(brain / "log.md") != log:
            raise ValueError("Objection saved. The playbook or its evidence changed. Check the active line again.")
        del lines[n:n + len(item["text"].splitlines())]
        atomic_write(book, "".join(lines), private=True)
    except OSError as exc:
        raise ValueError("Objection saved, but the line could still be active. Check permissions and preview again.") from exc
    return {"withdrawn": line_id, "topic": topic, "effect": "Original cases and independent instructions remain. Check in a fresh chat."}


def probe(brain: Path, proposed: str, text: str, ids: list[str], queries: list[str]) -> dict:
    """Compare personal text retrieval in disposable indexes without running an AI."""
    from .repo import run_dual_recall

    if not 2 <= len(queries) <= 6 or any(not q.strip() or len(q) > 500 for q in queries):
        raise ValueError("Give two to six short requests, including an exception.")
    with tempfile.TemporaryDirectory(prefix="khudi-lookup-") as tmp:
        root = Path(tmp)
        for name in ("log.md", "WISDOM.md", "index.md"):
            if (brain / name).is_file():
                (root / name).write_bytes((brain / name).read_bytes())
        results = {}
        for arm, book in (("before", _read(brain / "playbooks.md")), ("proposed", proposed)):
            (root / "playbooks.md").write_text(book, encoding="utf-8")
            db = SQLiteFTSStore(root / f"{arm}.sqlite")
            try:
                sync_from_brain(db, root)
                results[arm] = []
                for q in queries:
                    body, shown, _ = run_dual_recall(db, root, None, q, load_session(""), scope="global", limit=8)
                    results[arm].append({"line_found": text in body, "source_found": bool(set(shown) & set(ids))})
            finally:
                db.close()
        return results
