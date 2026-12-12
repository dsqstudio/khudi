---
name: codex
description: >-
  Use when tracking relationships, social capital, organisations, markets,
  opportunities, event rooms, warm-intro paths, or pre-room briefs: full
  local SQLite intel graph (codex.sqlite), strict source-on-every-write
  provenance, gap-finding, never-merge-silently discipline, and fail-closed
  do-not-contact protection.
---
# Codex (Relationships, Social Capital, Rooms & Paths)

Relationships are not a sales funnel. Codex is your private, local-first relationship and social-capital graph (`codex.sqlite` + `people.md`) that lets you remember who people are, where worlds intersect, and how warm paths open — without handing your network to a cloud CRM.

## 1. The Graph (`packs/codex/schema.sql`)
Initialise your profile's local database once:
```bash
sqlite3 ~/.khudi/profiles/<name>/brain/codex.sqlite < packs/codex/schema.sql
```

Six entity kinds mirror into one unified `entity` graph via SQLite triggers:
- **People (`person`)** — friends, collaborators, speakers, founders, with `warmth` (0–3), `verify_status` (`VERIFIED | UNVERIFIED | STALE`), and dated `role` history.
- **Organisations (`org`)** — companies, studios, universities, or institutions with `parent_org_id` division/team hierarchy.
- **Markets (`market`)**, **Opportunities (`opportunity`)**, **Event Rooms (`event_room`)**, and **Target Lists (`target_list`)** — connected by weighted typed edges (`knows`, `intro_path`, `colleague`, `role_at`, `hosted_by`, `attended`, `spoke_at`, `engaged`, `in_market`, `targets`, `part_of`).

## 2. Hard Rules & Privacy Discipline
- **A source on every write:** every `fact`, `role`, `edge`, `signal`, and `touch` requires a real `source_url` or firsthand `source_ref` (`user-said`). Never guess roles, attendance, or warm connections from stale memory.
- **Public professional data or firsthand notes only:** never scrape behind logins, never store gossip, home details, or secrets.
- **Confirmed vs candidate moves:** direct human interactions (`met`, `session_booked`, `active`) land in `pipeline_history` as `candidate` until confirmed by the user — never invent progress.
- **Never merge silently:** fuzzy or duplicate people/org matches sit in `merge_queue` until reviewed and merged explicitly (`merged_into` soft-delete with `history` audit trail).
- **Do-not-contact (`forget` + `dnc_hash`) is fail-closed:** on any opt-out or removal request, hard-delete all plaintext rows (`person`, `fact`, `edge`, `role`, `touch`, `signal`) and record only a salted SHA-256 key in `dnc_hash` so future imports never re-add them.

## 3. Warm-Intro Pathfinding, Gaps & 60-Second Room Briefs
- **Warm paths (`knows`, `intro_path`, `colleague`, `attended`):** find shortest weighted paths (up to 4 hops from `e_self`, excluding bookkeeping `member_of` edges) to see who can introduce you warmly and why.
- **Gap discovery (`gaps`):** spot target people or opportunities with no warm path from `e_self`, and rank upcoming `event_room` gatherings where overlapping colleagues or warm contacts will be present.
- **Pre-room brief (60-second phone scan):** verify host and **confirmed** attendees from live event links, highlight 3–5 people you know or genuinely want to meet (recent work, shared thread, one natural question), and cite `[source · date]` on every line.

## 4. DMs & Follow-Ups Stay Human
- **The agent preps; you press send on DMs.** Ask your agent for the profile link, context, and optional wording, then write and send direct messages in your own voice.
- **Log real touches:** after a good dinner, coffee, or room, record a `touch` row and park any promised intro in `open-loops.md` (`SEND` / `DIARY`).
- **Visualise safely:** serve read-only tables or charts via Datasette (`--immutable`) or a static view following `agent/hub-dataviz/SKILL.md` (stripping emails and DNC hashes before export).
