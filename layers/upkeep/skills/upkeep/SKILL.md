---
name: upkeep
description: >-
  Use once a week, when the user asks for a check-up, or when they want to back
  up, restore, sync, leave a service, set up mail, calendar, storage, or a
  domain they control, or keep their data on their own machines. Merges and
  snapshots, backs up, tests a restore, tidies open loops and stale contact
  claims, confirms that the nightly Dreaming passes ran, runs the Sunday one,
  checks links and leaks, and offers updates for approval.
---
# Weekly upkeep

A local-first system stays trustworthy when maintenance is light, deterministic, and weekly. Run this seven-step Sunday routine (or trigger it anytime via *"Run weekly maintenance"*) so backups, snapshots, contact freshness, Dreaming, and AI app links never drift silently.

**Not the weekly check-up?** For backing up for the first time, moving between computers, leaving a service, or choosing mail, storage, and a domain that the user controls, open [own-your-data.md](own-your-data.md).

---

## 1. Multi-Device Hygiene: `khudi merge-inbox` & `khudi people snapshot`
If you sync across multiple devices (Syncthing, Drive, Dropbox), merge any per-device inbox appends first and refresh your contacts snapshot. Do this before the backup, so that the backup holds both:
```bash
khudi merge-inbox --check
khudi merge-inbox
khudi people snapshot
```
- `khudi merge-inbox` safely folds per-device append inbox files into `log.md` without losing concurrent edits.
- `khudi people snapshot` uses SQLite `.backup()` -> `PRAGMA quick_check` -> atomic rename to `snapshots/people-latest.sqlite`, safe for Syncthing replication and read-only Hub browsing without touching live WAL locks (`khudi-people` skill).

---

## 2. Weekly Backup & Tested-Restore Check
Sync (Syncthing, Drive, Dropbox) is **not** a backup.

1. Run your encrypted off-site or local archive backup, chaining `last-backup` with `&&` so failures never stamp falsely ([own-your-data.md](own-your-data.md)):
   ```bash
   rclone copy --immutable --exclude /mcp-active.json --exclude /mcp-installed.json ~/.khudi "crypt-remote:khudi-backup/$(date +%F)" && touch ~/.khudi/last-backup
   # Or: tar -czf "$HOME/Backups/khudi-$(date +%F).tar.gz" --exclude=.khudi/mcp-active.json --exclude=.khudi/mcp-installed.json -C "$HOME" .khudi && touch ~/.khudi/last-backup
   ```
2. **Tested-restore check (at least monthly, or whenever backup scripts change):**
   - Extract the latest archive into a temporary directory (`mktemp -d`).
   - If the `people` layer is used, run `test -s "<restore>/brain/people.sqlite" && sqlite3 "<restore>/brain/people.sqlite" "PRAGMA quick_check;"`. The `test -s` matters: `sqlite3` quietly creates a missing file and then calls it `ok`. Then run `khudi doctor --dir "<restore>/brain"`.
   - Confirm `ok`, then remove the temporary directory.

---

## 3. Open loops, the week ahead, and contacts
1. **`open-loops.md`:** review open `WAIT` items past their due date, close confirmed `DONE` items, and qualify out stale leads cleanly as `QUALIFIED OUT` (never delete closed decisions; never invent `BOOK` or `PARK`).
2. **`week-ahead.md`:** prune resolved horizon notes older than `~14 days`, verify `±4 day` and `±1 month` commitments.
3. **Contacts, if the `people` layer is on (`khudi-social-loop`):**
   - Audit roles (`>90 days` stale), active/engaged links (`>30 days`), conversation hooks (`>21 days`), and work contacts (`>365 days`).
   - Run `khudi people merge-queue` and resolve obvious duplicates explicitly via `khudi people merge KEEP DROP --source "user-said"`.
   - Review pending `candidate` stages (`stage-confirm` only with user confirmation).

---

## 4. The Sunday Dreaming pass
See what is waiting:
```bash
khudi dream --status
```
- Confirm that the nightly passes succeeded, with no backlog of uncovered evenings. If some were missed, the Sunday pass covers the ground, *and* you find out why: a broken schedule stays broken until somebody looks. Say so in the report.
- Run the **full Sunday pass** with `khudi-dream`, in its own session: consolidation, links across lanes, and a separate Contrarian who attacks every proposed principle. Keep suggestions in `dreams.md` for review on request.
- Record completion via `khudi dream --mark-done` (or `khudi dream --handback "<reason>"` if a blocker remains; never advance cutoffs on failed passes).

---

## 5. Broken-Link, Doctor & Leak Health Check
Run local diagnostics and verify zero broken links or accidental PII leaks:
```bash
khudi doctor
khudi lint --leak-check
```
- If you maintain custom skills in `brain/skills/` or a custom Layer, run `khudi lint --dir <layer> --leaks-only` and check that all relative skill/doc links resolve (`khudi-make-layer` / `khudi-test-tool` skills).

---

## 6. Upstream `khudi update --check` Approval Prompt
Check for updates to Khudi and to installed layers without mutating anything silently:
```bash
khudi update --check
khudi layer list
```
- Summarise what changed upstream (commits, changelog notes, affected skills) and **ask the user for explicit approval** before running `khudi update --apply` or `khudi layer update`.
- Remind the user that updates never overwrite `~/.khudi/profiles/<name>/brain/` or `brain/skills/` overrides.

---

## 7. `khudi sync`, then one real recall
Finish every maintenance pass by re-projecting skills, rules, and hooks in every AI app and verifying FTS5 retrieval:
```bash
khudi sync
khudi hydrate "weekly maintenance" --limit 5
```
Report a crisp summary to the user: backup status, restore check status, snapshot health, open-loop closures, dreaming status, lint result, and any pending update awaiting their `"yes"`.
