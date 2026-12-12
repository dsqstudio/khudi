# 05 · Packs & Profiles (Layer Separation)

Khudi separates what is **reusable craft** from what is **yours alone** across three strict layers:

| Layer | Where it lives | Ships / shareable? | Contents |
|---|---|---|---|
| **Layer 1 · System** | `agent/` and `packs/` in this repo | Yes (MPL-2.0) | Generic `SKILL.md` recipes, `codex/schema.sql`, blank `stubs/` |
| **Layer 2 · Personal** | `~/.khudi/profiles/<name>/brain/` | **Never** | Your `WISDOM.md`, `playbooks.md`, `log.md`, `people.md`, `week-ahead.md`, `khudi.sqlite`, `codex.sqlite`, `tools/` |
| **Layer 3 · Tasks** | `brain/open-loops.md` | **Never** | Live errands, tickets, waits, buys, and calendar holds |

## Where Packs Are Installed &amp; What Starts Included

When you run `./khudi init`, two things happen automatically:

1. **Skills project to your AI tools:** `khudi sync` links the skills in `agent/` and `packs/` into every detected harness (`~/.claude/skills`, `~/.gemini/antigravity/skills`, `~/.cursor/skills`, `~/.codex/skills`, `~/.rakazo/skills`).
2. **Your brain is seeded with editable defaults:** six opinionated starter wisdoms (`starter-wisdoms`), plus batteries-included packs for **Calm Attention**, **Codex** (local SQLite relationships &amp; social capital), **Smart Shopper**, **Groceries &amp; Meals**, and **Own Your Tech**.

Everything is yours to shape: edit any rule, adjust `skill_packs` in `khudi.toml` or remove synced skill links you do not need, supersede defaults with `khudi append`, or add your own house skills in `brain/skills/`.

## Profiles Without Bleed
Different seasons or hats deserve clean boundaries. Khudi stores profiles in `~/.khudi/khudi.toml`:

```bash
./khudi init --profile personal
./khudi init --profile studio
```

Each profile gets its own isolated `brain/` directory, SQLite databases, and `khudi.sqlite` index. Switch or target profiles explicitly with `--profile <name>` or `KHUDI_PROFILE=<name>`.

Before sharing a custom skill or tool back to a community or team, always run `./khudi lint --leak-check` to make sure no emails, phone numbers, card digits, or API keys slipped into your Markdown files.
