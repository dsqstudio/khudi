"""Small, checked edits to playbooks.md, WISDOM.md, index.md, and dreams.md, for AI apps that cannot edit files."""
from __future__ import annotations

import datetime
import fcntl
import json
import os
import re
import shutil
from pathlib import Path

from . import playbooks, wisdoms as W
from .append import AppendError, check_privacy_and_secrets

SUGGESTED = "Suggestions"
ACTIONS = ("playbook", "withdraw", "suggest", "settle", "principle", "index", "dream_note")


def _write(path: Path, text: str) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text.rstrip("\n") + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _active(brain_dir: Path) -> dict[str, dict[str, str]]:
    text = (brain_dir / "log.md").read_text(encoding="utf-8")
    return {eid: m for eid, _, lines in W.entries(text) if eid and (m := W.meta(lines) or {}).get("status") != "superseded"}


def _under(text: str, heading: str, line: str) -> str:
    """Add a line at the end of one `## heading` section, making the section if needed."""
    m = re.search(rf"(?m)^## {re.escape(heading)}[ \t]*$", text)
    if not m:
        return f"{text.rstrip()}\n\n## {heading}\n{line}\n"
    nxt = re.search(r"(?m)^## ", text[m.end() :])
    end = m.end() + nxt.start() if nxt else len(text)
    return f"{text[:end].rstrip()}\n{line}\n{chr(10) if nxt else ''}{text[end:]}"


def _settle(brain_dir: Path, match, *, dry_run: bool) -> int:
    """Take answered lines off the list of suggested principles."""
    path = brain_dir / "dreams.md"
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    m = re.search(rf"(?ms)^## {SUGGESTED}[ \t]*\n(.*?)(?=^## |\Z)", text)
    lines = m.group(1).splitlines(keepends=True) if m else []
    kept = [x for x in lines if not (x.startswith("- ") and match(x))]
    if m and len(kept) < len(lines) and not dry_run:
        _write(path, text[: m.start(1)] + "".join(kept) + text[m.end(1) :])
    return len(lines) - len(kept)


