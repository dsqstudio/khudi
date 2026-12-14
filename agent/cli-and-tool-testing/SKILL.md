---
name: cli-and-tool-testing
description: >-
  Use when designing, hardening, or testing CLIs and scripts: validate inputs
  before network calls, enforce strict 0/1/2/3 exit codes, stop cleanly on auth
  errors, stay quiet on no-op, support env path overrides, write offline fixture
  contract self-tests and doc-lint anchor checks, refuse cleanly in retired
  tools, and verify positive controls beyond HTTP 200.
---
# CLI Discipline & Tool Testing

Tools fail safely when they reject bad inputs early, exit with clear codes, test offline against real fixtures, and verify every mutation on read-back instead of trusting `"200 OK"`.

## 1. Validate Inputs Before Network Calls

Never open a socket, authenticate, or mutate row 1 of a batch before checking the entire input:
- Validate CLI arguments, JSON/CSV spec structure, required fields, allowed enums, and forbidden patterns (for example refusing a task title containing `"send"`) up front.
- For batch updates, pre-check **every** row against live expected state (`expectTitle` / version / lock) *before* applying the first write so a bad third row cannot leave rows 1–2 half-applied.

## 2. Strict Exit Codes (`0 / 1 / 2 / 3`)

| Exit code | Meaning | Example |
|---|---|---|
| `0` | Success / clean | Clean lint, passing self-tests, `--check` unchanged, or successful `--go` run |
| `1` | Operational failure, check failed, or lint warnings | Lint warnings found, DNC match blocked, read-back field drift, or `--check` detected drift |
| `2` | Bad usage or expected caller signal | Missing/invalid CLI flags, malformed input file, or `--exit-code` signalling available updates |
| `3` | Auth / permission boundary / retired tool | `401`/`403` token failure, missing credential file, or calling a retired tool |

## 3. Stop Cleanly on Auth Errors & Stay Quiet on No-Op

- **Auth failure (`exit 3`):** on `401`, `403`, missing `0600` secret file, or expired OAuth scope, stop immediately and print which scope or env var is missing. Never retry blindly in a loop, never invent fallback zero counts, and never attempt to bypass access controls.
- **Quiet on no-op (`exit 0`):** linters, syncers, and deterministic exporters print nothing (or one brief status line only when requested) and avoid rewriting files on disk when byte contents have not changed (compare before atomic temp + `os.replace`).

## 4. Environment Overrides for Testing & Isolated Paths

Every CLI reading user state must honour environment variable overrides (and/or `--dir` flags) so tests never touch the operator's real `~/.khudi/` or live mailboxes:
- Support overrides such as `KHUDI_HOME`, `KHUDI_DIR`, `KHUDI_STATE`, `XDG_DATA_HOME`, or tool-specific `*_DIR` / `*_URL` env vars.
- Run all unit and CLI tests inside `tempfile.TemporaryDirectory(...)` with `os.environ` pointing strictly at the temp sandbox.

## 5. Offline Fixture Contract Self-Tests

Pair non-trivial parsers, classifiers, duplicate guards, and formatters with fast, zero-network self-tests (`unittest` or `*-selftest.py`):
- Test pinned edge cases (for example duplicate word-overlap boundaries `>= 0.6`, partial supersedes, DNC hashing, malformed input rejection).
- Keep self-tests deterministic and runnable in under 1 second with no internet or external credentials.

## 6. Doc-Lint with Heading & Phrase Anchors

When doctrine lives across linked Markdown files, guard it with a read-only, zero-network `doc-lint` check verifying:
1. All relative `*.md` links resolve on disk.
2. Every `SKILL.md` starts with valid YAML frontmatter (`name:`, `description:`, properly indented folded scalars).
3. Fenced code blocks (` ``` `) are balanced (even count).
4. **Load-bearing heading and rule anchors** (required `##` headings, safety phrases, or schema keywords) still exist so future refactoring cannot silently delete critical rules.

## 7. Retired-Tool Refusal

When an upstream API disappears or a workflow is retired, **never** leave stale mutation code around or fail with a confusing traceback:
- Replace the script's entrypoint with an immediate refusal (`raise SystemExit("REFUSED — <why retired>. Use <new workflow> instead.")`, exiting non-zero / `3`).

## 8. Positive Controls & `"200 Is Not Proof"`

- **Positive control rule:** never trust a clean `exit 0` until you have tested a **dirty/failing fixture** and watched the check fail loudly (`exit != 0`) with the expected diagnostic!
- **Never trust HTTP `200` alone (`"200 is not proof"`):**
  - Some APIs accept wrong payload keys (for example `accountId` instead of `accountIdToRead`) and return HTTP `200` while mutating **nothing**. Always re-fetch the record after writing and assert every requested field landed.
  - Detect `"Tool not configured"` or empty capability lists explicitly and raise an error instead of returning a silent `0`-item success.
