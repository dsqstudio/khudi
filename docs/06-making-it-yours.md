# 06 · Making It Yours: Profiles, Tools & Custom Packs

Khudi is built to grow around you, not to box you inside someone else's template. Every starter rule, focus preset, pack, and script is something you are meant to edit, overrule, or replace whenever your judgement sharpens.

## Edit Starter Defaults Without Hesitation

On `khudi init`, Khudi seeds `~/.khudi/profiles/<name>/brain/` with eight starter wisdoms (`packs/starter-wisdoms/SKILL.md`), such as answering first, verifying sources, drafting before sending, and checking peer-reviewed consensus. Treat those as scaffolding rather than law. Whenever one feels wrong for how you work, tell your AI to supersede it with your own Two-Voice entry, or edit your `playbooks.md` and `WISDOM.md` directly and run `khudi lint`.

## Override Built-In Skills & Add Personal Skills (`brain/skills/`)

Never edit files directly inside Layer 1 (`agent/` or `packs/`), because `git pull` or `khudi update` can conflict with edits there or overwrite copied bundle files. Instead, Khudi borrows Spacemacs's layering rule: **your private Layer 2 directory always wins over Layer 1.**

Whenever you want to customise a built-in skill (for example, adjusting `clear-writing` to match your exact industry voice) or create a brand-new personal skill (such as cooking, fitness, language study, or quarterly budgeting):

1. Write or ask your AI to generate `~/.khudi/profiles/<name>/brain/skills/<skill-name>/SKILL.md`.
2. Run `khudi sync` so Khudi projects your version across every detected harness (when a name matches Layer 1, your copy in `brain/skills/` replaces the built-in copy cleanly) and indexes it into `khudi.sqlite`.
3. Update Layer 1 anytime with `khudi update --apply`, knowing `brain/skills/` stays untouched.

## Isolate Work and Personal Lives With Profiles

When you want **total separation** between your day job, a client studio, and private household notes, create separate named profiles:

```bash
khudi init --profile personal
khudi init --profile studio
```

Each profile owns its own isolated `brain/` directory, `khudi.sqlite` recall index, and `codex.sqlite` graph under `~/.khudi/profiles/<name>/`. Switch profiles anytime by passing `--profile <name>` or setting `KHUDI_PROFILE=<name>` in a project's shell environment.

## Build Small Deterministic Tools (`make-the-tool`)

Every repeating task does not belong inside a raw AI prompt, and every repeating task does not need a full application either. `agent/make-the-tool/SKILL.md` teaches your AI to step through four quiet checks before writing a single line of code:

1. **Check the self first:** query `khudi hydrate`, read `WISDOM.md` and `playbooks.md`, and inspect `brain/tools/` so any script respects your taste, privacy boundaries, and existing helpers.
2. **Weigh simpler paths first:** ask whether deleting a manual step, using a plain spreadsheet, pairing with an existing battle-hardened Unix utility (`sqlite3`, `rclone`, `rg`, `jq`), or integrating cleanly with a SaaS tool already solves the problem better.
3. **Align on requirements before coding:** propose one tight 80/20 design and ask only the 1 to 3 open choices that genuinely change what gets built, logging durable tastes with `khudi append`.
4. **Write small, inspectable scripts in `brain/tools/`:** keep dashboards read-only (`?mode=ro` in SQLite), strip private tokens on export, skip pointless writes, and let `khudi hydrate` automatically index `brain/tools/` so future chats remember your helper exists.

## Package & Share Custom Packs (`pack-authoring`)

If you build a workflow that would help your team, a friend, or clients, Khudi follows a clean Spacemacs-style separation between **system craft** and **personal data**:

| Layer | Where it lives | Ships or shares? | Contents |
| :--- | :--- | :--- | :--- |
| **Layer 1 · System** | `agent/`, `packs/`, or a custom pack repo | Yes | `SKILL.md` recipes, schemas, CLI helpers, and blank `stubs/` |
| **Layer 2 · Personal** | `~/.khudi/profiles/<name>/brain/` | **Never** | Your `WISDOM.md`, `playbooks.md`, `log.md`, `khudi.sqlite`, `codex.sqlite`, `tools/` |
| **Layer 3 · Tasks** | `brain/open-loops.md` | **Never** | Active errands, waiting-on threads, buys, and live calendar holds |

When packaging a pack with `packs/pack-authoring/SKILL.md`, pick between two clean shapes:

* **Option A (Skill Pack + Blank Stubs, default):** share your `SKILL.md` recipes plus empty Markdown templates. Recipients add the folder path to `skill_packs` in `~/.khudi/khudi.toml`, run `khudi sync`, and grow their own Two-Voice log from clean ground.
* **Option B (Skills + Empty Specialist Shells):** include clean, unpopulated specialist roles alongside Option A for teams that want coordinated specialist subagent flows from Day 1.

Before sharing any pack publicly or with a collaborator, always run the built-in leak guard:

```bash
khudi lint --dir <path-to-stubs> --no-state --leak-check
```

You can also place private names, domains, or strings inside host-local `~/.khudi/leak-denylist.txt` (never committed to git) so `khudi lint --leak-check` refuses to let personal context slip out by mistake.

Now that your tools, profiles, and packs are shaped the way you want, you need to keep them synced across machines, backed up safely, and updated cleanly without touching your brain. [Chapter 07 · Keeping It Safe: Syncing, Backups & Updates](07-sync-backups-and-updates.md) shows how.
