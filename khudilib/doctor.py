"""Health diagnostics for Khudi: Python 3, SQLite FTS5, harnesses, brain/, lint, and backups."""
from __future__ import annotations

import datetime
import os
import shutil
import sqlite3
import sys
from pathlib import Path

from .config import REPO_ROOT, config_path, khudi_home, resolve_paths
from .harnesses import HARNESSES, collect_skill_folders, resolve_harness_paths
from .layers import layer_skill_dirs, list_installed_layers
from .nudges import dreaming_status
from .store import sqlite_vec_available
from .updater import check_update
from .wisdoms import lint as run_lint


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


def run_doctor(profile: str | None = None, dir_override: str | None = None) -> tuple[int, list[str]]:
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
    packs = prof_cfg.get("skill_packs", ["agent", "packs"])
    disabled = list(prof_cfg.get("disabled_skills") or ())
    user_skills_dir = brain_dir / "skills"
    custom_skills = sorted(p.parent.name for p in user_skills_dir.glob("*/SKILL.md")) if user_skills_dir.is_dir() else []
    ls_dirs = layer_skill_dirs()
    active_skills = collect_skill_folders(
        packs,
        disabled_skills=disabled,
        layer_skill_dirs=ls_dirs,
        extra_skill_dirs=[user_skills_dir],
    )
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
        if not layer.get("exists"):
            lines.append(f"[WARN] Layer '{layer['slug']}': directory missing ({layer.get('path')})")
        elif missing_bins:
            for m in missing_bins:
                lines.append(f"[WARN] Layer '{layer['slug']}' missing bin '{m['bin']}' (install: {m['hint']})")
        else:
            lines.append(f"[ok] Layer '{layer['slug']}': {len(layer['skills'])} skill(s) ({layer.get('kind', 'git')})")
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

    detected_list = []
    for spec in HARNESSES:
        detected, sdir, rule_file = resolve_harness_paths(spec)
        if detected:
            synced = len(list(sdir.glob("khudi-*"))) if sdir.is_dir() else 0
            rule_flag = "+rule" if rule_file.is_file() else ""
            hook_flag = "+hook" if spec.id == "claude" and (rule_file.parent.parent / "settings.json").is_file() else ""
            detected_list.append(f"{spec.label} ({synced} skills{rule_flag}{hook_flag})")
    if detected_list:
        lines.append(f"[ok] Harnesses: {', '.join(detected_list)}")
    else:
        lines.append("[info] Harnesses: none auto-detected (~/.claude, ~/.cursor, ~/.gemini/antigravity, ~/.codex, ~/.t3, ~/.hermes, ~/.openclaw, ~/.rakazo)")

    if brain_dir.is_dir():
        dr = dreaming_status(brain_dir)
        if dr["due"]:
            lines.append(f"[info] Dreaming: due ({dr['last_dream'] or 'none yet'}, {dr['new_entries']} new log entries)")
        else:
            lines.append(f"[ok] Dreaming: {dr['last_dream'] or 'clean'} ({dr['new_entries']} new since last pass)")

    bk_state, bk_msg = _backup_status(brain_dir)
    lines.append(f"[{bk_state}] Backup: {bk_msg}")

    if os.environ.get("KHUDI_NO_UPDATE_CHECK") != "1":
        upd = check_update(REPO_ROOT, fetch=True, timeout=3)
        if upd["status"] == "update-available":
            lines.append(f"[info] Update: {upd['detail']} (ask user to accept/deny: ./khudi update --apply)")
        elif upd["status"] == "up-to-date":
            lines.append("[ok] Update: up to date")
        else:
            lines.append(f"[info] Update check: {upd['detail']}")

    return (1 if failed else 0), lines
