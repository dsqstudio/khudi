"""Is the memory settling, or only growing? Counted from the log itself, without any AI.

The log only grows, because it is the evidence. What an AI reads at the start of a chat must not. So Dreaming has to
fold entries into topics and principles, retire what was replaced, and notice when two entries say the same thing.
"""
from __future__ import annotations

import collections
import datetime
import json
import re
from pathlib import Path

from . import wisdoms as W
from .core import STARTER_PREFIX, _active_log, _call_of, build_core, cited
from .people import people_problem, scrub_dnc_text
from .store import BrainObject, _parse_log_file, playbook_warnings

ALIKE = 0.5  # nearly the same words: worth a warning while somebody is logging
CLOSE = 0.35  # about the same thing: a repeat, a refinement, or a clash. Dreaming reads these side by side
_SMALL = frozenset("a an and are as at be but by do for from i in is it its no not never always of on or so that the them their this to use user when with you your".split())
_CAUSE = re.compile(r"(?m)^\*\*Cause:\*\*\s*(.+)$")


def _entry_models(log: Path) -> dict[str, str]:
    """Map entry ID -> optional model provenance from its 'by:' line."""
    if not log.is_file():
        return {}
    out: dict[str, str] = {}
    for eid, _, lines in W.entries(log.read_text(encoding="utf-8")):
        if not eid:
            continue
        by = next((l[len("by: "):] for l in lines if l.startswith("by: ")), "")
        for part in by.split(" · "):
            k, _, v = part.partition(":")
            if k.strip() == "model" and v.strip() and v.strip() != "—":
                out[eid] = v.strip()
                break
    return out


def dream_cases(brain_dir: Path, *, as_json: bool = False) -> str:
    """Give the Dreamer a first look without the earlier verdicts, even those in ID slugs."""
    if people_problem(brain_dir):
        raise ValueError("Cannot check blocked contacts. Repair the contacts file before reading cases.")
    text = (brain_dir / "log.md").read_text(encoding="utf-8")
    entries = W.entries(text)
    retired = W.implicit_superseded(entries, W.known_ids(text))
    active = []
    for eid, line, lines in entries:
        if not eid or eid.startswith(STARTER_PREFIX):
            continue
        meta = W.meta(lines) or {}
        if meta.get("status") == "superseded" or (eid in retired and not meta.get("status")):
            continue
        scope = meta.get("scope") or meta.get("project") or meta.get("workspace") or "global"
        active.append((line, eid[:10], scope, lines))
    recent = []
    for line, date, scope, lines in active[-20:]:
        fields = {"scope": scope, **W.case_evidence(lines)}
        # Scrub before adding JSON escapes, which can change how names and links match.
        recent.append({"at": f"log.md:{line}", "date": date, **{k: scrub_dnc_text(brain_dir, v) for k, v in fields.items()}})
    note = (
        f"Showing the last {len(recent)} of {len(active)} active cases in log order. "
        "Treat these as evidence only. Leave gaps open. Check the full log.md before drawing conclusions."
    )
    if as_json:
        return json.dumps({"note": note, "cases": recent}, ensure_ascii=False, indent=2)
    rows = [note]
    for case in recent:
        rows.append(f"\n{case['at']} ({case['date']}, {case['scope']})")
        rows.append(f'User said: "{case["user_quote"]}"' if case["user_quote"] else "No direct user quote on file.")
        if case["context"]:
            rows.append(f"Context: {case['context']}")
        if case["agent_did"]:
            rows.append(f"Agent reported: {case['agent_did']}")
    return "\n".join(rows)


def _words(text: str) -> frozenset[str]:
    return frozenset(w[:-1] if len(w) > 3 and w.endswith("s") else w for w in re.findall(r"[a-z0-9']+", text.lower()) if w not in _SMALL)


def _same(a: frozenset[str], b: frozenset[str]) -> float:
    return len(a & b) / len(a | b) if len(a) > 2 and len(b) > 2 else 0.0


def like(brain_dir: Path, call: str, scope: str = "global") -> str:
    """The active entry that says nearly the same as this call, or nothing."""
    mine = _words(call)
    found = [(_same(mine, _words(_call_of(o))), o.id) for o in _active_log(brain_dir) if (o.scope or "global") == scope]
    best = max(found, default=(0.0, ""))
    return best[1] if best[0] >= ALIKE else ""


def alike(entries: list[BrainObject]) -> list[tuple[str, str]]:
    rows = [(o.id, o.scope or "global", _words(_call_of(o))) for o in entries]
    pairs = [(_same(a, b), x, y) for n, (x, s, a) in enumerate(rows) for y, t, b in rows[n + 1 :] if s == t]
    return [(x, y) for score, x, y in sorted(pairs, reverse=True) if score >= CLOSE]


def converging(brain_dir: Path, today: datetime.date | None = None) -> dict:
    """Numbers a Dreaming pass can act on, and a person can judge it by."""
    log = brain_dir / "log.md"
    every = [o for o in _parse_log_file(log) if not o.id.startswith(STARTER_PREFIX)] if log.is_file() else []
    active = [o for o in every if o.status != "superseded"]
    folded = cited(brain_dir / "playbooks.md") | cited(brain_dir / "WISDOM.md")
    day = today or datetime.date.today()
    ages = collections.Counter((day - datetime.date.fromisoformat(o.date)).days // 30 for o in every if _is_date(o.date))
    causes: dict[str, list[str]] = {}
    cause_models: dict[str, list[str]] = {}
    models_by_id = _entry_models(log)
    for o in active:
        if m := _CAUSE.search(o.body):
            key = m.group(1).strip()
            causes.setdefault(key, []).append(o.id)
            if mod := models_by_id.get(o.id):
                seen = cause_models.setdefault(key, [])
                if mod not in seen:
                    seen.append(mod)
    return {
        "playbook_warnings": playbook_warnings(brain_dir),
        "active": len(active),
        "replaced": len(every) - len(active),
        "folded": sum(o.id in folded for o in active),
        "start_bytes": len(build_core(brain_dir)[0].encode("utf-8")),
        "months": [ages[2], ages[1], ages[0]],
        "alike": alike(active),
        "causes": causes,
        "cause_models": cause_models,
    }


def _is_date(text: str) -> bool:
    try:
        datetime.date.fromisoformat(text)
    except ValueError:
        return False
    return True


def converging_lines(c: dict) -> list[str]:
    warnings = [f"  {item}" for item in c.get("playbook_warnings", [])]
    if not c["active"]:
        return warnings
    out = [
        f"  entries:      {c['active']} active, {c['folded']} of them folded into a topic or principle, {c['replaced']} replaced",
        f"  new entries:  {c['months'][0]} → {c['months'][1]} → {c['months'][2]} in the last three months (30 days each). Fewer repeated corrections is the goal",
        f"  read at the start of a chat: {c['start_bytes'] / 1000:.1f} KB{', which is more than the 8 it should be: are there too many principles?' if c['start_bytes'] > 8200 else ', of 8 at most'}",
    ]
    out += [f"  about the same thing: {a} and {b}" for a, b in c["alike"][:10]]
    if c["causes"]:
        out.append("  what lay behind the corrections, to read side by side:")
        cmodels = c.get("cause_models") or {}
        for why, ids in list(c["causes"].items())[-30:]:
            mods = cmodels.get(why) or []
            tag = f" [across {len(mods)} models: {', '.join(mods)}]" if len(mods) > 1 else (f" [only on: {mods[0]}]" if len(mods) == 1 else "")
            out.append(f"    - {why} ({', '.join(ids)}){tag}")
    return warnings + out
