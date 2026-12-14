---
name: retro
description: >-
  Use when the user asks what went wrong, what they missed, or what to stop
  doing, for an audit, a retrospective, or a contrarian review, or when
  something has gone suspiciously quiet. Looks for silence, stalls, and false
  zeros, traces the whole pipeline, and widens or removes before it adds.
---
# Look back, and for what is missing

Most agent failures are not loud crashes; they are **silent absences**: a watch that stopped running, a probe returning `0` because an API key expired, an opportunity missed because discovery did not reach the queue, or ten overlapping scripts doing the job of one.

## 1. Negative-Space Auditing (Look for What Is Missing)

Instead of checking only what succeeded, explicitly inspect the empty spaces:
1. **"0 items = verify emitter & probe":** whenever a monitor, dashboard, or scan reports `0` matches, `0` warnings, or `"nothing new"`, immediately verify:
   - Did the **upstream emitter** actually run since the last window? Check timestamps, `dream-state.json` cutoffs, and cron/daemon logs (`"who is watching the watchers?"`).
   - Did the **probe / parser** fail silently (swallowed exception, empty folder list, removed tool name, `200` on wrong query parameter)? Run a positive control on a known live item.
   - Distinguish **broken probe** vs **wired-but-empty** vs **genuine zero**.
2. **Stalled loops & forgotten holds:** treat any long-lived `"pending"`, `"hold"`, or `"on pause"` state as a suspect bug. Check whether the blocker already cleared and surface stale holds for immediate resolution.
3. **Unknowns vs zeros:** flag any report or UI table displaying `0` when coverage is actually missing or unverified (`dataviz` requires `—` with reason).

**Every standing job shows that it is alive.** Give it a name, a rhythm, and a visible last run. If it pauses or fails, say so the same day. If it waits for the user's approval, ask again on the next run. No answer means "not seen yet", not "no". Never change a step to avoid the question.

## 2. Full-Path Miss Diagnosis (Before Building New Tools)

When a live opportunity, calendar shift, or defect was missed, do **not** bolt on another notification script. Trace the entire chain end-to-end first:

```text
discovery -> ingestion -> freshness -> queue/ranking -> execution -> verified consumer outcome
```

Pinpoint the exact link where signal dropped (for example stale poll cadence, dropped filter, unread skill, or missing read-back) and fix the root cause once across all similar workflows, not just the one incident.

## 3. Widen Existing Rules Before Adding New Ones

- **Default to widening (`widen > add`):** when a new failure belongs to the same root family as an existing `WISDOM.md` principle, playbook bullet, or linter check, **sharpen or widen the existing rule** instead of adding a new rule that bloats context.
- **Codify into deterministic checks first:** if a constraint matters every time, encode it in a pre-commit hook, schema constraint, or `khudi lint` / `doc-lint` check; add prose only where code cannot enforce judgement.

## 4. Prune & Retire Obsolete Tools and Rules

- **Delete dead weight:** remove duplicate docs, unused config flags, redundant cron triggers, and half-broken wrappers. Leave every folder smaller and clearer than you found it.
- **Explicit retirement (`exit 3`):** when retiring a script whose API or workflow is dead, replace its implementation with a loud refusal (`SystemExit` naming the live replacement workflow) rather than leaving zombie code that could run or mislead future agents.

## 5. Retro Output Discipline

End every retrospective with concrete, verifiable action rather than a long essay:
- List exact findings as `fixed (<file/PR>)`, `widened (<rule/check>)`, `retired (<tool>)`, or `Left: <what> (<why>)`.
- Ship **at least one small concrete subtraction or automated guard** in the same pass whenever possible.
