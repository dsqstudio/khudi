"""Select the evidence actually sent to an AI, shared by the hook, CLI and MCP."""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import replace
from pathlib import Path

from . import wisdoms as W
from .core import STARTER_PREFIX, _in_scope
from .session import follow_up, subject
from .store import BrainObject, SQLiteFTSStore, SearchHit, format_context

_FROM = re.compile(r"\(from:\s*([^)]*)\)", re.I)
_GUIDANCE = ("wisdom", "playbook")
_MEMORY = (*_GUIDANCE, "log")


def _line(obj: BrainObject, terms: set[str], source: str = "") -> BrainObject | None:
    """Match a single line and its own sources. Never follow an 'overrules' link."""
    lines = obj.body.splitlines() if obj.kind == "playbook" else [obj.body]
    choices = []
    for line in lines:
        ids = W.CITE.findall(" ".join(group.partition(";")[0] for group in _FROM.findall(line)))
        if source and source not in ids:
            continue
        overlap = len(terms.intersection(subject(_FROM.sub("", line))))
        choices.append((overlap, replace(obj, body=line, citations=ids)))
    if not choices:
        return None
    score, best = max(choices, key=lambda x: x[0])
    if len(choices) > 1 and sum(n == score for n, _ in choices) > 1:
        return None  # A topic name alone cannot tell us which line to apply.
    return best


def _has_case_evidence(obj: BrainObject) -> bool:
    lines = obj.body.splitlines()
    if obj.origin == "repo":
        ev = W.shared_case_evidence(lines)
        return bool(
            ev.get("team_quote")
            or ev.get("house_text")
        )
    return bool(W.case_evidence(lines)["user_quote"])


def _pair(
    store: SQLiteFTSStore,
    first: BrainObject,
    terms: set[str],
    scope: str,
    ranked: list[SearchHit],
    exclude_ids: set[str] | None = None,
) -> list[BrainObject]:
    """One hop in either direction. Re-read every ID against the current index."""
    excluded = exclude_ids or set()
    if first.kind == "log":
        lines = [_line(o, terms, first.id) for o in store.citing(first.id) if o.id not in excluded]
        matches = [line for line in lines if line]
        if len(matches) == 1:
            return [first, matches[0]]
        return [first]

    line = _line(first, terms)
    if not line:
        return [first]
    matched = [h.obj.id for h in ranked if h.obj.id in line.citations]
    for eid in dict.fromkeys([*matched, *line.citations]):
        if eid.startswith(STARTER_PREFIX) or eid in excluded:
            continue
        case = store.active(eid)
        if case and case.kind == "log" and _in_scope(case, scope) and _has_case_evidence(case):
            return [line, case]
    return [line]


def recall(
    store: SQLiteFTSStore, brain_dir: Path | None, prompt: str, session: dict, *, scope: str,
    limit: int, task: str | None = None, disabled=(), damped=(), hook: bool = False,
    exclude_ids: set[str] | None = None, budget_bytes: int = 1536, header: str | None = None,
) -> tuple[str, list[str], str]:
    """Return context, IDs that fitted, and a case to revisit on an ambiguous next turn."""
    excluded = set(exclude_ids or ())
    terms = subject(prompt)
    # Resolve a requested skill before dropping conversational words such as "improve".
    skill = None if hook or task else re.fullmatch(
        r"(?:skill\s+)?(?:khudi-)?([a-z0-9][a-z0-9-]*)(?:\s+skill)?", prompt.strip().lower()
    )
    name = skill[1] if skill else ""
    ranked = []
    revisit = False
    previous = None
    if not task and session.get("focus") and session["focus"] not in excluded and follow_up(prompt):
        obj = store.active(session["focus"])
        if obj and _in_scope(obj, scope) and obj.kind in _MEMORY:
            previous = obj
    prior_topics = set(previous.tasks) - {"global"} if previous else set()
    if terms or task or name:
        # A shared project name gives scope, not a reason to pick one case
        # from a whole project. Keep it for a deliberate topic-only lookup.
        if len(terms) > 1:
            terms = [t for t in terms if t != scope.rsplit("/", 1)[-1].lower()]
        ranked = store.search(
            name or " ".join(terms), task=task, scope=scope, limit=max(24, limit),
            seen_ids=set(session["seen_ids"]) | set(damped), recent_ids=set(session["recent_ids"]) | set(damped),
            disabled_skills=disabled, exclude_ids=excluded or None, exclude_kinds={"skill"} if hook else None, for_context=True,
        )
        topics = set(terms) - {"global"}
        frequency = Counter(word for h in ranked if h.obj.kind in _MEMORY for word in h.matched)

        # A single incidental word in a sentence is weak evidence. A named
        # topic, a short lookup or independent matches are better anchors.
        def relevant(h: SearchHit) -> bool:
            o = h.obj
            named = topics.intersection(o.tasks)
            if o.id.startswith(STARTER_PREFIX):
                return False
            if o.kind == "skill":
                return o.tags[:1] == [name] or bool({"skill", "skills"}.intersection(terms))
            if not (terms or task):
                return False
            if (hook and o.id in session["recent_ids"] and not named and o.entry_type != "rule"
                    and not (previous and o.id == previous.id)):
                return False
            if not h.matched - {"time", "next", "new", "first"} and task not in o.tasks:
                return False
            if o.kind not in _MEMORY or task in o.tasks or prior_topics.intersection(o.tasks):
                return True
            # A single, distinctive word may be the only link to an old incident.
            unique = any(len(w) >= 6 and w in topics and frequency[w] == 1 for w in h.matched)
            return bool(named or len(h.matched) >= 2 or len(terms) <= 2 or (unique and not h.cross_scope))

        ranked = [h for h in ranked if relevant(h)]
        # With equal coverage, naming a topic beats a passing reference
        # elsewhere, even if the latter has a workspace or novelty bonus.
        ranked.sort(key=lambda h: (
            not (h.obj.kind == "skill" and h.obj.tags[:1] == [name]),
            h.obj.kind == "skill", h.cross_scope, task not in h.obj.tasks, -len(h.matched),
            not topics.intersection(h.obj.tasks), not prior_topics.intersection(h.obj.tasks),
        ))

    # A short question can add an action without naming a new subject.
    if not ranked and previous and (not terms or (
        len(terms) == 1 and re.search(r"\b(?:should|could|can|would)\s+(?:i|we|you)\b", prompt, re.I)
    )):
        ranked = [SearchHit(previous, 0)]
        revisit = True

    first = ranked[0] if ranked else None
    focus = ""
    if first and first.obj.kind in _MEMORY and _in_scope(first.obj, scope):
        pair = _pair(store, first.obj, set(terms) | first.matched, scope, ranked, exclude_ids=excluded)
        ids = {o.id for o in pair}
        # Keep room for other sources (briefs, people, tools). A single shared
        # word is a poor reason to introduce a second, unrelated personal case.
        tail = [h for h in ranked if h.obj.id not in ids and
                (h.obj.kind not in _MEMORY or task in h.obj.tasks or len(h.matched) >= 2)]
        ranked = [SearchHit(o, 0) for o in pair] + tail
        # The case identifies the right line even in a multi-line playbook.
        focus = next((o.id for o in pair if o.kind == "log"), first.obj.id)
    shown: list[str] = []
    text = format_context(
        ranked[:max(0, limit)],
        budget_bytes=budget_bytes,
        scope=scope,
        brain_dir=brain_dir,
        shown=shown,
        header=header,
    )
    return text, shown, focus if not revisit and focus in shown else ""
