# Changelog

All notable releases of Khudi (`dsq.studio`) are documented here so `khudi update` can show clearly what improved for newer models and workflows.

## v0.12.5

* **Protect existing brains on `khudi init`.** Running `khudi init --dir <folder>` (or setting `KHUDI_DIR` / `WISDOMS_DIR`) when the target profile already has a brain at a different path now fails closed instead of silently repointing the profile and stranding your existing memory. Pass `--profile <name>` for a separate brain, or `--replace-brain` to move the profile intentionally. Re-running `khudi init --dir <same-dir>` stays idempotent.
* **Warn on shadowed default brains in `khudi doctor`.** When a profile uses a custom `brain_dir` while its usual default brain directory also contains `log.md` entries, `khudi doctor` now prints a `[WARN]` naming both paths and their entry counts.

To upgrade with uv, run `uv tool upgrade khudi && khudi sync`, then restart your AI app.

## v0.12.4

* **Review several repositories together.** Run `khudi project review api shop mobile` to see the decision in `api` and the exact checkouts that could use it. Identical text appears once. Check the paths and revisions before you confirm. Existing individual links stay in place.
* **Set up new clones.** Add `--trust` for a separate review of the files in fresh clones. Use `--file links.json` for several groups or nested repositories. No folder is enrolled automatically. Use `--remove` to review several disconnections together.
* **Look up related decisions.** Name several fields or paths in one request. Khudi keeps each rule with its exceptions. Text lookups explain tied matches, and MCP can tell you when the source is outside the open workspace.

