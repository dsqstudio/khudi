---
name: dreaming-autonomous
description: >-
  Use on the autonomous nightly (~18:10 local), Sunday full-pass, and same-day
  correction cadences (plus Seed Dreaming after khudi import): run NREM
  consolidation and REM lateral synthesis without human prompting, track
  cutoffs in ~/.khudi/dream-state.json via khudi dream, hand back cleanly when
  transcripts are unreachable, and gate L0 changes through a separate Approver.
---
# Dreaming (Autonomous NREM Consolidation & REM Synthesis)

Raw logs capture every moment; Dreaming turns raw episodes into structured, retrievable judgement without losing detail. **Dreaming runs autonomously with zero human-in-the-loop prompting**: never stall waiting to *"offer"* a pass, and never run Dreaming inline during unrelated live work.

> **State of Mind -> Hard Invariants -> Consumable Output Contract:** Enter Dreaming with philosophical curiosity about *why* friction or delight happened (**qualia + agentic failure analysis** via `khudi-wisdom-distillation`), obey hard invariants (separate L0 gate, append-only history, zero fabricated cutoffs), and output clean artefacts (`log.md`, `index.md`, `playbooks.md`, `dreams.md`, `briefs/YYYY-MM-DD/`, and candidate portable Layers) consumable by any fresh agent with zero prior context.

## 1. Three Autonomous Cadences (Plus Seed Dreaming)

| Pass | Trigger / Timing | Scope |
|---|---|---|
| **Nightly pass** | Daily around `~18:10` local time | New `log.md` entries, `inbox-<host>.md` merges, and recent sessions/transcripts since the last verified cutoff. |
| **Sunday full pass** | Weekly (Sunday evening local time) | Full cross-week scan of `log.md`, `index.md`, and `playbooks.md` for tensions, orphan tags, `<=20` L1 line caps, L0 proposals, REM lateral clusters, and one concise weekly FYI summary to the user. |
| **Same-day correction pass** | Immediately the same day whenever the user locks a rule or corrects a repeat miss | Capture/verify the new rule, fold into `index.md` and `playbooks.md`, check for clashes, and queue an L0 proposal if global. |
| **Seed Dreaming** | After `khudi import` | Extract genuine decisions, tastes, corrections, and rules from `import-staging.md` (`wisdom-distillation`), append via `khudi append`, and run NREM. |

## 2. State Tracking (`~/.khudi/dream-state.json`) & `khudi dream`

Never guess what has already been swept. Track attempt timestamps, last success, and per-source cutoffs in `~/.khudi/dream-state.json` using `khudi dream`:

- `khudi dream --status`: inspect `last_attempt`, `last_success`, per-source `cutoffs`, `handed_back` state, and any **uncovered evenings** (`N evenings uncovered`).
- `khudi dream --handback <reason>`: if an automated/cron runner lacks access to peer transcripts or required tools (for example *"cron session can read only its own transcript"*), **hand back immediately** with the exact reason. A handed-back or failed run **NEVER advances cutoffs**; the main interactive session sweeps everything from the last verified cutoff on its next pass so `N evenings uncovered` is never silently skipped.
- `khudi dream --mark-done`: call **only** after NREM/REM writes, `dreams.md` logging, and verification (`khudi lint` exit `0` + `khudi hydrate "sanity check"`) all succeed. This records `last_success` and advances cutoffs safely.

## 3. Separate L0 Approver / Contrarian Role

Keep **Dreamer** (synthesis) and **L0 Approver / Contrarian** (L0 gatekeeper) strictly separated:
1. **Dreamer** updates `index.md`, `playbooks.md` (`<=20` lines per `## <task>` section), `dreams.md`, and writes candidate L0 edits under `### Proposed L0 changes` in `dreams.md` (or a dated Khudi workflow brief in `brain/briefs/YYYY-MM-DD/`, indexed by `khudi hydrate`). The Dreamer **never edits `WISDOM.md` silently**.
2. **L0 Approver / Contrarian** (a separate review turn or the main interactive session acting as L0 Approver) evaluates every proposal adversarially:
   - **`widen > add`:** prefer widening or sharpening an existing L0 principle over adding a new one.
   - **Enforce `<=15` cap:** if at 15 principles, merge or demote an overflow principle to `playbooks.md` (L1); never delete history.
   - **Reject L1 bloat:** keep lane-specific details in `playbooks.md`; L0 holds only cross-cutting principles backed by `>=2` `log.md` entries (or `1` entry plus explicit user rule lock), with `From:`, `Limits:`, and `Counterexample:`.
   - **Back up before edit:** copy `WISDOM.md` to a timestamped backup (`WISDOM.md.bak-YYYYMMDD-HHMM`) before applying approved L0 edits.

