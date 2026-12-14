# Changelog

All notable releases of Khudi (`dsq.studio`) are documented here so `khudi update` can show clearly what improved for newer models and workflows.

## v0.6.1

* **Your rules now reach the AI every session:** Core Principles, standing rules and tastes, and topic names are sent whole at session start and again after compaction, instead of only when a prompt shared a keyword with them. `khudi hydrate --task <topic>` prints that topic's full playbook. Run `khudi sync` once to add the new Claude Code `SessionStart` hook.
* **Codex reads Khudi now:** the rule lives in a marked block inside `~/.codex/AGENTS.md`; your own text there is left alone.
* **Import reads real Antigravity chats** and skips machine-written turns in Claude Code logs. Sources that yield nothing are reported.
* **Safer layers and Hub:** a layer cannot replace an existing skill without `--override`, same-named layers from two owners stay apart, layer pages are sandboxed, and the Hub rejects foreign host names.
* **24 Single-Job Skills (`12 agent/` + `12 packs/`):** split multi-duty guides into crisp, zero-context single-job skills: added `outbox-and-gates`, `dreaming-autonomous`, `wisdom-distillation`, `cli-and-tool-testing`, and `negative-space-and-retro` under `agent/`, and `social-capital-loop`, `inbox-triage`, `morning-brief`, `calendar-and-loops`, `migrate-my-skills`, `layer-authoring`, and `weekly-maintenance` under `packs/` (replacing `agent/dreaming`, `packs/calm-attention`, and `packs/pack-authoring`).
* **Clear Layering & Privacy Tiers:** separated the overloaded term "Layer" cleanly. **Shared / Private / Live tasks** now name the three privacy and storage tiers, while a **Layer** strictly means a compartmentalised package folder or repo (`skills/` + optional `tools/`, `stubs/`, `ui/`, `pack.toml`). Kept `Dockerfile` strictly for Glama MCP directory grading and removed container hosting framing so Khudi stays clearly local-first.
* **15-Tool MCP Server + Resources & Prompts (`khudi mcp`):** expanded the stdio MCP server from 6 to **15 tools** (plus MCP Resources and Prompts) so shell-less MCP clients can read and write Memory, Open Loops, Dreaming state, Codex, Doctor, and Layers without needing bash.
* **Tracked Dreaming (`khudi dream`) & Multi-Device Hygiene (`khudi merge-inbox`):** added per-profile Dreaming state tracking in `~/.khudi/profiles/<name>/dream-state.json` (`khudi dream --status | --mark-done | --handback`) with pull-based nudges during hydrated chats (automated `~18:10` / Sunday runs use your tool's own scheduler or cron), separate Core Principles (L0) Approver/Contrarian review, and `khudi merge-inbox` to fold per-device `inbox-<host>.md` appends safely.
* **Social Codex Fidelity & Safe Sync (`khudi codex snapshot`):** exposed all 5 stages of the Social Capital Loop (`Warmth`, `Proof`, `Bridge`, `Option`, `Win`), enforced sourced evidence for warmth and verified Proof gates (`proof-add`, `proof-verify`), fixed Dijkstra path weights (`knows` d1=1.0, d2=3.0, excluding `member_of`), hardened `forget` with `secure_delete` and per-DB salted DNC hashes (`dnc-check`), prevented non-clobbering writes, and added atomic `khudi codex snapshot` for Syncthing.
* **Simplified `khudi-layer-example`:** replaced the household sample with a clean, neutral `weekly-review` layer (`pack.toml`, `skills/weekly-review/SKILL.md`, `tools/weekly_review.py` with dry-run/`--go`, and `tests/test_weekly_review.py`).

## v0.6.0

* **Layer Manager (`khudi layer`):** install, update, and remove community or local layers symmetrically with `khudi layer add <owner/repo>`, `khudi layer update`, `khudi layer remove <owner/repo>`, `khudi layer list`, and `khudi layer install-deps`. Each layer can bundle skills, starter `stubs/`, local scripts in `tools/`, optional `[requires]` binary checks (Nix/`brew`/`apt`), and Hub UI cards.
* **Custom layers inside the Hub UI (`/layers/<slug>/`):** layers providing `ui/index.html` and `[ui]` metadata automatically appear as live cards on `/` alongside Wisdoms, Codex, and Social Loop.
* **Public Template Repository:** [`dsqstudio/khudi-layer-example`](https://github.com/dsqstudio/khudi-layer-example) provides a ready-to-fork starter layer repository.
* **6-Tool TDQS-Upgraded MCP Server:** expanded `khudi mcp` from 3 to 6 cleanly separated lifecycle tools (`khudi_init`, `khudi_hydrate`, `khudi_append`, `khudi_supersede`, `khudi_lint`, `khudi_status`) with rich parameter semantics and annotations.
* **Onboarding Hub UI Nudge:** automatic Turn-1 nudges invite newcomers directly into `khudi ui` (`http://127.0.0.1:8420/`) alongside Day-0 transcript import and custom `brain/skills/`.
* **Fully backwards compatible:** existing `~/.khudi/` brains, `log.md`, `khudi.toml` settings, and CLI flags continue to work unchanged.

## v0.5.x

* `v0.5.2`: Automatic Turn-1 onboarding nudges, Claude Code marketplace direct install (`claude plugin validate .`), PyPI update-check fallback, Dragon-Cat emblem, and full chronological human-first mdBook rewrite (`brain/skills/` Private overrides added on `main`).
* `v0.5.0`–`v0.5.1`: Zero-dependency PyPI package (`uv tool install khudi` / `uvx khudi mcp`), Official MCP Registry (`io.github.dsqstudio/khudi`), and Glama listing.

## v0.4.x

* `v0.4.0`–`v0.4.1`: Consensus Research skill, `verify-first` cross-linking, weekly `backup_status()` nudges, Nocturnal Web Hub (`/` Hub Launcher, `/wisdoms/`, 6-tab `/codex/`, `/social/`), workspace `scope:` awareness, multi-turn variety rotation, and `khudi import --discover` transcript liberation.
