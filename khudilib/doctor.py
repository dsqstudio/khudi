"""Health diagnostics for Khudi: Python 3, SQLite FTS5, harnesses, brain/, lint, and backups."""
from __future__ import annotations

import datetime
import json
import os
import shlex
import shutil
import sqlite3
import subprocess
import sys
from collections import Counter
from pathlib import Path

from . import __version__
from . import repo as repo_mod
from .config import REPO_ROOT, config_path, khudi_home, resolve_paths
from .core import build_core
from .connections import t3_native_hold, t3_report, t3_summary
from .harnesses import HARNESSES, HOOK_EVENTS, claude_hook_program, khudi_command, khudi_hooks, mcp_status, outdated_rules, published, resolve_harness_paths
from .layers import collect_skills, list_installed_layers
from .migrate import NEW_DB, OLD_DB
from .nudges import cached_update_status, dreaming_status
from .store import sqlite_vec_available
from .updater import upgrade_hint
from .wisdoms import entries as parse_entries
from .wisdoms import lint as run_lint


def _check_claude_hook(settings_path: Path) -> tuple[bool, str]:
    """Check the installed launcher for each event without executing a shell wrapper."""
    try:
        hooks = json.loads(settings_path.read_text(encoding="utf-8")).get("hooks") or {}
        commands = {event: [c["command"] for c in khudi_hooks(hooks.get(event))] for event in HOOK_EVENTS}
    except (OSError, ValueError, AttributeError):
        return False, "Claude Code has no Khudi hook"
    absent = [event for event, found in commands.items() if not found]
    if absent:
        return False, f"Claude Code is missing the {' and '.join(absent)} hook"
    duplicates = [event for event, found in commands.items() if len(found) > 1]
    if duplicates:
        return False, f"Claude Code has multiple Khudi hooks for {' and '.join(duplicates)}. Check custom matchers"
    checked: set[str] = set()
    for event, found in commands.items():
        launcher = claude_hook_program(found[0])
        if not launcher:
            return False, f"the Claude Code {event} launcher could not be identified"
        if launcher in checked:
            continue
        checked.add(launcher)
        try:
            program = shlex.split(launcher)
            # Only expand a home directory prefix. Never evaluate a shell guard.
            for prefix in ("$HOME/", "${HOME}/", "~/"):
                if program[0].startswith(prefix):
                    program[0] = str(Path.home() / program[0][len(prefix):])
                    break
            rc = subprocess.run([*program, "--version"], capture_output=True, text=True, timeout=30)
        except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
            return False, f"the Claude Code {event} hook cannot start ({exc})"
        said = (rc.stdout or rc.stderr).strip()
        if rc.returncode or __version__ not in said:
            return False, f"the Claude Code {event} hook starts another Khudi ({said[:60] or 'no answer'}), and this is {__version__}"
    return True, ""


def _stale_inboxes(brain_dir: Path, max_age_hours: float = 24.0) -> list[tuple[str, int]]:
    """Return [(filename, age_hours)] for inbox-*.md files with pending ### entries older than max_age_hours."""
    now = datetime.datetime.now(tz=datetime.timezone.utc)
    stale: list[tuple[str, int]] = []
    for ib in sorted(brain_dir.glob("inbox-*.md")):
        if not ib.is_file():
            continue
        txt = ib.read_text(encoding="utf-8", errors="replace")
        if not any(l.startswith("### ") for l in txt.splitlines()):
            continue
        mtime = datetime.datetime.fromtimestamp(ib.stat().st_mtime, tz=datetime.timezone.utc)
        age_h = (now - mtime).total_seconds() / 3600.0
        if age_h > max_age_hours:
            stale.append((ib.name, int(age_h)))
    return stale