## 4. Phase 1: NREM Consolidation (Organise & Resolve)

1. **Merge & normalise:** fold any `inbox-<host>.md` entries via `khudi append`; confirm every active `log.md` ID appears in `index.md` under consistent **Tag vocabulary** and **Tag families**.
2. **Fold into L1 (`playbooks.md`):** promote patterns once `>=2` entries agree or the user states a rule. Keep every `## <task>` section `<=20` lines; every bullet ends `(from: YYYY-MM-DD-slug, ...)`.
3. **Resolve contradictions (case-law style, never delete):**
   - **Overruled:** newer entry sets `supersedes: <old-id>`; old entry flips only `status: active` -> `status: superseded`. L1/L0 lines citing the live rule mark `(overrules: <old-id>)` if mentioning the old ID.
   - **Partial supersede:** when only one clause changes, set `supersedes: <old-id> (<X> clause only)` so the old entry remains `status: active` for its other clauses, and note the split in `index.md` under `## Superseded`.
   - **Distinguished:** keep both active with explicit context split (`distinguishes: ...`).
   - **Unresolved:** record the clash in `dreams.md` and reserve it for the single user ping rule (§6).
4. **Check memory drift:** flag any built-in agent memory line that contradicts a newer `log.md` entry so it is updated to point at the live ID.

## 5. Phase 2: REM Synthesis (Connect Laterally)

1. **Cross-lane Zettelkasten clusters:** add `## See also` entries in `index.md` linking entries from unrelated lanes that share an underlying principle even with zero overlapping keywords, including **one explicit sentence explaining *why*** they belong together.
2. **Spot recurring friction & Layer Graduation:** when `3+` entries show manual chores, tool workarounds, or silent failures, write a concrete proposal under `### Proposals` in `dreams.md` (tighten/merge/prune first, or build a small stdlib tool via `khudi-make-the-tool`). When a domain accumulates `3+` related rules/entries, `2+` scripts in `brain/tools/`, or hits an L1 `20`-line playbook cap, propose/scaffold **graduating it into a self-contained, zero-context portable Layer** (`skills/` + `tools/` + `tests/` + `pack.toml`, validated with `khudi lint --dir <layer> --leaks-only` per the `khudi-layer-authoring` skill) so fresh agents across any tool can adopt it immediately without backstory.
3. **Vector recall trigger:** stdlib SQLite FTS5 covers hundreds of entries cleanly. Run a monthly 10-task recall spot-check; once `log.md` passes `~500` active entries **or** `>=2/10` relevant entries are missed, enable/implement the vector backend behind `BrainStore` in `khudilib/store.py`.

## 6. Quiet-by-Default User Communication & Verification

- **Weekly FYI summary:** send one calm summary to the user after the **Sunday full pass** (entries folded, clusters/proposals queued, approved L0 edits, and any uncovered-evening alerts). Skip user pings on quiet nightly passes.
- **Ping the user ONLY for 1 unresolved contradiction:** interrupt outside Sunday *only* when two active rules genuinely clash, change live behaviour, and cannot be resolved or distinguished from existing records; ask **one** crisp question with a recommended default.
- **Verification (every pass):**
  1. Write one dated `## YYYY-MM-DD ...` block in `dreams.md` (covering sweeps, cutoffs, skips, `index.md`, `playbooks.md`, case-law rulings, lint status, and proposals).
  2. Run `khudi lint` (confirm exit `0`) and `khudi hydrate "sanity check"`.
  3. Only after both pass, run `khudi dream --mark-done`.
