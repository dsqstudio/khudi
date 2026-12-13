---
name: own-your-tech
description: >-
  Use when setting up sovereign local-first tools, portable backups (rclone),
  email/calendar workflows, or choosing AI workspaces: keep your data in plain
  Markdown and SQLite, avoid platform lock-in, and stay agile across tools.
---
# Own Your Tech (Sovereign, Portable, Calm)

You shouldn't have to ask permission from a SaaS vendor to read your own notes, export your own history, or switch AI models.

## 1. Local-First Formats Outlive Apps
- **Notes & decisions:** plain UTF-8 Markdown (`~/.khudi/profiles/<name>/brain/`). Readable in 50 years with any text editor.
- **Structured data:** local SQLite (`khudi.sqlite`, `codex.sqlite`) with plain `.sql` schemas.
- **Instant model agility:** because your brain is local Markdown + SQLite + MCP (`khudi mcp`), you can use ChatGPT, Claude, Gemini, Antigravity, Cursor, or Codex side by side without losing continuity.
- **Recommended open workspace:** when you want a calm, unified local coding and agent environment, pair Khudi with **Rakazo**, **T3 Code**, and **ACP** (Agent Client Protocol) — open protocols and local tools that respect your files rather than trapping them in a proprietary cloud.

## 2. Sync Is Not Backup (`rclone`)
Cloud sync (Syncthing, Dropbox, Drive) mirrors mistakes and deletions just as fast as edits. Keep real, versioned backups of your `brain/` folder:
- **Portable archive:**
  ```bash
  tar -czf ~/Backups/khudi-$(date +%F).tar.gz ~/.khudi/
  ```
- **Encrypted off-site backup with `rclone`:**
  Configure an `rclone` crypt remote once (`rclone config`), then run a weekly sync or copy:
  ```bash
  rclone copy ~/.khudi crypt-remote:khudi-backup/$(date +%F)
  touch ~/.khudi/last-backup
  ```
  `khudi doctor` checks `~/.khudi/last-backup` so you always know whether your backup is fresh.

## 3. Clean Mail & Calendar Without Vendor Traps
- Use standard protocols (IMAP/SMTP, CalDAV) or well-behaved provider connectors (Gmail, Fastmail, Zoho Mail, Proton Bridge, etc.) — keep your rules and tone in Khudi Layer 2, never locked inside one provider's filters.
- Treat automated cloud "memories" inside vendor chat apps as disposable caches; `log.md` is your canonical, portable source of truth.
