"""Eight optional starting principles. A new brain is empty; the user picks any they agree with."""
from __future__ import annotations

import re
from pathlib import Path

from . import wisdoms as W
from .append import AppendError, append_entry
from .config import data_root

PREFIX = "2026-01-01-starter-"


def _load() -> dict[str, dict[str, str]]:
    """Return {short name: {title, principle, entry}} from the files shipped with the setup skill."""
    src = data_root() / "core" / "setup" / "starters"
    out: dict[str, dict[str, str]] = {}
    for eid, _, lines in W.entries((src / "log.md").read_text(encoding="utf-8")):
        if eid and eid.startswith(PREFIX):
            out[eid[len(PREFIX) :]] = {"entry": "\n".join(lines).strip()}
    for block in re.split(r"(?m)^(?=\d+\. )", (src / "WISDOM.md").read_text(encoding="utf-8"))[1:]:
        m = re.search(rf"{PREFIX}([a-z0-9-]+)", block)
        if m and m.group(1) in out:
            text = re.sub(r"^\d+\. ", "", block.strip())
            title = re.match(r"\*\*(.+?)\*\*\s*(.*?)\s*\(from:", text, re.S)
            out[m.group(1)].update(principle=text, title=title.group(1) if title else m.group(1), why=title.group(2) if title else "")
    return {k: v for k, v in out.items() if "principle" in v}


def starter_list() -> list[tuple[str, str, str]]:
    """Return [(short name, principle, detail)] in their shipped order."""
    return [(k, v["title"], v["why"]) for k, v in _load().items()]


def add_starters(brain_dir: Path, names: list[str]) -> list[str]:
    """Add the chosen starters (or 'all') to log.md, WISDOM.md, and index.md. Ones already there are skipped."""
    have = _load()
    chosen = list(have) if names == ["all"] else names
    unknown = [n for n in chosen if n not in have]
    if unknown:
        raise AppendError(f"no starter called {', '.join(unknown)}. Choose from: {', '.join(have)}")
    wisdom = brain_dir / "WISDOM.md"
    index = brain_dir / "index.md"
    added: list[str] = []
    for name in chosen:
        eid = PREFIX + name
        if re.search(rf"(?m)^### {re.escape(eid)}\b", (brain_dir / "log.md").read_text(encoding="utf-8")):
            continue
        append_entry(brain_dir, have[name]["entry"], require_read_label=False)
        text = wisdom.read_text(encoding="utf-8").rstrip()
        number = len(W.cited_lines("WISDOM.md", text)) + 1
        wisdom.write_text(f"{text}\n{'' if number > 1 else chr(10)}{number}. {have[name]['principle']}\n", encoding="utf-8")
        added.append(eid)
    if added:
        text = index.read_text(encoding="utf-8").rstrip()
        index.write_text(f"{text}\n\n## Starters\n- **starters**: {', '.join(added)}\n", encoding="utf-8")
    return [a[len(PREFIX) :] for a in added]
