---
name: people
description: >-
  Use when the user mentions someone they met, asks who someone is, wants a
  warm introduction, prepares for an event or meeting, tracks an organisation,
  market, or opportunity, or asks to forget a person. A private local graph of
  people, organisations, and event rooms, with a source on every fact, the
  shortest real introduction path, and a do-not-contact list that fails
  closed.
---
# People: who you know, how you met, who can introduce you

This is a private SQLite database (`~/.khudi/profiles/<name>/brain/people.sqlite`) that tracks people, organisations, event rooms, real interactions, and shortest warm-intro paths without handing your social graph to a cloud CRM. Every fact carries a verifiable source, pipeline stages stay `candidate` until confirmed, and deletions fail closed.

> **Companion skill:** For the 5-stage loop rules, 10-word status vocabulary, 15-claim freshness table, attendance signals, and "Do not claim" discipline, read the `khudi-social-loop` skill.

---

## 1. Entity & Graph Schema (`layers/people/skills/people/schema.sql`)

It stores **6 core entity kinds** (`entity_kind`), mirrored automatically into the unified `entity` table alongside the fixed root node `e_self` (`Self`):

| Kind | Prefix | Meaning |
|---|---|---|
| `person` | `p_` | Individual you know, met, collaborate with, or hope to meet |
| `org` | `o_` | Company, studio, community, university, or public institution |
| `market` | `m_` | Domain, sector, or thematic cluster |
| `opportunity` | `op_` | Project, partnership, speaking slot, grant, or open door |
| `event_room` | `r_` | Dinner, meetup, panel, conference, or recurring room (`professional`, `culture`, `social`, `academic`) |
| `target_list` | `tl_` | Named curation or study list (`member_of` bookkeeping only) |

Key supporting tables:
- **`org`, `person`, `role`, `event_room`:** dated roles (`person_id`, `org_id`, `title`, `from_date`, `to_date`, `is_current`, `source_url`, `confidence`), parent-org hierarchy (`parent_org_id`), sourced warmth (`warmth`, `warmth_source`), and room lifecycle (`door_status` in `spotted`, `invited`, `tentative`, `booked`, `passed`, `declined`, `done`).
- **`edge` & `edge_type`:** weighted typed links (`knows`, `intro_path`, `colleague`, `mutual`, `role_at`, `hosted_by`, `attended`, `spoke_at`, `engaged`, `touches`, `targets`, `in_market`, `part_of`, `member_of`) with `degree`, `confidence` (`confirmed`, `inferred`, `candidate`), `source_url`, and soft-delete `deleted_at`.
- **`fact`, `signal`, `touch`, `proof`:** append-only provenance facts (`source_url`, `retrieved_at`, `origin`), observed signals (`need`, `launch`, `talk`, `hiring`, `mutual_thread`), logged interactions (`coffee`, `dinner`, `email`, `call`, `room`, `intro` with `direction` in `one_way` / `two_way`), and verified proof artefacts (`link`, `screenshot`, `citation`, `artifact`).
- **`pipeline`, `pipeline_history`, `merge_queue`:** stage tracking (`catalogued`, `warm`, `met`, `active`, `paused`, `outcome`), candidate-vs-confirmed approval trail, and explicit duplicate pairs awaiting review.
- **`alias`, `history`, `codex_meta`, `dnc_hash`:** alias resolution, trigger-backed audit trail, per-DB metadata (`dnc_salt`), and salted SHA-256 do-not-contact suppression hashes.

> **CLI coverage note:** The SQLite schema already provisions `fact`, `signal`, `target_list`, `market`, and `opportunity` tables for future CLI expansion. Today's `khudi people` CLI operates on `org`, `person`, `role`, `event_room`, `edge`, `touch`, `proof`, `pipeline`, `merge_queue`, and `dnc_hash`. Do not invent unimplemented `khudi people fact-add` / `signal-add` / `market-add` commands.

---

## 2. CLI Usage (`khudi people`): Never Hand-Write Raw SQL Writes

Every write subcommand runs under exclusive `flock(people.write.lock)` and SQLite WAL mode, and enforces non-empty `--source` (`https://...` URL or firsthand `user-said`).

