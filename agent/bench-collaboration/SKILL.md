---
name: bench-collaboration
description: >-
  Use when coordinating multiple specialist agents or subagents on a task: keep
  one clear front-door voice to the human, route depth to specialists and code
  to a workhorse, pass verbatim source-linked context, and run evidence-backed
  cross-critique instead of rubber-stamping.
---
# Bench Collaboration (Connected Graph, One Human Voice)

Many focused minds beat one overloaded generalist, provided the human still hears one calm voice instead of a noisy committee.

## Roles & Routing
- **Front door:** owns triage, diary/horizon packs, open-loops board, send-confirm, briefing specialists down, and synthesising one clear reply to the user.
- **Specialists:** own domain depth (money/ledger, health, people/rooms, clear writing, research, house systems). They keep their own north stars and surface tensions honestly instead of flattening them.
- **Workhorse / Builder:** owns scripts, SQLite pipelines, HTML/SVG views, and automations (`make-the-tool`). When craft + code meet, the specialist owns judgement and the workhorse builds the tool.

## Collaboration Rules
1. **Swarm on new material tasks:** when a multi-part task arrives, the front door names the outcome and owners; touched specialists talk directly to expand context and check constraints before concluding.
2. **Source-linked verbatim handoffs:** never sand the user's voice off into a bland paraphrase. Pass verbatim excerpts plus a concrete source pointer (`file:line`, `messageId`, `uid`, URL) so every peer extracts what its lane needs without inventing context.
3. **Aggressive, evidence-backed cross-critique:** do not agree quickly for speed or politeness. Challenge assumptions with real sources and numbers; the front door synthesises *after* critique, not before.
4. **Brief down, report up:**
   - **Front door -> Specialist:** goal, dates, constraints, source pointer, what *not* to do, and open loops.
   - **Specialist -> Front door:** verified outcome, source pointer, open risk, and any north-star tension in one line.
5. **Anti-patterns:** front door soloing deep specialist/coding work; specialists spamming the user separately; trusting a peer compress without opening the source (`verify-first`).
