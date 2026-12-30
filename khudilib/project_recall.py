"""Select one reviewed project example without adding it to either repository's index."""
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
    interface = bool(surface and re.search(r"(?<![\w-])" + re.escape(surface) + r"(?![\w-])", prompt, re.I))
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
    return (interface, bool(topic), len(anchors)), reason, body


def example(member: repo.RepoTrustState | None, brain_dir: Path, prompt: str, *,
            task: str | None = None, roots=None, exclude=()) -> SearchHit | None:
    """No authority comes from a query, session, scope name or a project's own files."""
    if not member or not member.trusted or member.mode != "pinned" or roots == []:
        return None
    source, cases = project.linked_cases(member, brain_dir=brain_dir, roots=roots)
    if not cases or people_problem(brain_dir) or repo.sanitize_terminal_text(source)[1]:
        return None
    words = set(subject(prompt)) - {member.repo_name.lower(), source.lower()}
    local = repo.repo_case_ids(member)
    choices = []
    for eid, text in cases.items():
        key = f"project:{source}:{eid}"
        if eid in local or eid in exclude or key in exclude:
            continue
        match = _match(text, prompt, words, task)
        if match:
            rank, reason, body = match
            choices.append((rank, key, reason, body))
    if not choices:
        return None
    rank, key, reason, body = max(choices)
    # A newer date or a later filename cannot settle a tie between different decisions.
    if sum(choice[0] == rank for choice in choices) != 1:
        return None
    obj = BrainObject(id=key, kind="log", title=f"Matched {reason}", body=body,
                      source=source, scope=f"project/{source}", origin="project")
    return SearchHit(obj, score=1.0 + rank[2], matched=frozenset([reason]))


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
    hit = example(member, brain_dir, prompt, task=task, roots=roots, exclude=excluded)
    if not hit:
        return result
    obj = hit.obj
    block = f"Project example [{obj.id}] ({obj.title}). Check applicability.\n  {obj.body}\n"
    combined = (text.rstrip() + "\n\n" if shown else "") + block
    if len(combined.encode()) > repo.RECALL_TOTAL_BUDGET_BYTES:
        return result
    return combined, [*shown, obj.id], focus