```bash
# Initialise once per profile
khudi people init

# Add or update organisations, people, and rooms (always pass --source)
khudi people org-add --name "Harbour Lab" --sector "Research" --website "https://example.org/lab" --source "https://example.org/lab"
khudi people person-add --name "Maya Lin" --org "Harbour Lab" --title "Director" --warmth 2 --verify-status VERIFIED --source "user-said"
khudi people room-add --name "Autumn Systems Meetup" --starts-at "2026-05-14" --location "Civic Hall" --kind professional --url "https://example.org/meetup" --source "https://example.org/meetup"

# Wire edges, log touches & record proof artefacts
khudi people edge-add --src self --dst "Maya Lin" --type knows --degree 1 --confidence confirmed --source "user-said"
khudi people touch "Maya Lin" --channel coffee --direction two_way --summary "Discussed local-first tools" --next-step "Share repo link" --source "user-said"
khudi people touch "Sam Reed" --channel linkedin --direction one_way --summary "Liked my post" --source "https://example.org/post"
khudi people proof-add --title "Autumn Meetup stage photo" --evidence-ref "briefs/2026-05-14-meetup/photo.jpg" --kind screenshot --entity "Maya Lin" --source "user-said"
khudi people proof-verify 1 --source "user-said"

# Candidate-vs-confirmed pipeline stages
khudi people stage-set "Jordan Patel" --stage met --next-step "Send notes" --due 2026-05-20 --source "user-said"
khudi people stage-confirm 1 --source "user-said"

# Read-only briefs, Dijkstra warm-intro pathfinding & gap analysis
khudi people brief "Jordan Patel" [--json]
khudi people intro "Jordan Patel" [--max-depth 4] [--json]
khudi people gaps [--max-depth 4] [--json]

# Polite enrichment, bulk import, dedupe & DNC
khudi people enrich "Harbour Lab" --adapter webfetch --dry-run
khudi people enrich "Harbour Lab" --adapter wayback
khudi people import people.csv [--json]            # unsourced or DNC rows go to .rejects.csv
khudi people merge-queue [--json]
khudi people merge "Keep Name" "Drop Name" --source "user-said"
khudi people dnc-add --kind email --value "person@example.org" --reason request
khudi people dnc-check --name "Person Name"
khudi people forget "Person Name" --reason request

# Atomic snapshot for safe Syncthing sync and the read-only Hub
khudi people snapshot
```

---

**Warmth** runs from 0 to 3: 0 cold, 1 a real two-way exchange, 2 warm, 3 close. Logging a two-way `touch` lifts it to 1 and never higher. Set 2 or 3 with `person-add --warmth`, when the user says so or the record clearly shows it, and give the evidence (`--source`). A like, a view, or an email nobody answered is `--direction one_way`. It lifts nothing, and it is what you get if you leave the option out. (`khudi-social-loop` uses the *word* `warm` more widely, for anyone with a two-way exchange in the last 90 days. The number says how close, the word says how recent.)

---

## 3. Clean Writes: Non-Clobbering People, Rooms & Edges

1. **Mandatory `--source`:** never store a fact, role, edge, touch, or stage without an explicit public URL (`https://...`) or firsthand `user-said`. Never invent roles or shared attendance from memory.
2. **Never clobber `VERIFIED` state:** re-adding or updating an existing person via `person-add` or `import` must **not** downgrade `verify_status` from `VERIFIED` back to `UNVERIFIED` or wipe existing populated fields. Supply only new fields or confirm before changing `verify_status` to `STALE`.
3. **Never clobber existing room metadata:** updating a room via `room-add` must preserve existing `starts_at`, `location`, `room_kind`, `url`, and `notes` when omitted; never run destructive `INSERT OR REPLACE` that turns omitted fields into `NULL`.
4. **Candidate-vs-confirmed stages:** `catalogued`, `warm`, and `paused` apply directly; `met`, `active`, and `outcome` land in `pipeline_history` with `status = 'candidate'` until explicitly confirmed (`stage-confirm` or `--confirm`).
5. **Strict public work context:** store public professional or firsthand community context only. Never scrape behind logins and never record private gossip, home addresses, health, religion, or finances.

---

## 4. Six-Step Dedupe & Capture Workflow

Run this sequence whenever capturing interactions, room rosters, or imports so you never create duplicate people or double-count events:

1. **Review bounded source windows:** inspect the full thread, event page, or message window to its end before writing. Do not authorise outbound messages or bulk scraping.
2. **Inspect existing state first:** run `khudi people brief "<name>"` and `khudi people merge-queue` (plus check aliases/profile URLs) before creating a new person or room.
3. **Write only missing records with source and date:** append via `khudi people` CLI with explicit `--source`. Never retry blindly after an uncertain write; check `brief` first.
4. **Import & merge safely:** use `khudi people import` for structured batches (inspect `.rejects.csv`). Never invent a person row to represent an organisation, and never auto-merge fuzzy pairs silently: review `merge-queue` and run `khudi people merge KEEP DROP --source "user-said"` (which repoints roles, touches, facts, signals, and edges, records aliases, and sets `merged_into` + `deleted_at`).
5. **Verify post-write reads:** re-run `khudi people brief`, `intro`, and `gaps` after writes to confirm paths, roles, and counts match expectations.
6. **Log a bounded coverage checkpoint:** record what source window was swept, up to what timestamp/boundary (`complete_through`), any unread or truncated exclusions, and items held for ambiguity.

---

## 5. Dijkstra Warm-Intro Pathfinding (`knows` & Edge Weights)

`khudi people intro "<target>"` runs undirected Dijkstra shortest-path search from `e_self` (`Self`), capped at `max_depth = 4` (returning up to 3 distinct routes):

- **Edge weights (`base_w * degree * confidence_mult`):**
  - `knows`: **degree 1 = `1.0`**, **degree 2 = `3.0`** (so a direct 1st-degree tie costs `1.0`; a 2nd-degree tie costs `3.0`, reflecting real hop friction)
  - `intro_path`: `1.0`
  - `colleague`, `mutual`: `1.5`
  - `role_at`, `hosted_by`, `attended`, `touches`: `2.0`
  - `spoke_at`, `engaged`, `part_of`, `targets`: `2.5`
  - `in_market`: `3.0`
- **Confidence multipliers:** `confirmed` × `1.0`, `inferred` × `1.3`, `candidate` × `1.6`.
- **Excluded edges:** `member_of` (target lists) is **bookkeeping only** and is excluded from Dijkstra graph traversal so list membership never masquerades as a relationship route.
- **No fabricated routes:** if `khudi people gaps` reports no path within 4 hops, report the missing structural fact honestly (missing current role, no known contact at that org, or incomplete mutual link).

---

## 6. Fail-Closed Privacy & `forget_person` Rules

Deletion on request must be complete and irreversible:
1. **`forget_person` (`khudi people forget "<person>" --reason request`):**
   - Computes per-database **salted SHA-256 hashes** (`dnc_hash`) for the person's normalised `name`, `email`, and `profile_url` (stored with a per-DB salt in DB metadata, never a fixed cleartext list).
   - Enables `PRAGMA secure_delete = ON` so SQLite zeroes freed B-tree pages.
   - Hard-deletes the person row, any duplicate rows merged into them (`merged_into`), and every `touch`, `role`, `signal`, `fact`, `pipeline`, `pipeline_history`, `merge_queue`, `alias`, `edge`, `entity`, and **PII-bearing `history` rows** (`before_json`/`after_json` referencing that person).
   - Writes a single PII-free tombstone (`tombstone:<hash>`) to `history`.
2. **Fail-closed suppression:** `person-add`, `import`, and `dnc-check` check `dnc_hash` first and refuse re-creation automatically. Never store single-word name keys in `dnc-add` (they block unrelated namesakes).
3. **Downstream cleanup:** remind the user that older snapshots or off-site backups retain deleted records until rotated, and check plain-text notes (`people.md`, `open-loops.md`) if the person appeared there.

---

## 7. `khudi people snapshot` for Syncthing & Bounded Coverage Checkpoints

- **Never sync live SQLite files:** keep `people.sqlite`, `people.sqlite-wal`, `people.sqlite-shm`, and `people.write.lock` in `.stignore` so concurrent writes across machines never corrupt WAL state.
- **Atomic snapshot for Syncthing and the Hub:** run `khudi people snapshot`. It uses SQLite's online `.backup()` API to write `snapshots/people-latest.sqlite.tmp`, validates integrity with `PRAGMA quick_check`, and atomically renames it to `snapshots/people-latest.sqlite`. Syncthing and the read-only Hub (`khudi ui` -> `/people/`, `/social/`) read snapshots safely without taking locks.
- **Bounded coverage checkpoints:** track `complete_through` per source lane (inbox window, event platform feed, public reactions scrolled to end). **Unknown is not zero:** an unchecked lane, truncated list, or failed fetch must be labelled `unknown (coverage incomplete)`, never reported as `0` activity.
