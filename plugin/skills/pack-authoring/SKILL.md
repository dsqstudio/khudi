---
name: pack-authoring
description: >-
  Use when creating, packaging, sharing, selling, or multi-device syncing Khudi
  packs and skills: strict Layer 1/2/3 boundary, Option A (skills + blank stubs)
  and Option B (plus specialist shells), mandatory khudi lint --leak-check
  before release, Syncthing .stignore multi-machine setup, and safe updates that
  never touch user brain/ files.
---
# Pack Authoring, Distribution & Multi-Device Sync

Khudi is built like **Spacemacs for AI alignment**: tiny, composable packs you can author, test, swap, share openly, or deliver cleanly to friends, teams, or clients without ever leaking your own `brain/`.

## 1. The Three-Layer Split (Non-Negotiable)

| Layer | Where it lives | Ships or shares? | Contents |
|---|---|---|---|
| **Layer 1 · System** | `agent/`, `packs/`, custom `khudi-pack-*` repos | **Yes** | Generic `SKILL.md` recipes, SQLite schemas (`codex/schema.sql`), blank `stubs/` |
| **Layer 2 · Personal** | `~/.khudi/profiles/<name>/brain/` | **Never** | User's `log.md`, `WISDOM.md`, `playbooks.md`, `people.md`, `codex.sqlite`, personal notes & tools |
| **Layer 3 · Tasks** | `brain/open-loops.md` | **Never** | Live errands, tickets, waits, purchases, calendar holds |

**Hard rule:** never bake personal names, addresses, email accounts, client stories, private hosts, or credentials into Layer 1 `SKILL.md` files. Keep concrete personalisations inside Layer 2 (`brain/`) so Layer 1 updates remain safe and universal.

---

## 2. Two Ways to Package & Deliver Packs

- **Option A — Skill Pack + Blank Stubs (Recommended Default):**
  - Bundle only generic `SKILL.md` modules, schemas, and **blank stubs** (markdown headers only — zero prefilled entries).
  - Recipients drop the pack folder in, point `skill_packs` in `~/.khudi/khudi.toml` at it, and run `./khudi sync`.
  - Future updates ship purely as git commits to Layer 1; the recipient's private `brain/` is untouched.
- **Option B — Skills + Empty Specialist Role Shells:**
  - Same Layer 1 split as Option A, adding clean, unpopulated role outlines (e.g. Research, Ops, Finance Hygiene, Relationships, Style/Kit) for users or teams who want dedicated specialist lanes on Day 1.
  - Keep every shell populated only by the recipient's own onboarding and `./khudi append`.

---

## 3. Release Checklist Before Publishing or Sending a Pack

1. **Zero leak scan:** run `./khudi lint --dir stubs --no-state --leak-check` (and keep personal forbidden terms in `~/.khudi/leak-denylist.txt` locally so `tests/test_leak_guard.py` checks your repo without storing personal tokens inside git).
2. **Real examples, zero PII:** teach craft through sharp, concrete examples using fictional placeholders (`Sam`, `Harbour Lab`, `example.org`) — detailed mechanics without leaking private lives.
3. **Update cleanly without clobbering:** document changes cleanly in commits or a pack `CHANGELOG.md` so `./khudi update --check` gives the recipient's agent a clear summary to ask before running `--apply`.

---

## 4. Multi-Device Sync (Syncthing Done Right)

Want your `brain/` across laptop, desktop, and a home server (without cloud lock-in)? Use **Syncthing** on `~/.khudi/profiles/<name>/brain/`, **never** syncing live SQLite files over the wire:

Add these lines to `.stignore` inside each synced `brain/` folder:
```gitignore
khudi.sqlite
khudi.sqlite-wal
khudi.sqlite-shm
codex.sqlite
codex.sqlite-wal
codex.sqlite-shm
codex.write.lock
log.md.lock
last-backup
```

- **Why:** Markdown (`WISDOM.md`, `playbooks.md`, `log.md`, `index.md`, `dreams.md`, `open-loops.md`) merges and versions cleanly with Syncthing's built-in file versioning; live SQLite WAL files corrupt if two machines write concurrently. Each host rebuilds `khudi.sqlite` automatically on `./khudi hydrate`.
- **When two machines write simultaneously:** use `./khudi append --inbox <hostname>` on secondary machines so they append to `inbox-<hostname>.md` without creating Syncthing conflict copies, or run backups with `rclone` / `tar` weekly (remember: **sync is not backup**).
