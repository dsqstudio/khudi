---
name: make-tool
description: >-
  Use when a chore repeats, when steps are done by hand every time, or when
  the user asks for a script. Looks at the system and agrees on the need
  first, then builds one small standard-library tool (Super KISS) that shows
  what it will do before it does it, guards against duplicates, reads back
  what it wrote, and protects secrets.
---
# Make a small tool

Building a small, inspectable script is an **alignment pathway**: instead of asking an LLM to improvise fragile steps every session, you create one deterministic tool the user can read, test, and own forever. At the same time, **never automate too early**: one-off lookups, nuanced writing, and subtle judgement stay manual until a real workflow repeats 2–3 times.

## 0. Meta-Analyse & Gather Requirements BEFORE Writing a Tool

Do **not** jump straight into code when entering tool-building mode:
1. **Meta-analyse the system first:** run `khudi hydrate "<workflow>"`, read `WISDOM.md`, the user's playbook topic on tools or building (`khudi hydrate --task <topic>`), and inspect existing scripts (`brain/tools/` and installed layer `tools/`) so you know the user's real taste, privacy boundaries, and what already exists.
2. **Test the simplest aligned path:** before inventing a script, check whether deleting/merging a step, using standard Unix tools (`sqlite3`, `rg`, `awk`), or using an existing connector solves the root cleaner.
3. **Gather requirements with the user:** present one crisp 80/20 proposal (*problem removed, proposed inputs/outputs, privacy boundary, dry-run/mutation scope*) and ask **only the 1–3 genuine forks** that change what you build. Never interrogate over facts already logged in `log.md`.
4. **Ask to see the work before you build.** Have them walk you through the last real time. Then prove the tool by having them use it on a real task, not only by passing tests. A neat tool that nobody runs is a failure.
5. **Capture new alignment:** whenever the user locks a preference, constraint, or boundary during requirement gathering, log it with `khudi remember`.

## 1. Three-Tier Privacy Separation (Plus Clean Layer Packaging)

Keep personal data strictly isolated from shareable code:
- **Shared** (ships: e.g. built-in skills or a compartmentalised **Layer** package containing `skills/` + `tools/` + `tests/`): generic recipes, tools, and blank templates with **zero** personal names, emails, phones, addresses, calendar/account IDs, balances, or live tasks.
- **Private** (never ships: `~/.khudi/profiles/<name>/brain/`): `WISDOM.md`, `playbooks.md`, `log.md`, `people.md`, `week-ahead.md`, `brain/tools/`, `people.sqlite`. Tools read paths from CLI flags or environment variables (`KHUDI_DIR`, `KHUDI_HOME`), never hardcoded personal home paths.
- **Live tasks** (never ships): `open-loops.md` and ephemeral daily to-dos.

Run `khudi lint --leaks-only --dir <layer-or-repo>` before sharing any skill or layer.

A tool in a layer writes what it produces to the folder in `$KHUDI_LAYER_DATA`, which `khudi run` sets. That folder is in the user's brain, so their results never travel with the layer.

## 2. Mandatory Mutation-Safety Patterns

Every script that writes files, databases, tasks, or external APIs must implement these six guards:

1. **Dry-run default + explicit `--go`:** read inputs, run validation and duplicate checks, and print the planned diff (`DRY`) by default. Execute mutations **only** when `--go` is explicitly passed.
2. **Read live state + `>= 0.6` word-overlap duplicate guard (plain nouns before ref numbers):**
   - Before creating tasks or records, fetch **all** live items across every active/pending/completed state.
   - Normalise each title into significant words (`re.findall(r"[a-z0-9]+", s.lower())`, keeping tokens length `> 2` and excluding tiny stopwords like `the`, `and`, `for`).
   - Compute `overlap = len(want & have) / max(1, min(len(want), len(have)))`. Skip or refuse creation if `overlap >= 0.6`.
   - **Title ordering rule:** put plain-language nouns **before** reference numbers or amounts (for example `Wait: Harbour Lab invoice INV-2041` matches a live `Wait: Harbour Lab invoice` at `1.0`, whereas `Wait: Harbour INV-2041 $1200 booked…` could drop below `0.6` and create a duplicate!).
3. **Read-back after write:** after every create or update call, re-fetch the target record from the live store/API and assert that every requested field actually persisted (`"200 is not proof"`). Raise an error immediately on silent field drift.
4. **Backup before mutation:** snapshot existing files or directories (for example `<path>.bak-<timestamp>` or atomic temp file + `os.replace`) before overwriting or restructuring state.
5. **`0600` secrets handling:** store tokens and credential env files outside sync and git trees with `0o600` file permissions (`chmod 600`), refuse world-readable secrets, and never echo secret values or card digits to stdout, stderr, or logs.
6. **Idempotent import keys:** derive deterministic source keys (such as `sha256` of canonical source + `external_id`) so re-running an importer skips already-ingested rows cleanly without creating duplicates.

## 3. Super KISS & Standing Critique

- **Python 3 stdlib first** (`sqlite3`, `json`, `csv`, `urllib.request`, `pathlib`, `unittest`): zero third-party packages unless genuinely earned.
- **Keep views read-only (`dataviz`):** open SQLite with `?mode=ro`, write deterministically, and stay quiet on no-op.
- **Tighten periodically:** audit `brain/tools/` for unused or overlapping scripts, merge or retire dead tools cleanly (`test-tool`), and ship one concrete improvement rather than writing essays.
- **Layer Graduation:** when one domain accumulates `2+` related scripts in `brain/tools/` paired with recurring rules or playbooks, propose graduating the domain workflow into a standalone, zero-context portable **Layer** (`skills/` + `tools/` + `tests/` + `layer.toml`, validated with `khudi lint --dir <layer> --leaks-only` per the `khudi-make-layer` skill) so fresh agents across any tool can pick it up cleanly.
