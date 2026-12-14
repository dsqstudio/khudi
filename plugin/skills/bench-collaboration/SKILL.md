---
name: bench-collaboration
description: >-
  Use when coordinating multiple specialist agents or subagents on a task:
  delegate independent slices in parallel, pass thin context contracts with
  primary source pointers, resume rather than respawn specialists, keep
  Coordinator / Actor / Critic roles distinct, and never trust unverified
  peer summaries.
---
# Bench Collaboration (Parallel Specialists, One Calm Voice)

Many focused specialists outperform one overloaded generalist, provided the user still hears one calm, grounded voice instead of a noisy committee.

## 1. Role Separation (Never Collapse)

| Role | Owns | Never does |
|---|---|---|
| **Coordinator (Front Door)** | Triage, horizon/open-loops continuity, thin downward briefs, cross-lane synthesis, send-confirmation gate, and one clear reply to the user | Soloing deep domain research or code builds; letting raw specialist chatter spam the user |
| **Actor (Specialist / Builder)** | Domain depth (ledger, calendar, research, clear writing, sysadmin, social watch) or deterministic tool building (`make-the-tool`) on owned files/lanes | Self-certifying final user-facing taste or silently changing another lane's contract |
| **Critic (Fresh-Eyes Auditor)** | Adversarial, zero-history review *after* an Actor claims done on high-risk, external, or multi-step work | Implementing fixes itself or rubber-stamping a peer for politeness |

- When craft and code meet (for example a specialist workflow turned into a script or dashboard), the domain **Specialist** owns workflow judgement and the **Builder** owns implementation, schema, and tests.
- Pick model/capability by role: high-judgement roles (Coordinator, Critic) require full-reasoning models, never a fast/truncated shortcut endpoint.

## 2. Parallel Delegation & Thin Context Contract

Split independent work slices (separate files, questions, research angles, or targets) across specialists in parallel rather than running them sequentially. Keep the boundary **thin**: never relay raw multi-turn transcripts between layers.

### Downward Brief (Coordinator -> Specialist)
Include only what unblocks accurate work:
1. **Goal:** the concrete outcome and what "done" looks like.
2. **Owned paths / scope:** exact files, lanes, or APIs the specialist owns (and what it must **not** touch).
3. **Constraints & shared contracts:** deadlines, budgets, format rules, privacy boundaries, or interfaces shared with peers.
4. **Source pointers:** concrete references (`file:line`, `messageId`, `uid`, `https://` URL) plus relevant open loops.

### Upward Report (Specialist -> Coordinator)
Keep upward handoffs concise (at most 4–5 lines):
1. **Verified outcome:** what changed or was proven, with tool/test evidence.
2. **Source pointer:** exact file path, commit/ID, or URL backing the claim.
3. **Cross-lane impact / north-star tension:** anything affecting another specialist's contract or surfacing an honest trade-off.
4. **Open risk or decision needed:** unresolved gaps or explicit choices requiring the Coordinator or user.

## 3. Resume, Do Not Respawn

- Once a specialist holds context for a lane or sub-problem, **resume** that specialist session for follow-up fixes or clarifications instead of spawning a fresh cold subagent that must re-read everything from scratch.
- Spawn a **fresh** agent only when starting a genuinely new concept or running an independent **Critic** pass (where zero prior history prevents confirmation bias).

## 4. Source-Linked Verbatim Handoffs & No Unverified Trust

- **Never sand off verbatim specifics:** pass exact user quotes, figures, dates, and primary pointers (`file:line`, `messageId`, URL) instead of vague paraphrases so each specialist extracts what its lane needs without guessing.
- **Treat every peer summary as a pointer, not truth (`verify-first`):** open the primary email, file, event, or command output before positioning, drafting externally, or merging. If a summary and the primary source disagree, the primary source wins.
- **Evidence-backed cross-critique:** challenge weak assumptions with real data and source links. The Coordinator synthesises *after* critique and verification, never before.

## 5. Anti-Patterns to Block
- Coordinator writing deep domain tools or long reports solo instead of delegating to owned lanes.
- Multiple specialists pinging the user separately on routine or overlapping updates.
- Respawning cold workers on every small follow-up instead of resuming the live specialist.
- Rubber-stamping a peer's `"done"` claim without reading the diff, test output, or primary source.