[Try the pricing example](docs/repo-mode.md#record-a-case). To upgrade with uv, run `uv tool upgrade khudi && khudi sync`, then restart your AI app.

## v0.12.3

* **Find a decision by its interface.** Use `--surface` on a repository case to name a path, API or operation. Keep the reason, source, limits and counterexample with the decision.
* **Share selected cases across repositories.** Name each recipient with `--share-with`. In a receiving checkout, `khudi project link ../source` previews the exact cases. Both repositories need local, pinned trust. Confirm to link this worktree to one source. Use `khudi project status` to inspect the link and `khudi project unlink` to remove it.
* **Check a relevant example while working.** Prompt hooks and explicit lookups can return one linked case with its source and the reason it matched. The existing recall budget still applies. New and changed cases require fresh approval. Personal notes and project links stay out of the shared files.
* **Respect workspace changes.** When an MCP client refreshes its folder list, Khudi suspends repository lookups until the new list arrives. A default folder cannot restore access to a closed repository.

See the [project memory guide](docs/repo-mode.md#share-a-case-across-repositories). To upgrade a standard uv installation, run `uv tool upgrade khudi && khudi sync`, then restart your AI app.

## v0.12.2

* **Check Khudi in T3 Code.** Run `khudi mcp t3` to see the connections T3 and your agents already have. Preview access for one project or the whole environment. A shared connection lets other agents read and change your memory, so it needs your approval.
* **Keep personal guidance out of the shared T3 rule.** Sync replaces recognised older Khudi rules and preserves your own notes. It respects `T3CODE_HOME` and skips unsafe locations.
* **Avoid duplicate connections.** Check Codex, Claude Code and Antigravity alongside T3. Existing and disabled servers stay in place. The [T3 Code guide](docs/connections.md#t3-code) explains how to check delivery in a new chat.

For a standard uv installation run `uv tool upgrade khudi && khudi sync`, then restart your AI app.

## v0.12.1

* **Follow a repeated correction to the next decision.** Dreaming checks whether the earlier advice was available, considers exceptions and looks for evidence in later work. Try a proposed playbook line locally with `khudi dream --try-playbook`. The lookup check costs no AI calls.
* **Keep project lessons in scope.** Ordinary personal recall withholds playbook lines based on project-specific, missing or retired evidence. `khudi dream --status` identifies affected lines without deleting them.
* **Withdraw one interpretation.** Preview with `khudi dream --withdraw TOPIC` or ask your AI. Confirm the exact line to remove it and record the objection. The source cases and your principles stay intact.
* **Correct skill test history.** A personal version is compared with its original. New attempts start pending. Already passing checks no longer count as fixes, and a matrix cannot be recorded as a single result. Ordinary skill reports omit reserved test prompts and private improvement history.
* **Check later answers.** A new opt-in Dreaming benchmark exercises a repeated miss, a changed preference, a confirmed choice and an unrelated task on invented cases. Preview with `python3 benchmarks/dream.py --follow-up` in the source checkout.

Upgrade a standard uv tool installation with `uv tool upgrade khudi && khudi sync`, then restart your AI app. See [Dreaming](docs/03-dreaming.md) for the controls and their limits.

## v0.12.0

* **Follow a principle back to your words.** Run `khudi hydrate --ref wisdom:3` to list the available personal cases behind principle 3. Then use `khudi hydrate --ref <case-id>` to see what happened, what you said and any settled guidance. The lookup works offline and respects workspace scope and blocked contacts.
* **Keep the original case findable.** A distinctive word can still find a case when the only other match is a playbook line citing that case alone.
* **Repair memory delivery.** Antigravity gets an always-on rule header. Claude Code keeps supported shell guards and drops redundant default hooks when the guard is active. `khudi doctor` checks both Claude launchers and flags duplicate hooks. A fresh chat is still the way to verify what the AI received.
* **DeepSeek Harness.** Khudi detects `~/.dsh` or `DSH_HOME`, updates its section in `AGENTS.md` and installs skills. Existing instructions and custom skills stay in place. MCP is optional.
* **Automatic stable upgrades, with your permission.** For a standard unpinned uv tool installation on Linux with user systemd or on macOS, use `khudi update --auto on`. The daily job upgrades Khudi and syncs skills, rules, hooks and MCP settings. Use `khudi update --auto status` or `khudi update --auto off`. The default is off.
* **Clearer upgrade instructions.** A standard uv tool install can now use `khudi update --apply` for a one-off upgrade. Explicit online checks refresh the notice used by offline apps. Upgrading clears stale notices for the old version. Git checkouts can still use `khudi update --apply`.

For a uv tool install, run `uv tool upgrade khudi && khudi sync`. For pip, run `python -m pip install --upgrade khudi && khudi sync` in the original environment. Restart your AI app. In Codex, review changed hooks with `/hooks`. Check the version with `khudi --version`.

## v0.11.0

* **Per-repo shared case law (`.khudi/`):** Keep settled project decisions, exceptions, and lessons inside a Git repository (`cases/YYYY-MM-DD-slug.md`, optional `playbooks.md`, and `repo.toml` with `schema = 1`) so teammates' AIs pick up project precedent automatically alongside personal memory across CLI, hooks, and MCP.
  * **New `khudi repo` workflow:** `init`, `status`, `review`, `trust` (`--follow`), `untrust`, `share` (`--list`, `--dry-run`, `--source`, `--keep-quote`, `--author`), and `supersede`, plus `khudi remember "..." --repo` and standalone CI linting (`khudi lint --repo`).
  * **Fail-closed trust & PR quarantine:** Cloning a repo loads zero bytes from `.khudi/` until reviewed (`khudi repo review`) and trusted (`khudi repo trust`) on your computer. Unreviewed PR edits are quarantined while previously approved cases stay active, and `--follow` reads committed `HEAD` regular blobs only (`core.fsmonitor=false`, `core.hooksPath=/dev/null`).
  * **Personal voice & identity stay private:** `khudi repo share` strips raw `— User` chat prompts (`quote: house text`) and private chat sources by default; `.khudi/WISDOM.md`, `skills/`, `tools/`, `mcp.toml`, and `.sqlite` files are never loaded from a repo; personal hard rules always outrank repo case law; and each Git worktree keeps its own isolated local FTS5 index in `~/.local/state/khudi/`.
  * **MCP workspace roots & confinement:** `khudi mcp` discovers open repositories via `roots/list` (plus `khudi mcp --cwd` / `KHUDI_REPO`), confines MCP repo reads and writes inside active workspace roots, and requires `user_confirmed=true` on existing `.khudi/` folders before writing or superseding shared cases. Trust remains terminal-only.
  * **Chat-native guidance & earned disclosure:** Agents handle setup, review, sharing, and superseding in chat, never pitch `.khudi/` unprompted, never run `khudi repo trust` without explicit user approval after review, and offer sharing only after catching a project misalignment teammates would repeat.
* **Launch film, README overhaul & benchmark proofs:**
  * The README and book now open directly with what Khudi does, the one-line install, and the benchmark results (invented stories removed).
  * Added a 67-second launch film with an original score at the front of the book and a clean loop in the README, plus raw benchmark answers in `benchmarks/ablation_answers.jsonl`.
  * Added [Chapter 8: Share case law in a repository](docs/repo-mode.md) with a comparison matrix, architecture diagram, FAQ, and future L0/layers/tools roadmap.

To upgrade, run `uv tool upgrade khudi && khudi sync`, then restart your AI app.

## v0.10.1

* **Workspace-scoped MCP profiles (`--here` / `--project DIR`):** Run different MCP tool profiles concurrently across separate projects without clobbering global user settings. Writes native project configs for Claude Code (`.mcp.json`), Cursor (`.cursor/mcp.json`), Codex (`.codex/config.toml`), and Gemini CLI (`.gemini/settings.json`), with a `.gitignore` safety check that refuses to write secret-backed servers into unignored Git files.
* **Host-local MCP secret indirection (`--url-env`, `--header-env`, `env_from`, `khudi mcp secret`):** Portable `~/.khudi/mcp.toml` stays secret-free while signed URLs and auth headers live strictly in host-local XDG state (`0600`, never printed in previews). Writes native `http_headers` for Codex and `headers` for Claude Code, Cursor, Antigravity, Gemini CLI, T3, and Hermes.
* **Safe legacy migration (`khudi mcp import-legacy` & `khudi mcp secret import-env`):** Preview and import server/profile definitions from `~/.cursor/mcp-fleet/fleet.json` without copying secrets or activating profiles automatically.
* Fixed GitHub's RTL paragraph alignment on the `خودی (khudi)` paragraph in `README.md`.

## v0.10.0

* Skills now keep a local **Self-Improvement Memory** (`evals/sim.json`) beside their tests — recording root causes, rationales, pre-run predictions versus observed outcomes, and accepted, rejected, or reverted attempts so switching models never erases a skill's history. View the full history with `khudi test <skill> --history`.
* `khudi test` now supports `"split": "evolve" | "held_out"` on test cases, warns automatically when a skill's score shifts across apps or models, and pools shared failures across models with `--matrix`.
* `khudi remember` and `khudi_append` now accept optional `--app` and `--model` provenance, and `khudi dream --status` labels whether recurring habits appeared across several models or only on one older model.
* Added reproducible 6-model continual memory ablations (`benchmarks/ablation.py`, comparing No Memory, Summary Rules, Flat `AGENTS.md`, and Full Khudi across 60, 300, and 600 preferences), a deterministic CRSI reproduction (`benchmarks/sim_crsi.py`), a 4-moon frontier benchmark chart, and [Chapter 9: Research & benchmarks](docs/09-research.md).

## v0.9.1

* Khudi can now connect Hermes even when Hermes prints a warning about its installed tools before returning valid settings. If Hermes reports a configuration error, Khudi still leaves the file alone.

## v0.9.0

* Copy your setup to a fresh computer without carrying tool approvals. Restore Git layers locally even when the old home is mounted. Missing layers and conflicting checkouts now fail sync visibly.
* Keep private tool profiles in `mcp.toml`. Review a switch with `khudi mcp use NAME`. Change tools independently of memory and layers. Check each app with `khudi mcp list`.
* Connect tools in Claude Code, Cursor, Codex, Antigravity and Hermes. Gemini CLI and T3 Code accept explicitly selected servers. Sign-in stays in each app.
* Pin the memory server in the plugin manifests to this release. Layer manifests reject MCP definitions.
* Research follows Consensus results through OpenAlex references and later citations.
* Preview Git layer revisions with `khudi layer update --check`. Terminal updates ask first. Scripts must pass `--apply`. Updating Khudi leaves community layers pinned.

## v0.8.0

* Ask “Khudi help” or run `khudi help` for the skills in your active profile and how to call them. In Codex, select `$khudi` for examples.
* Shared checkouts reject new skill collisions before updating and keep approved overrides working.
* Writing handles public pieces separately from correspondence.
* Choose a layer from a collection and combine it with its neighbours and bundled layers. Updates validate the full selection before switching revisions.
* Topic summaries respect workspace scope. Search can still return clearly labelled examples from elsewhere.
* Codex skips the unfinished layer template. Doctor explains how to configure missing hooks in managed settings.

## v0.7.3

* Codex can load relevant cases when you send a request. Review the hooks in Codex with `/hooks` first.
* Recall can bring a playbook or principle and its source back together. When space permits, you also get the earlier AI's conclusion, labelled as tentative.
* Your AI can keep a correction and what happened even when it cannot yet tell what you meant. When a correction comes back in search, there is room for both.
* Dreaming starts with a fresh reading of recent cases. A draft note or failed check cannot close a profile’s pass.
* Checking a separate folder with `--dir` leaves your active apps alone.

## v0.7.2

* Dreaming quietly revises playbooks as evidence changes. You can ask what it learnt. Suggestions stay in `dreams.md` without recurring prompts to approve principles or test skills.
* The README and handbook have new artwork.

To upgrade, run `uv tool upgrade khudi && khudi sync`, then restart your AI app.

## v0.7.1

* Running `khudi init` again keeps your active profile. Khudi checks the profile and folder before it syncs skills into shared app folders.
* `khudi doctor` warns when an app is missing its memory rule or when Codex has a disabled or unrecognised MCP command. Managed rules stay untouched.
* Layer tests no longer wait for keyboard input and stop after 60 seconds. A failed layer update now returns a failure code.
* A running MCP server follows a profile chosen during setup unless pinned to a different one. The MCP registry now includes the `mcp` argument. The Docker image runs the server directly from source, with no package download during the build. Khudi recognises the June and November 2025 MCP revisions.

To upgrade, run `uv tool upgrade khudi && khudi sync`, then restart your AI app. If you use several profiles, check which one is active first.

## v0.7.0

**Memory first. Everything else is yours to choose.**

Upgrade: `uv tool upgrade khudi && khudi sync`. Your setup moves over by itself, the originals are kept in `~/.khudi/backups/pre-0.7/`, and your log is not touched. If you use several computers, upgrade them all before you sync.

### Your AI now starts from what you settled
* **Principles, standing rules, and tastes reach the AI at the start of every session.** Before, they appeared only when your request happened to share a word with them. In our test of 15 everyday requests, the right preference used to arrive 4 times. It now arrives every time.
* **Topics are chosen by meaning.** The AI sees the names of your topics and opens the right one: `khudi hydrate --task home`.
* **`khudi remember "your words" --call "what to do from now on"`** logs a correction in one line.
* **Only you change your principles.** Dreaming suggests, shows its evidence, and asks "Is this you?"

* **A suggested principle finds its way back to you.** It waits in `dreams.md`, and a later session brings it up at a calm moment, at most once a week.
* **Apps that only speak MCP can reflect too,** with the new `khudi_curate` tool. `khudi_doctor` and `khudi_layers` are now part of `khudi_status`.

### Layers
* **Memory is the core, and everything else is optional:** `people`, `day`, `writing`, `research`, `craft`, and `upkeep`. `khudi init` asks. New brains start without our opinions: `khudi starters` offers eight.
* **`khudi.toml` is the whole setup.** With the new `khudi.lock`, it rebuilds your Khudi on another computer at the same versions. Your comments stay.
* **`khudi run <layer>`** runs a layer's tool wherever it is installed, and fetches missing programs for that run if you have Nix.
* **Share the method, keep the rest.** What a layer makes for you is saved in a private folder in your brain (`khudi layer data <name>`), so it never travels with the layer.
* **`khudi layer new`, `check`, and `find`** to make, test, and discover layers. `check` also looks for street addresses and the names of your contacts, and lists every file others would get. Settings live in `layer.toml`. Older `pack.toml` files still work.
* **Safer:** a layer cannot replace Khudi's skills or yours, two layers with one name stay apart, links that lead out of a layer are refused, removed layers are kept in a backup folder, and layer pages in `khudi ui` cannot read your memory.

### It learns from the whole episode, and it settles

* **A correction keeps the AI's side too:** what it had done, why, and what it will do first next time (`khudi remember ... --did --cause --next`). Your words stay apart from it.
* **Dreaming looks for the habit behind corrections in different parts of your life,** reads entries that are about the same thing side by side, and keeps one of two that say the same.
* **`khudi dream --status` shows whether your memory is settling:** new entries month by month, how many are folded into a topic or principle, and the causes behind the corrections.
* **Folding makes room.** At the start of a chat, entries that a principle or playbook already speaks for step back first, so there is space for what is new.

### Any AI app

* **Your memory is there when a chat opens in every app,** not only in those with hooks. Khudi writes it into the app's rule file, renews it as things are settled, and leaves it out if that file is in a git repository.
* **Your corrections are saved from apps with a sandbox, too.** Codex doesn't let commands write to your home folder, so `khudi init` connects Khudi's MCP server there. If a save is ever blocked, your AI is told, and nothing is lost in silence.
* **`khudi test` and the benchmarks work with any AI app** that can answer from the command line: describe yours in `khudi.toml`. Khudi builds the closed test room itself on Linux. Where it cannot close one, it stops until you add `--open`.

### Find out whether a skill helps, and make it better

* **`khudi test <skill>`** asks your AI the same things with a skill and without it, several times, and says *clearly better*, *clearly worse*, or *no clear difference*. It works for any skill you have, for layers, and for your own version of someone else's. It shows what it would ask first, and runs only with `--go`.
* **A loop, not a button.** When you correct the same thing twice although it was remembered, Dreaming suggests changing the skill that caused it. The new `improve` skill turns your request into a private test, changes one thing, and keeps the better version.
* **Results in the README.** `khudi test ./my-layer --go --record` shows how a layer did, request by request, and anyone can repeat it. Only scores are written. `khudi layer list` and `khudi ui` show them too.
* **For apps without a terminal,** the new `khudi_skill` tool reads a skill in full, with its results.
* **Updates tell you** when your own version of a skill hides a change.
* Tests run in a closed-off folder. A layer that tries to change the AI app's settings, set hooks, or link out of its folder is refused.

### Works with every skill collection

* **`khudi layer add owner/repo` takes any repository of Agent Skills,** including those made for `npx skills add`: in `skills/`, sorted into folders, in `.agents/skills/` or `.claude/skills/`, or a repository that is one skill. Layers can be installed with `npx skills add` too.
* **Take only what you want:** `khudi layer add anthropics/skills@pdf,docx`, or paste a GitHub link to one skill, or a whole `npx skills add` line. `--list` shows what is inside, and adds nothing. A misspelt name says so, and no longer asks for a password.
* **`khudi run` also starts programs in a skill's own `scripts/` folder.**

### A number you can check

* **`benchmarks/memory.py`** asks a real AI twelve ordinary requests in new chats, with Khudi and without it, and counts how often the answer does things the user's way. The results are in the README, and anyone can run it.

### Quieter

* **Dreaming never takes over a quick question.** Its notice used to arrive at the start of a chat and with every lookup, and some models dropped what they were doing to reflect. Now it waits until a chat has gone on for a while, comes at most once a day, and never reaches a script that asks one question.

### New names
* `khudi codex` is now `khudi people`, so nobody mixes it up with OpenAI Codex. The old command still works.
* Skills have short names: `remember`, `recall`, `dream`, `write`, `inbox`, `brief`, and so on. Your own versions are renamed to match.
* Community skills keep their author's name, without the `khudi-` prefix.
* In plugin marketplaces, `khudi` is the memory, and each bundled layer is its own plugin, such as `khudi-writing`.

### Changed in the skills
* `write` asks for whole sentences: fewer things, each said fully. It has a page each for asking, refusing, apologising, quick requests, and decision packs. `outbox` is now in `day`, and `own-tech` is part of `upkeep`.
* `write` and `outbox` start from your own voice, greeting, and sign-off. They no longer open with an AI introduction.
* `research` also covers big questions that are not about science. `brief` knows when to interrupt, and how to ask you for something.
* `dream` checks whether a correction had to be made twice, and tests your memory once a month.
* A contact's warmth rises only when they answered or you met: `khudi people touch` is one-way unless you add `--direction two_way`.

### Fixed
* The Claude Code hook starts the Khudi you installed, by its full path. `khudi doctor` runs that command to check it.
* `khudi.toml` no longer holds the path of your home folder, so it works on a computer with another user name.
* When there is more memory than fits, the newest entries are kept, also within one day.
* Reminders about backups and updates no longer appear in every session.
* Codex now receives Khudi's rule, in a marked block in `~/.codex/AGENTS.md`.
* Importing past chats reads real Antigravity conversations, and leaves out text written by machines in Claude Code ones.
* `khudi ui` turns away requests from other websites.
* People blocked with 0.6 stay blocked.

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