def curate(
    brain_dir: Path,
    action: str,
    *,
    text: str = "",
    topic: str = "",
    skill: str = "",
    limits: str = "",
    counterexample: str = "",
    sources: list[str] | None = None,
    user_confirmed: bool = False,
    dry_run: bool = False,
    line_id: str = "",
    expected: str = "",
    checks: list[str] | None = None,
) -> str:
    """Make one edit and return what was done. Raises AppendError with the reason when it is refused."""
    edge = [(k, " ".join(v.split())) for k, v in (("Limits", limits), ("Counterexample", counterexample)) if v.strip()]
    line, ids = " ".join(text.split()), [s.strip() for s in sources or [] if s.strip()]
    if not (brain_dir / "log.md").is_file():
        raise AppendError("there is no brain yet")
    with open(brain_dir / "log.md.lock", "a", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if action == "withdraw":
            try:
                result = playbooks.withdraw(brain_dir, topic, line_id, expected, user_confirmed, dry_run)
            except (ValueError, OSError) as exc:
                raise AppendError(str(exc)) from exc
            return json.dumps(result, indent=2, ensure_ascii=False)
        if checks is not None and (action != "playbook" or not dry_run):
            raise AppendError("Lookup checks are for playbook previews only. Set dry_run=true.")
        active = _active(brain_dir)
        if action in ("playbook", "principle", "suggest"):
            if not line:
                raise AppendError("'text' is required")
            missing = [i for i in ids if i not in active]
            if missing or not ids:
                raise AppendError(f"'sources' must name active log entries. Not found: {', '.join(missing) or 'none were given'}")
        elif action in ("dream_note", "settle") and not line:
            raise AppendError("'text' is required")
        if line and (hits := check_privacy_and_secrets(brain_dir, " ".join([text, limits, counterexample]))):
            raise AppendError(f"not written: {', '.join(hits)}")

        if action == "playbook":
            slug = re.sub(r"[^a-z0-9-]+", "-", topic.lower()).strip("-")
            if not slug:
                raise AppendError("'topic' is required")
            path = brain_dir / "playbooks.md"
            old = path.read_text(encoding="utf-8") if path.is_file() else "# Topic Playbooks (L1)\n"
            if len(W.sections(old).get(slug, [])) >= W.L1_MAX:
                raise AppendError(f"'{slug}' already has {W.L1_MAX} lines. Merge two of them first")
            row = f"- {line} (from: {', '.join(ids)})"
            try:
                playbooks.check_proposal(brain_dir, slug, row, ids, user_confirmed)
                if row in W.sections(old).get(slug, []):
                    return "already in the playbook, nothing changed"
                new, done = _under(old, slug, row), f"added to playbook '{slug}'"
                if checks is not None:
                    result = playbooks.probe(brain_dir, new, line, ids, checks)
                    return json.dumps(result, indent=2)
            except (ValueError, OSError) as exc:
                raise AppendError(str(exc)) from exc
        elif action == "suggest":
            path = brain_dir / "dreams.md"
            old = path.read_text(encoding="utf-8") if path.is_file() else "# Dreams\n"
            if skill.strip():  # about one skill, not about the user
                line = f"skill {skill.strip().removeprefix('khudi-')}: {line}"
            line += "".join(f" {k}: {v}" for k, v in edge)
            new, done = _under(old, SUGGESTED, f"- {line} (from: {', '.join(ids)})"), "saved in dreams.md for review on request"
        elif action == "settle":
            if not (n := _settle(brain_dir, lambda x: line.lower() in x.lower(), dry_run=dry_run)):
                raise AppendError("no waiting suggestion contains that text")
            return f"took {n} suggestion{'s' * (n > 1)} off the list"
        elif action == "principle":
            if not user_confirmed:
                raise AppendError("only the user changes their principles. Leave the suggestion in dreams.md unless they explicitly approve it (user_confirmed=true)")
            path = brain_dir / "WISDOM.md"
            old = path.read_text(encoding="utf-8") if path.is_file() else "# Core Principles (L0)\n"
            n = len(W.cited_lines("WISDOM.md", old))
            if n >= W.L0_MAX:
                raise AppendError(f"there are already {W.L0_MAX} principles. Agree with the user which one to sharpen or let go")
            new, done = f"{old.rstrip()}\n{'' if n else chr(10)}{n + 1}. {line} (from: {', '.join(ids)})" + "".join(f"\n   - **{k}:** {v}" for k, v in edge), f"added principle {n + 1}"
        elif action == "index":
            path = brain_dir / "index.md"
            old = new = path.read_text(encoding="utf-8") if path.is_file() else "# Index\n"
            todo = [i for i in active if i not in old]
            for eid in todo:
                for key, heading in (("tags", "By tag"), ("task", "By topic"), ("people", "By person")):
                    for word in [w.strip() for w in active[eid].get(key, "").split(",") if w.strip() and w.strip() != "—"]:
                        # Only within this section: a topic and a tag often share a name
                        part = re.search(rf"(?ms)^## {heading}[ \t]*$.*?(?=^## |\Z)", new)
                        row = re.compile(rf"(?m)^- \*\*{re.escape(word)}\*\*: .*$").search(new, part.start(), part.end()) if part else None
                        new = new[: row.end()] + f", {eid}" + new[row.end() :] if row and eid not in row.group(0) else (new if row else _under(new, heading, f"- **{word}**: {eid}"))
            done = f"indexed {len(todo)} entries"
        elif action == "dream_note":
            path = brain_dir / "dreams.md"
            old = path.read_text(encoding="utf-8") if path.is_file() else "# Dreams\n"
            new, done = f"{old.rstrip()}\n\n## {datetime.date.today().isoformat()}\n{text.strip()}", "noted in dreams.md"
        else:
            raise AppendError(f"action must be one of: {', '.join(ACTIONS)}")
        if dry_run:
            return f"dry run ok, nothing written: would be {done}"
        if action == "principle" and path.is_file():
            shutil.copy2(path, path.with_name(f"WISDOM.md.bak-{datetime.datetime.now():%Y%m%d-%H%M%S}"))
        if new != old:
            _write(path, new)
        if action == "principle":
            _settle(brain_dir, lambda x: all(i in x for i in ids), dry_run=False)
    return done
