"""Select reviewed project examples without adding them to either repository's index."""
from __future__ import annotations

import re
from pathlib import Path

from . import project, repo, wisdoms as W
from .people import people_problem
from .session import subject
from .store import BrainObject, SearchHit, _log_fields


def _match(text: str, prompt: str, words: set[str], task: str | None):
    """Prefer a literal interface or topic. Never match on an exception or an AI's theory."""
    fields = _log_fields(text)
    lines = text.splitlines()
    topics = {t.strip() for t in (W.meta(lines) or {}).get("task", "").split(",")} - {"general", "global", ""}
    surface = fields.get("Surface", "")
    # A path such as events/feed names one interface, even if a separate case names feed.
    interface = surface and re.search(r"(?<![\w/-])/?" + re.escape(surface) + r"(?![\w-]|/[\w-])", prompt, re.I)
    topic = task if task in topics else min(words & topics, default="")
    call = fields.get("Call", "")
    # A named interface or topic is deliberate. Incidental words such as
    # "between requests" alone must not pull in an unrelated project's case.
    evidence = fields.get("Did", "") if call == W.CASE_ONLY else call
    anchors = words & set(subject(evidence))
    if not (interface or topic or (not surface and not topics and len(anchors) >= 3)):
        return None
    reason = surface if interface else topic or ", ".join(sorted(anchors)[:3])
    source = re.search(r"^by: .*? · source: (.+?)(?: · supersedes:|$)", text, re.M)
    # Keep a decision and its qualifications together, even if that means skipping it.
    parts = [f"{k}: {fields[k]}" for k in ("Surface", "Context", "Call", "Limits", "Counterexample")
             if fields.get(k) and fields[k] != W.CASE_ONLY]
    if not call or not source or (call == W.CASE_ONLY and not fields.get("Did")):
        return None
    if fields.get("Did") and (call == W.CASE_ONLY or not fields.get("Context")):
        parts.insert(0, "Observed: " + fields["Did"])
    body = " ".join(parts) + f" Source: {source[1]}."
    return (bool(interface), bool(topic), len(anchors)), reason, body, interface.start() if interface else 0


def _block(obj: BrainObject) -> str:
    return f"Project example [{obj.id}] ({obj.title}). Check applicability.\n  {obj.body}\n"


def examples(member: repo.RepoTrustState | None, brain_dir: Path, prompt: str, *,
             limit: int, budget: int, task: str | None = None, roots=None, exclude=(),
             hook: bool = False) -> tuple[list[SearchHit], bool]:
    """Return whole examples and whether an equally good alternative prevented a choice."""
    if not member or not member.trusted or member.mode != "pinned" or roots == []:
        return [], False
    source, cases = project.linked_cases(member, brain_dir=brain_dir, roots=roots)
    if not cases or people_problem(brain_dir) or repo.sanitize_terminal_text(source)[1]:
        return [], False
    words = set(subject(prompt)) - {member.repo_name.lower(), source.lower()}
    local = repo.repo_case_ids(member)
    groups = {}
    for eid, text in cases.items():
        key = f"project:{source}:{eid}"
        if eid in local or eid in exclude or key in exclude:
            continue
        match = _match(text, prompt, words, task)
        if match:
            rank, reason, body, position = match
            group = reason.casefold().removeprefix("/") if rank[0] and not hook else None
            groups.setdefault(group, []).append((rank, position, key, reason, body))

    # Hooks still choose at most one case. Explicit lookups may name several
    # interfaces. Never fill a gap with a weaker topic or an arbitrary tie.
    if len(groups) > 1:
        groups.pop(None, None)
    winners = []
    tied = False
    for choices in groups.values():
        best = max(choices, key=lambda choice: choice[0])
        if sum(choice[0] == best[0] for choice in choices) > 1:
            tied = True
        else:
            winners.append(best)
    hits = []
    for rank, _, key, reason, body in sorted(winners, key=lambda choice: choice[1]):
        if len(hits) >= limit:
            break
        obj = BrainObject(id=key, kind="log", title=f"Matched {reason}", body=body,
                          source=source, scope=f"project/{source}", origin="project")
        size = len(_block(obj).encode()) + (1 if hits else 0)
        if size <= budget:
            budget -= size
            hits.append(SearchHit(obj, score=1.0 + rank[2], matched=frozenset([reason])))
    return hits, tied


def with_example(result: tuple[str, list[str], str], member: repo.RepoTrustState | None,
                 brain_dir: Path, prompt: str, session: dict, *, limit: int, task: str | None = None,
                 roots=None, damped=(), hook: bool = False) -> tuple[str, list[str], str]:
    """Personal and local guidance have first use of the existing byte and item budgets."""
    text, shown, focus = result
    if len(shown) >= limit:
        return result
    excluded = set(damped)
    if hook:
        excluded.update(session["recent_ids"])
    prefix = text.rstrip() + "\n\n" if shown else ""
    hits, tied = examples(member, brain_dir, prompt, task=task, roots=roots, exclude=excluded,
                          limit=limit - len(shown), budget=repo.RECALL_TOTAL_BUDGET_BYTES - len(prefix.encode()),
                          hook=hook)
    if not hits and (hook or not tied):
        return result
    combined = prefix + "\n".join(_block(hit.obj) for hit in hits)
    if tied and not hook:
        hint = "[khudi] Some shared cases matched equally. Name the interface or add words from the decision.\n"
        if len((combined + hint).encode()) <= repo.RECALL_TOTAL_BUDGET_BYTES:
            combined += hint
    return combined, shown + [hit.obj.id for hit in hits], focus
