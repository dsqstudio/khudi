---
name: codex
description: >-
  Use when tracking relationships, the Social Capital Loop, organisations,
  markets, opportunities, event rooms, warm-intro paths, or pre-room briefs:
  local SQLite intel graph (khudi codex CLI), strict source-on-every-write
  provenance, Dijkstra intro paths, gap-finding, candidate-vs-confirmed stages,
  and fail-closed hashed DNC protection.
---
# Codex (Relationships, Social Capital Loop, Rooms & Warm Paths)

Relationships are not a sales funnel. Codex is your private, local-first graph (`codex.sqlite`) that remembers who people are, where communities intersect, and how warm paths open — without handing your social graph to a cloud SaaS.

## 1. The Social Capital Loop (Platform-Agnostic)
Codex organises social momentum around one continuous loop — whether you are building an open-source project, researching, curating a local scene, fundraising, or growing a studio:

```text
Warmth → Proof → Bridge → Option → Win → (feeds back into Warmth)
```

- **Endogenous (your craft & presence):** showing up in real rooms, shipping honest work, and sharing genuine proof.
- **Exogenous (what your agent watches eyes-only):** incoming warmth, warm bridges between mutual friends/colleagues, open options (panels, meetups, workshops, collaborations), and confirmed outcomes.
- **Logging rule:** distinguish **visibility** (someone saw your work), **potential bridges** (a Dijkstra route via a mutual contact), and **real introductions/touches**. **Capture gaps are unknown, not zero.**

---

## 2. Real CLI (`khudi codex`) — Never Hand-Write Raw SQL Writes
Initialise once per profile (uses `packs/codex/schema.sql`, SQLite WAL mode, and exclusive `flock` locking):

```bash
./khudi codex init

# Add organisations, people, and event rooms (every write requires --source)
./khudi codex org-add --name "Harbour Lab" --sector "Research" --source "https://example.org/lab"
./khudi codex person-add --name "Sam Taylor" --org "Harbour Lab" --title "Director" --warmth 2 --source "user-said"
./khudi codex room-add --name "Autumn Systems Meetup" --starts-at "2026-05-14" --location "Civic Hall" --kind professional --source "https://example.org/meetup"

# Wire relationship edges & log real touches
./khudi codex edge-add --src self --dst "Sam Taylor" --type knows --source "user-said"
./khudi codex touch "Sam Taylor" --channel coffee --summary "Discussed local-first tools" --source "user-said"

# Warm-intro pathfinding (Dijkstra, max depth 4), cited briefs & gap finder
./khudi codex intro "Jordan Lee"
./khudi codex brief "Jordan Lee"
./khudi codex gaps

# Candidate-vs-confirmed pipeline & fail-closed suppression (forget + hashed DNC)
./khudi codex stage-set "Jordan Lee" --stage met --source "user-said"       # lands as candidate
./khudi codex stage-confirm 1 --source "user-said"                         # user confirms
./khudi codex forget "Person Name" --reason request                        # hard-delete + dnc_hash tombstone

# Polite enrichment, bulk CSV/JSONL import & explicit dedup (never silent)
./khudi codex enrich "Harbour Lab" --adapter webfetch --dry-run
./khudi codex enrich "Harbour Lab" --adapter wayback
./khudi codex import people.csv                                            # writes unsourced/DNC rows to .rejects.csv
./khudi codex merge-queue
./khudi codex merge "Keep Name" "Drop Name" --source "user-said"
```

---

## 3. Hard Rules & Privacy Discipline
- **A source on every write:** every `org`, `person`, `room`, `edge`, `touch`, and `stage` command enforces non-empty `--source` (`https://...` URL or firsthand `user-said`). Never invent roles or shared rooms from vague memory.
- **Public work context or firsthand notes only:** never scrape behind private logins and never store private gossip, health, or home details.
- **Confirmed vs candidate moves:** `met`, `active`, and `outcome` stages land in `pipeline_history` as `candidate` until explicitly confirmed (`stage-confirm` or `--confirm`), so agents never silently rewrite reality.
- **Do-not-contact (`forget` + `dnc_hash`) is fail-closed:** `forget` executes `PRAGMA secure_delete = ON` across all tables and leaves only salted SHA-256 hashes in `dnc_hash` plus a PII-free tombstone in `history`. Any later `person-add` matching `dnc_hash` is refused automatically.

---

## 4. 60-Second Pre-Room Briefs & Local Hub UI
- **Pre-room brief:** verify the host and **confirmed** attendees from live event sources, highlight 3–5 people you know or genuinely want to meet (shared thread + one natural conversation opener), and cite `[source · date]` on every line.
- **DMs stay human:** your agent gives you the profile link, brief, and optional wording; you write and send direct messages yourself.
- **Visualise safely:** run `./khudi ui` to browse the 6-tab **Codex UI** (`http://127.0.0.1:8420/codex/` — People, Intro, Warmth, Pipeline, Rooms, Checks) and the **Social Capital Loop** view (`http://127.0.0.1:8420/social/`). Exports run strictly read-only (`?mode=ro`) and never expose emails or `dnc_hash`.

---

## 5. How Users & Agents Should Trigger Codex (Without Being Weird)
Do not turn casual conversation into heavy CRM data entry, and do not silently dump names into SQLite behind the user's back. Trigger Codex naturally when real social context shows up:
- **After meetings or events:** *"I just had coffee with …"* or *"Add everyone I met at …"* -> log `person-add` / `room-add` / `touch` with `source: "user-said"` (initialise `codex.sqlite` cleanly first if missing).
- **Before conferences, dinners, or launches:** *"Prepping for Thursday's event"* -> compile a 60-second pre-room brief with verified links and warm paths (`./khudi codex intro` / `brief`).
- **Warm intros & follow-ups:** *"How do I reach …?"* or *"Who haven't I checked in with?"* -> run `./khudi codex intro` and `./khudi codex gaps`, never fabricating connections.
- **User nudge cues to teach early:** remind users they can say *"Log that in my Codex"*, *"Find warm paths to …"*, *"Stage this person for follow-up"*, or *"Forget [Name] forever"* (`forget` + `dnc_hash`) anytime.