def _weekly_author_spikes(brain_dir: Path, threshold: int = 20) -> list[tuple[str, int]]:
    """Return [(author, count)] for any log.md author with >threshold entries in the last 7 days."""
    log_path = brain_dir / "log.md"
    if not log_path.is_file():
        return []
    cutoff = (datetime.date.today() - datetime.timedelta(days=7)).isoformat()
    counts: Counter[str] = Counter()
    for eid, _, entry_lines in parse_entries(log_path.read_text(encoding="utf-8", errors="replace")):
        if not eid or eid[:10] < cutoff:
            continue
        by_line = next((l for l in entry_lines if l.startswith("by: ")), "")
        if not by_line:
            continue
        author = by_line[len("by: ") :].split(" · ", 1)[0].strip()
        if author:
            counts[author] += 1
    return [(a, c) for a, c in counts.most_common() if c > threshold]


def _people_snapshot_status(brain_dir: Path, max_age_days: int = 7) -> tuple[str, str] | None:
    """Check people.sqlite snapshot age if people.sqlite exists."""
    people_db = brain_dir / "people.sqlite"
    if not people_db.is_file():
        return None
    snap = brain_dir / "snapshots" / "people-latest.sqlite"
    if not snap.is_file():
        return "WARN", "people.sqlite present but no snapshot yet (run `khudi people snapshot`)"
    mtime = datetime.datetime.fromtimestamp(snap.stat().st_mtime, tz=datetime.timezone.utc)
    age_days = (datetime.datetime.now(tz=datetime.timezone.utc) - mtime).total_seconds() / 86400.0
    if age_days > max_age_days:
        return "WARN", f"people snapshot is {int(age_days)}d old (run `khudi people snapshot`)"
    return "ok", f"people snapshot fresh ({int(age_days)}d old)"


def _log_entry_count(brain_dir: Path) -> int:
    """Count '### ' entries in brain_dir/log.md (0 if absent)."""
    log_path = brain_dir / "log.md"
    if not log_path.is_file():
        return 0
    return len(parse_entries(log_path.read_text(encoding="utf-8", errors="replace")))


def _shadowed_brain_warning(profile: str, brain_dir: Path) -> str | None:
    """Warn when a custom brain_dir shadows a populated default profile brain."""
    usual = (khudi_home() / "profiles" / profile / "brain").resolve()
    active = brain_dir.resolve()
    if active == usual:
        return None
    usual_count = _log_entry_count(usual)
    if usual_count <= 0:
        return None
    active_count = _log_entry_count(active)
    usual_label = "entry" if usual_count == 1 else "entries"
    active_label = "entry" if active_count == 1 else "entries"
    return (
        f"[WARN] Profile '{profile}' uses custom brain {active} ({active_count} {active_label}), "
        f"shadowing populated default brain {usual} ({usual_count} {usual_label}). "
        f"To switch back intentionally, run `khudi init --profile {profile} --dir {usual} --replace-brain`."
    )


def _check_fts5() -> tuple[bool, str]:
    try:
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE VIRTUAL TABLE _t USING fts5(x)")
        conn.close()
        return True, sqlite3.sqlite_version
    except sqlite3.Error as e:
        return False, str(e)


