# 05 · Packs & Profiles (Layer Separation)

Khudi separates what is **reusable system craft** from what is **yours alone** across three strict layers:

| Layer | Where it lives | Ships or shares? | Contents |
|---|---|---|---|
| **Layer 1 · System** | `agent/` and `packs/` in this repo | Yes (MPL-2.0) | Generic `SKILL.md` recipes, `codex/schema.sql`, blank `stubs/` |
| **Layer 2 · Personal** | `~/.khudi/profiles/<name>/brain/` | **Never** | Your `WISDOM.md`, `playbooks.md`, `log.md`, `people.md`, `week-ahead.md`, `khudi.sqlite`, `codex.sqlite`, `tools/` |
| **Layer 3 · Tasks** | `brain/open-loops.md` | **Never** | Live errands, tickets, waits, buys, and calendar holds |

## Where Packs Install & What Starts Included

Running `./khudi init` or `./khudi sync` sets up two things automatically:

1. **Skills, always-on rules, and hooks project to your AI tools:** Khudi syncs `agent/` and `packs/` skills plus concise always-on rules (`khudi.mdc` with `alwaysApply: true` for Cursor, `khudi.md` elsewhere) across all 8 supported harnesses (**Claude Code, Cursor, Antigravity, Codex, T3 Code, Hermes, OpenClaw, and Rakazo**), and wires a `UserPromptSubmit` hook (`khudi hook`) in Claude Code.
2. **Your brain is seeded with editable defaults:** eight opinionated starter wisdoms (`starter-wisdoms`), plus batteries-included packs:
   - **Calm Attention & Master of the Pack (`packs/calm-attention/`):** human-first labelled-bullet packs (no markdown tables in chat), strict kill list, deltas-only Morning Pulse, *eyes-only* social feeds, quiet inbox triage, and ±4 day horizon grounding.
   - **Consensus Research (`packs/consensus-research/`):** peer-reviewed consensus checks via Consensus (`consensus.app`) and primary scholarly indexes (meta-analyses and RCTs over blogs) paired with `verify-first`.
   - **Clear Writing (`agent/clear-writing/`):** full `SKILL.md` + `process.md` combining STE100 clarity with DEAR/AAA prose, infer-and-skip, get-info stop gate, and blind-reader hygiene.
   - **Codex & Social Capital Loop (`packs/codex/`):** local `khudi codex` CLI, Dijkstra intro paths, candidate-vs-confirmed stages, hashed DNC, and the 6-tab `/codex/` + `/social/` Web UI.
   - **Smart Shopper, Groceries & Meals, Own Your Tech, and Pack Authoring:** mindful buying pauses, high-protein vegan batch staples, encrypted `rclone` backups, and Spacemacs-style custom pack sharing.

Everything is yours to shape: Khudi celebrates whenever you bend or overwrite its defaults to reach your own self-alignment. Edit any rule, supersede starter wisdoms with your real preferences, adjust `skill_packs` in `~/.khudi/khudi.toml`, or write your own private house skills under `brain/skills/`.

## Profiles & Focus Modes Without Bleed
Different hats deserve clean isolation. You can either focus a single profile with `--focus` or run separate profiles in `~/.khudi/khudi.toml`:

```bash
# Focus one profile (turns off unrelated household or multi-agent dev packs)
./khudi init --focus work
./khudi sync --focus personal

# Or isolate work and personal brains completely
./khudi init --profile personal --focus personal
./khudi init --profile studio --focus work
```

- `work`: disables `groceries-and-meals` and `smart-shopper`, foregrounding memory, coding, writing, Consensus research, pack generation, and professional Codex relationships.
- `personal`: keeps `bench-collaboration` quiet while spotlighting personal memory, calm attention, household life, Codex, and research.
- `both`: enables every layer.

Each profile keeps its own separate `brain/` directory, `khudi.sqlite` index, and `codex.sqlite` graph. Target any profile explicitly via `--profile <name>` or `KHUDI_PROFILE=<name>`.
