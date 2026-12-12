# 07 · Authoring, Sharing & Syncing Packs

Khudi borrows its architecture from **Spacemacs**: keep the core lean, put reusable intelligence into cleanly layered packs, and never cross the boundary between **system craft** and **your private life**.

## Layer 1 vs Layer 2 vs Layer 3
- **Layer 1 (System, shareable):** skills (`SKILL.md`), database schemas (`packs/codex/schema.sql`), CLI tools (`khudilib/`), and blank `stubs/`.
- **Layer 2 (Personal, private):** everything inside `~/.khudi/profiles/<name>/brain/`.
- **Layer 3 (Live tasks, private):** `brain/open-loops.md` and live schedules.

Because Layer 1 never holds personal state, anyone can share a custom pack, or deliver a tailored setup to a friend, team, or client, and push Layer 1 improvements safely via git without overwriting their `brain/`.

## Two Packaging Shapes (`packs/pack-authoring/SKILL.md`)
1. **Option A (Skill Pack + Blank Stubs, default):** share your `SKILL.md` modules plus empty Markdown headers. Recipients register the folder in `skill_packs` inside `~/.khudi/khudi.toml`, run `./khudi sync`, and build their own Two-Voice log from scratch.
2. **Option B (Skills + Empty Specialist Shells):** add clean, unpopulated specialist lane prompts alongside Option A for teams or power users who want multi-lane routing on Day 1.

Before publishing any custom pack, always run `./khudi lint --dir <stubs> --no-state --leak-check` (and keep any private words in host-local `~/.khudi/leak-denylist.txt`, never checked into git) so emails, phone numbers, keys, or personal names never ship by accident.

## Multi-Device Sync with Syncthing
If you use Khudi across a laptop, workstation, and Linux server, sync `~/.khudi/profiles/<name>/brain/` with **Syncthing**, while keeping derived SQLite indexes and locks host-local via `.stignore`:

```gitignore
khudi.sqlite*
codex.sqlite*
*.lock
last-backup
```

- Markdown files stay canonical and inspectable on every device (`khudi.sqlite` rebuilds automatically on each machine when `khudi hydrate` runs).
- If two devices append at the exact same moment offline, write from secondary hosts with `./khudi append --inbox <hostname>` to avoid `.sync-conflict-*` noise.
- Pair Syncthing (versioning enabled) with weekly snapshots (`rclone` or `tar`), because **sync replicates deletes just as fast as edits**.
