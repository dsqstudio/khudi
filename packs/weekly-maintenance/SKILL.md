---
name: weekly-maintenance
description: >-
  Use on a weekly / Sunday maintenance cadence (or when asked to run a system
  health check): verify encrypted backup + tested restore, create a clean
  khudi codex snapshot, audit open-loops and claim freshness, run/verify the
  Sunday Dreaming pass, check broken links and leaks, prompt for upstream
  khudi update approval, and run cross-harness khudi sync.
---
# Weekly Maintenance (Sunday Rhythm)

A local-first system stays trustworthy when maintenance is light, deterministic, and weekly. Run this seven-step Sunday routine (or trigger it anytime via *"Run weekly maintenance"*) so backups, snapshots, Codex freshness, Dreaming, and harness links never drift silently.

---

## 1. Weekly Backup & Tested-Restore Check
Sync (Syncthing, Drive, Dropbox) is **not** a backup.

1. Run your encrypted off-site or local archive backup, chaining `last-backup` with `&&` so failures never stamp falsely (`khudi-own-your-tech` skill):
   ```bash
   rclone copy --immutable ~/.khudi "crypt-remote:khudi-backup/$(date +%F)" && touch ~/.khudi/last-backup
   # Or: tar -czf "$HOME/Backups/khudi-$(date +%F).tar.gz" -C "$HOME" .khudi && touch ~/.khudi/last-backup
   ```
2. **Tested-restore check (at least monthly, or whenever backup scripts change):**
   - Extract the latest archive into a temporary directory (`mktemp -d`).
   - Run `sqlite3 "<restore>/codex.sqlite" "PRAGMA quick_check;"` (if Codex is initialised) and `khudi doctor --dir "<restore>/brain"`.
   - Confirm `ok`, then remove the temporary directory.

---

## 2. Multi-Device Hygiene: `khudi merge-inbox` & `khudi codex snapshot`
If you sync across multiple devices (Syncthing, Drive, Dropbox), merge any per-device inbox appends first and refresh your Codex snapshot:
```bash
khudi merge-inbox --check
khudi merge-inbox
khudi codex snapshot
```
- `khudi merge-inbox` safely folds per-device append inbox files into `log.md` without losing concurrent edits.
- `khudi codex snapshot` uses SQLite `.backup()` -> `PRAGMA quick_check` -> atomic rename to `snapshots/codex-latest.sqlite`, safe for Syncthing replication and read-only Hub UI browsing without touching live WAL locks (`khudi-codex` skill).

---

## 3. Open-Loops, Horizon & Codex Freshness Audit
1. **`open-loops.md`:** review open `WAIT` items past their due date, close confirmed `DONE` items, and qualify out stale leads cleanly as `QUALIFIED OUT` (never delete closed decisions; never invent `BOOK` or `PARK`).
2. **`week-ahead.md`:** prune resolved horizon notes older than `~14 days`, verify `±4 day` and `±1 month` commitments.
3. **Codex freshness (`khudi-social-capital-loop` skill):**
   - Audit roles (`>90 days` stale), active/engaged links (`>30 days`), conversation hooks (`>21 days`), and work contacts (`>365 days`).
   - Run `khudi codex merge-queue` and resolve obvious duplicates explicitly via `khudi codex merge KEEP DROP --source "user-said"`.
   - Review pending `candidate` stages (`stage-confirm` only with user confirmation).

---

## 4. Autonomous Dreaming Sunday Full Pass
Check the state of `~/.khudi/dream-state.json`:
```bash
khudi dream --status
```
- Confirm nightly consolidation passes succeeded (no `N evenings uncovered` backlog) and run or verify the **Sunday full pass** (`khudi-dreaming-autonomous` skill: nightly consolidation + cross-lane synthesis + separate L0 Approver/Contrarian review).
- Record completion via `khudi dream --mark-done` (or `khudi dream --handback "<reason>"` if a blocker remains; never advance cutoffs on failed passes).

---

## 5. Broken-Link, Doctor & Leak Health Check
Run local diagnostics and verify zero broken links or accidental PII leaks:
```bash
khudi doctor
khudi lint --leak-check
```
- If you maintain custom skills in `brain/skills/` or a custom Layer, run `khudi lint --dir <layer> --leaks-only` and check that all relative skill/doc links resolve (`khudi-layer-authoring` / `khudi-cli-and-tool-testing` skills).

---

## 6. Upstream `khudi update --check` Approval Prompt
Check for **Shared** defaults and installed community Layer updates without mutating anything silently:
```bash
khudi update --check
khudi layer list
```
- Summarise what changed upstream (commits, changelog notes, affected Shared skills) and **ask the user for explicit approval** before running `khudi update --apply` or `khudi layer update`.
- Remind the user that Shared updates never overwrite `~/.khudi/profiles/<name>/brain/` or `brain/skills/` overrides.

---

## 7. Cross-Harness `khudi sync` & Smoke Recall
Finish every maintenance pass by re-projecting skills, rules, and hooks across all detected harnesses and verifying FTS5 retrieval:
```bash
khudi sync
khudi hydrate "weekly maintenance" --limit 5
```
Report a crisp summary to the user: backup status, restore check status, snapshot health, open-loop closures, dreaming status, lint result, and any pending update awaiting their `"yes"`.