def _backup_status(brain_dir: Path) -> tuple[str, str]:
    stamp = khudi_home() / "last-backup"
    rclone = shutil.which("rclone")
    if stamp.exists():
        mtime = datetime.datetime.fromtimestamp(stamp.stat().st_mtime, tz=datetime.timezone.utc)
        age_h = int((datetime.datetime.now(tz=datetime.timezone.utc) - mtime).total_seconds() // 3600)
        return "ok" if age_h <= 168 else "stale", f"last backup stamp {age_h}h ago (rclone: {'yes' if rclone else 'missing'})"
    if (brain_dir / ".git").exists() or (brain_dir.parent / ".git").exists():
        return "ok", f"git tracked (rclone: {'yes' if rclone else 'not installed'})"
    return "warn", f"no backup stamp yet; set up rclone or tar snapshots (rclone: {'installed' if rclone else 'not installed'})"


def run_doctor(
    profile: str | None = None,
    dir_override: str | None = None,
    *,
    cwd: str | Path | None = None,
) -> tuple[int, list[str]]:
    """Run all Khudi diagnostics and return (exit_code, formatted_lines)."""
    lines: list[str] = []
    failed = False

    py_ok = sys.version_info >= (3, 9)
    lines.append(f"[{'ok' if py_ok else 'FAIL'}] Python: {sys.version.split()[0]}")
    if not py_ok:
        failed = True

    fts_ok, fts_info = _check_fts5()
    vec_note = " + sqlite-vec" if sqlite_vec_available() else " (sqlite-vec optional, not installed)"
    lines.append(f"[{'ok' if fts_ok else 'FAIL'}] SQLite FTS5: {fts_info}{vec_note}")
    if not fts_ok:
        failed = True

    prof_name, brain_dir, db_path, prof_cfg = resolve_paths(profile, dir_override)
    cfg_exists = config_path().exists()
    lines.append(f"[{'ok' if cfg_exists else 'info'}] Config: {config_path()} ({'present' if cfg_exists else 'not created yet; run khudi init'})")
    lines.append(f"[{'ok' if brain_dir.is_dir() else 'FAIL'}] Profile '{prof_name}' brain: {brain_dir}")
    shadow_warn = _shadowed_brain_warning(prof_name, brain_dir)
    if shadow_warn:
        lines.append(shadow_warn)
    disabled = list(prof_cfg.get("disabled_skills") or ())
    user_skills_dir = brain_dir / "skills"
    custom_skills = sorted(p.parent.name for p in user_skills_dir.glob("*/SKILL.md")) if user_skills_dir.is_dir() else []
    active_skills = collect_skills(brain_dir, disabled)
    installed_layers = list_installed_layers()
    extras: list[str] = []
    if installed_layers:
        extras.append(f"{len(installed_layers)} layer(s)")
    if custom_skills:
        extras.append(f"{len(custom_skills)} in brain/skills/")
    if disabled:
        extras.append(f"disabled: {', '.join(disabled)}")
    extra_note = f" ({'; '.join(extras)})" if extras else ""
    lines.append(f"[ok] Skills: {len(active_skills)} active{extra_note}")
    for layer in installed_layers:
        missing_bins = layer.get("deps", {}).get("missing") or []
        if layer["error"]:
            lines.append(f"[WARN] Layer '{layer['slug']}': {layer['error']} (`khudi layer update` or `remove` it)")
        elif missing_bins:
            for m in missing_bins:
                lines.append(f"[WARN] Layer '{layer['slug']}' missing bin '{m['bin']}' (install: {m['hint']})")
        else:
            over = f", replaces {', '.join(layer['overrides'])}" if layer.get("overrides") else ""
            lines.append(f"[ok] Layer '{layer['slug']}': {len(layer['skills'])} skill(s) ({layer.get('kind', 'git')}{over})")
    if not brain_dir.is_dir():
        failed = True

    required = ("WISDOM.md", "playbooks.md", "log.md", "index.md", "dreams.md")
    missing = [f for f in required if not (brain_dir / f).exists()]
    if missing:
        lines.append(f"[WARN] Missing brain files: {', '.join(missing)}")
    else:
        lines.append(f"[ok] Core brain files present ({', '.join(required)})")

    if brain_dir.is_dir() and not missing:
        warns, ids = run_lint(
            brain_dir,
            read_only=True,
            pronoun_name=prof_cfg.get("pronoun_name"),
            preferred_pronouns=prof_cfg.get("pronouns", "they/them"),
        )
        if warns:
            lines.append(f"[WARN] khudi lint: {len(warns)} warning(s) across {len(ids)} entries")
            for w in warns[:5]:
                lines.append(f"       - {w}")
        else:
            lines.append(f"[ok] khudi lint: clean ({len(ids)} entries)")

    lines.append(f"[{'ok' if db_path.exists() else 'info'}] FTS5 index DB: {db_path} ({'warm' if db_path.exists() else 'will build on first hydrate'})")

    outdated = outdated_rules(brain_dir) if brain_dir.is_dir() else []
    detected_list = []
    hook_problems: list[str] = []
    app_checks = len(lines)
    t3 = t3_report()
    for spec in HARNESSES:
        detected, sdir, rule_file = resolve_harness_paths(spec)
        if detected:
            synced = sum((sdir / name / "SKILL.md").is_file() for name, _ in active_skills)
            rule = rule_file.read_text(encoding="utf-8", errors="replace") if rule_file.is_file() else ""
            has_rule = "# Khudi" in rule
            rule_flag = "+rule" if has_rule else ""
            hook_flag = ""
            if not spec.hook and not has_rule and spec.id != "t3":
                fix = "add Khudi's rule in the source that manages this link" if rule_file.is_symlink() else "run `khudi sync`"
                lines.append(f"[WARN] {spec.label} has no automatic memory rule at {rule_file}. To enable it, {fix}")
            if spec.id == "antigravity" and has_rule and not rule.startswith("---\n"):
                lines.append(f"[WARN] Antigravity needs an activation header at {rule_file}. Run `khudi sync` for a Khudi-managed rule.")
            if spec.id == "codex":
                try:
                    hooks = json.loads((rule_file.parent / "hooks.json").read_text(encoding="utf-8"))["hooks"]
                    if all(khudi_hooks(hooks.get(event)) for event in HOOK_EVENTS):
                        hook_flag = "+hooks configured"
                except (OSError, ValueError, KeyError, TypeError, AttributeError):
                    pass
                if not hook_flag and (rule_file.parent / "hooks.json").is_symlink():
                    lines.append(f"[WARN] Codex hooks are managed elsewhere. For automatic recall, configure "
                                 f"`{khudi_command()} hook --offline` for {' and '.join(HOOK_EVENTS)} in the source of hooks.json")
                lines.append("[info] In Codex, use `/hooks` to check whether Khudi hooks are enabled and trusted.")
            if spec.id == "t3":
                lines.append("[info] " + t3_summary(t3))
                if "<khudi-context>" in rule:
                    lines.append("[WARN] The T3 rule contains personal context. Run khudi sync and review the file.")
            elif not spec.hook and has_rule and "</khudi-context>" not in rule and build_core(brain_dir)[0]:
                why = "that file is a link or in a git repository, and your memory should not be published with it" if published(rule_file) else "run `khudi sync`"
                lines.append(f"[info] {spec.label} has no memory in its rule file: {why}")
            if spec.id != "t3" and any(s.id == spec.id for s, _ in outdated):
                lines.append(f"[WARN] {spec.label} starts with an older copy of your memory, in {rule_file}. Run `khudi sync`, and check that the file can be written")
            status = mcp_status(spec) if spec.mcp_add else None
            if status in ("disabled", "unverified"):
                lines.append(f"[WARN] {spec.label} may not be able to save corrections. Khudi's MCP configuration is {status}. Check [mcp_servers.khudi] in config.toml")
            elif status == "missing" and t3_native_hold(t3, spec.id):
                lines.append(f"[info] Before adding another {spec.label} connection, check khudi mcp t3.")
            elif status == "missing":
                lines.append(f"[WARN] {spec.label} may not be able to save your corrections, because its sandbox protects your home folder. Connect it: {' '.join(spec.mcp_add)} -- {khudi_command()} mcp")
            if spec.hook:
                works, wrong = _check_claude_hook(rule_file.parent.parent / "settings.json")
                hook_flag = "+hooks configured" if works else ""
                if not works:
                    hook_problems.append(f"[WARN] {wrong}. Check Claude Code settings and run `khudi sync`.")
            detected_list.append(f"{spec.label} ({synced} skills{rule_flag}{hook_flag})")
    lines += hook_problems
    if detected_list:
        state = "WARN" if any(line.startswith("[WARN]") for line in lines[app_checks:]) else "ok"
        lines.append(f"[{state}] AI apps: {', '.join(detected_list)}")
        lines.append("[info] Delivery is unverified. In a fresh chat, ask the AI for a known rule without using tools.")
    else:
        lines.append("[info] AI apps: none found (~/.claude, ~/.cursor, ~/.gemini/antigravity, ~/.codex, ~/.t3, ~/.hermes, ~/.openclaw, ~/.rakazo, ~/.dsh)")

    if brain_dir.is_dir():
        dr = dreaming_status(brain_dir)
        if dr["due"]:
            lines.append(f"[info] Dreaming: due ({dr['last_dream'] or 'none yet'}, {dr['new_entries']} new log entries, {dr['uncovered_evenings']} uncovered evening(s))")
        else:
            lines.append(f"[ok] Dreaming: {dr['last_dream'] or 'clean'} ({dr['new_entries']} new since last pass, {dr['uncovered_evenings']} uncovered evening(s))")

        for ib_name, age_h in _stale_inboxes(brain_dir):
            lines.append(f"[WARN] Unmerged inbox '{ib_name}' is {age_h}h old (run `khudi merge-inbox`)")

        for author, cnt in _weekly_author_spikes(brain_dir):
            lines.append(f"[WARN] Weekly log spike: author '{author}' logged {cnt} entries in the last 7 days (>20/wk)")

        if (brain_dir / OLD_DB).is_file():
            what = (
                "could not be upgraded, so contacts are unavailable"
                if not (brain_dir / NEW_DB).exists()
                else f"is not in use: {NEW_DB} is. It was left by the upgrade or made by an older Khudi since. Upgrade Khudi everywhere, and delete it once you know it holds nothing new"
            )
            lines.append(f"[WARN] {brain_dir / OLD_DB} {what}")
        cx_snap = _people_snapshot_status(brain_dir)
        if cx_snap is not None:
            lines.append(f"[{cx_snap[0]}] People snapshot: {cx_snap[1]}")

    eff_cwd = repo_mod.resolve_workspace_cwd(cwd)
    try:
        rstate = repo_mod.inspect_repo_trust(eff_cwd)
    except repo_mod.RepoError as exc:
        rstate = None
        lines.append(f"[WARN] Repo trust registry error: {exc}")
    if rstate is not None:
        if rstate.mode == "error":
            lines.append(f"[WARN] Repo case law (repo/{rstate.repo_name}): {rstate.notice}")
        elif not rstate.trusted:
            lines.append(
                f"[info] Repo case law (repo/{rstate.repo_name}): untrusted "
                f"({rstate.case_count} case(s); run `khudi repo review` then `khudi repo trust`)"
            )
        elif rstate.pending_files:
            lines.append(
                f"[WARN] Repo case law (repo/{rstate.repo_name}): {rstate.mode}, "
                f"{rstate.approved_case_count}/{rstate.case_count} cases approved, "
                f"{len(rstate.pending_files)} pending review (run `khudi repo review`)"
            )
        else:
            rwarns, _ = repo_mod.lint_repo(rstate.repo_root, brain_dir=brain_dir if brain_dir.is_dir() else None)
            if rwarns:
                lines.append(
                    f"[WARN] Repo case law (repo/{rstate.repo_name}): {rstate.mode}, "
                    f"{rstate.approved_case_count}/{rstate.case_count} approved, "
                    f"{len(rwarns)} lint warning(s) (run `khudi lint --repo`)"
                )
            else:
                lines.append(
                    f"[ok] Repo case law (repo/{rstate.repo_name}): {rstate.mode}, "
                    f"{rstate.approved_case_count}/{rstate.case_count} cases approved, lint clean"
                )

    bk_state, bk_msg = _backup_status(brain_dir)
    lines.append(f"[{bk_state}] Backup: {bk_msg}")

    from . import automatic
    if automatic.uv_launcher():
        try:
            lines.append("[info] " + automatic.status().strip() + " See khudi update --auto status.")
        except (ValueError, OSError):
            lines.append("[WARN] Could not read local automatic update settings.")
    if os.environ.get("KHUDI_NO_UPDATE_CHECK") != "1":
        upd = cached_update_status(REPO_ROOT, refresh=True)
        if upd["status"] == "update-available":
            lines.append(f"[info] Update: {upd['detail']} {upgrade_hint(upd)}")
        elif upd["status"] == "up-to-date":
            lines.append("[ok] Update: up to date")
        else:
            lines.append(f"[info] Update check: {upd['detail']}")

    return (1 if failed else 0), lines
