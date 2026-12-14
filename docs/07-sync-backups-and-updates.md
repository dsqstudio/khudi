# 07 · Keeping It Safe: Syncing, Backups & Updates

Once Khudi starts holding real decisions, curated playbooks, and relationship notes, keeping that brain portable and safe matters just as much as writing good rules. Everything lives inside `~/.khudi/` as plain Markdown files and standard SQLite databases, so protecting it takes minutes and zero proprietary software.

## Multi-Device Sync With Syncthing & `khudi codex snapshot`

If you work across a laptop, a desktop workstation, and a Linux host, **Syncthing** syncs `~/.khudi/profiles/<name>/brain/` cleanly over encrypted peer-to-peer tunnels with no third-party cloud holding your keys.

Because live SQLite write-ahead logs and file locks are specific to a running OS process, keep live database files local to each machine by adding a `.stignore` file inside each synced `brain/` folder:

```gitignore
khudi.sqlite*
codex.sqlite*
*.lock
last-backup
```

* Canonical Markdown (`WISDOM.md`, `playbooks.md`, `log.md`, `index.md`, `dreams.md`, `open-loops.md`) and `brain/tools/` travel safely everywhere.
* Each machine automatically rebuilds its own fast `khudi.sqlite` index from Markdown whenever `khudi hydrate` runs.
* For your relationship graph (`codex.sqlite`), run **`khudi codex snapshot`**. It uses SQLite's online `.backup()` API to write `snapshots/codex-latest.sqlite.tmp`, verifies integrity with `PRAGMA quick_check`, and atomically renames it to `snapshots/codex-latest.sqlite` so Syncthing syncs a clean, uncorrupted database file across machines.
* If two computers might append entries while temporarily offline from one another, write from secondary hosts with `khudi append --inbox <hostname>` so Syncthing never produces `.sync-conflict-*` collisions in `log.md`, then fold those inbox files cleanly on your primary machine with `khudi merge-inbox --check` and `khudi merge-inbox`.

## Why Sync Is Not a Backup (`rclone` & Tested Restores)

Peer-to-peer sync replicates accidental deletions and clumsy edits just as faithfully as good ones. Even with Syncthing file versioning enabled, keep an independent weekly encrypted snapshot of `~/.khudi/` (including `codex.sqlite`):

```bash
rclone copy ~/.khudi crypt-remote:khudi-backup/$(date +%F) && touch ~/.khudi/last-backup
```

Always chain `&& touch ~/.khudi/last-backup` so a failed upload never marks the backup timestamp as fresh. Follow the tested-restore rule in `khudi-own-your-tech` and `khudi-weekly-maintenance`: an untested backup is not a backup, so periodically restore one snapshot into a temporary folder and run `khudi lint --dir ... --no-state` to prove it reads cleanly.

If you prefer local archive snapshots to external drives, a dated `tar` archive followed by `&& touch ~/.khudi/last-backup` works identically. Whenever a week passes with personal entries added or updated since that timestamp, `khudi hydrate` appends a gentle footer nudge reminding you once to snapshot `~/.khudi/`.

## Safe Shared Updates (`khudi update`)

AI models evolve rapidly, and **Shared** skills and tools inside Khudi evolve alongside them. Because Khudi separates **Shared** system files from **Private** `brain/` files, you can review and apply upstream improvements without overwriting a single line of your personal memory.

`khudi hydrate` and `khudi doctor` run a cached update check (at most once every 24 hours; set `KHUDI_NO_UPDATE_CHECK=1` or `--offline` to disable). When newer commits or a newer PyPI release exist, Khudi flags it quietly so your AI tells you what changed and asks before updating:

```bash
khudi update --check    # show upstream changes without modifying anything
khudi update --apply    # update Shared skills + git-backed installed layers (never touches brain/)
```

You can also update any individual layer directly with `khudi layer update <layer>`. When installed from PyPI (`uv tool install khudi` or `pip install khudi`), `khudi update --apply` still updates git-backed installed layers and re-syncs your skills cleanly while printing the exact core package upgrade hint (`uv tool upgrade khudi && khudi sync`).

With daily operation, syncing, backups, and updates handled cleanly, the final chapter steps back to share the philosophy behind Khudi's name and a complete tour of its internal architecture. Continue to [Chapter 08 · Philosophy & Architecture Under the Hood](08-philosophy-and-architecture.md).
