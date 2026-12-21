# Own your tech

You should never have to ask permission from a SaaS vendor to read your own notes, export your own history, or switch AI models. Keep your memory, relationships, and workflows in open, local-first formats you can inspect, back up, and move between tools in minutes.

---

## 1. Local-First Formats Outlive Apps
- **Notes & rules:** plain UTF-8 Markdown (`~/.khudi/profiles/<name>/brain/`). Readable in 50 years with any text editor.
- **Structured indexes & graphs:** local SQLite (`khudi.sqlite`, `people.sqlite`) backed by plain `.sql` schemas.
- **Free to switch:** because your brain is local Markdown + SQLite + stdio MCP (`khudi mcp`), you can switch or pair any AI app or model side by side without losing continuity or trusting proprietary cloud "memory" caches (treat vendor chat memories as disposable caches; `log.md` is canonical).

---

## Moving to another computer

Copy only trusted `~/.khudi/khudi.toml`, `khudi.lock` and `mcp.toml` (when present), and the chosen `profiles/<name>/brain/`. Check paths, external folders and layer sources. Run `khudi init`, then review `khudi mcp use NAME` locally before connecting tools. Sign in within each app. Leave app receipts, live databases, checkouts and machine state out of live sync. `khudi sync` applies local files to supported apps.

## 2. Five Capability Planes (Portable Architecture)

| Plane | Sovereign Principle | Practical Choice |
|---|---|---|
| **Mail & Calendar** | Own transport and keep rules/tone outside provider filters | Standard IMAP/SMTP and CalDAV, or well-behaved provider connectors; keep triage rules in Khudi Private tier |
| **Storage & Multi-Device Sync** | Peer-to-peer sync with conflict visibility; never sync live WAL DBs | Syncthing over `brain/` with `.stignore` excluding the live files only, `people.sqlite*` and `*.lock` (a wider `*.sqlite*` would also stop the snapshot that is meant to travel), plus `khudi people snapshot` |
| **Backups** | Versioned, encrypted, off-site (**sync is not backup**) | Weekly `rclone` crypt copy or `tar` archive to separate physical/off-site storage |
| **Domain & Identity** | Never tie personal/business identity to a vendor subdomain | Own your domain name and DNS records so changing mail or web hosts never breaks your address |
| **Runtime & Scripting** | Reproducible, inspectable local tooling | Plain POSIX shell / stdlib Python / optional Nix; avoid heavy runtime lock-in for simple tasks |

---

## 3. Battle-Hardened Unix Tools Before Bespoke Code

Reach for standard, battle-hardened Unix tools before writing custom code or installing a new dependency:
- **`sqlite3`** for querying, `.backup()`, and `PRAGMA quick_check` integrity checks.
- **`rclone`** for encrypted off-site backups (`crypt` remotes) with checksum verification.
- **`rg`** (ripgrep) for fast, ignore-aware text search across Markdown logs and repos.
- **`tmux`** for persistent long-running sessions and logs.
- **`tar`**, **`jq`**, and **`flock`** for portable archives, JSON inspection, and safe file locking.

---

## 4. Shell Safety & Backup Commands (`&&`, Never Separate Lines)

Cloud sync (Syncthing, Drive, Dropbox) replicates accidental deletions immediately. Keep real versioned backups, and **never mark a backup fresh unless the copy actually succeeded**:

```bash
# CORRECT: && guarantees last-backup updates ONLY if rclone exits 0
set -euo pipefail
rclone copy --immutable ~/.khudi "crypt-remote:khudi-backup/$(date +%F)" && touch ~/.khudi/last-backup

# Or local portable archive with chained stamp
tar -czf "$HOME/Backups/khudi-$(date +%F).tar.gz" -C "$HOME" .khudi && touch ~/.khudi/last-backup
```

**Never** write `rclone copy ...` and `touch ~/.khudi/last-backup` on separate unchained lines; if `rclone` fails, an unchained `touch` falsely tells `khudi doctor` your backup is fresh. Keep secret/env files at `chmod 0600` and directories at `chmod 0700`.

---

## 5. The Tested-Restore Rule & Weekly Backup Nudge

> **A backup untested is not a backup.**

Periodically (the weekly check-up in [SKILL.md](SKILL.md) does this):
1. Restore the latest `rclone` or `tar` archive into a **temporary directory** (`mktemp -d`).
2. Verify SQLite integrity: `test -s <restore>/.khudi/profiles/default/brain/people.sqlite && sqlite3 <restore>/.khudi/profiles/default/brain/people.sqlite "PRAGMA quick_check;"`. Without `test -s`, `sqlite3` creates a missing file and calls it `ok`.
3. Verify Markdown brain health: `khudi doctor --dir <restore>/.khudi/profiles/default/brain`.
4. Clean up the temporary directory (`rm -rf`).

`khudi doctor` and Khudi's 7-day nudge check `~/.khudi/last-backup` so you get one calm weekly reminder if backups go stale.
