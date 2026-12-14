"""Bring an install made before 0.7 up to date, once, without losing anything the user had.

Originals are copied to ~/.khudi/backups/pre-0.7/ first. Every step can be interrupted and run again.
log.md is never edited.
"""
from __future__ import annotations

import contextlib
import fcntl
import os
import re
import shutil
import sqlite3
import sys
from pathlib import Path

from .config import CONFIG_SCHEMA, config_path, khudi_home, load_config, update_config
from .names import BUNDLED_LAYERS, RENAMED_SKILLS, new_skill_name

OLD_DB, NEW_DB = "codex.sqlite", "people.sqlite"


class MigrationError(RuntimeError):
    """The old install was left as it was. The message says what to do."""


def backup_root() -> Path:
    return khudi_home() / "backups" / "pre-0.7"


def _keep(src: Path, label: str = "") -> None:
    """Copy one original into the backup folder, never replacing an earlier backup."""
    dest = backup_root() / label / src.name
    if src.is_file() and not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        os.chmod(backup_root(), 0o700)
        shutil.copy2(src, dest)


def _label(brain_dir: Path) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "-", str(brain_dir.resolve())).strip("-")[-80:]


def _tables(conn: sqlite3.Connection) -> dict[str, int]:
    names = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")]
    return {n: conn.execute(f'SELECT count(*) FROM "{n}"').fetchone()[0] for n in names}


def _guard_ignore_files(brain_dir: Path) -> None:
    """Where a .gitignore or .stignore hides the old database, hide the new one too: it holds private contacts."""
    stop = Path.home().resolve()
    folder = brain_dir.resolve()
    for d in (folder, *folder.parents):
        for name in (".gitignore", ".stignore"):
            f = d / name
            if not f.is_file():
                continue
            text = f.read_text(encoding="utf-8", errors="replace")
            lines = text.splitlines()
            extra = [
                new
                for line in lines
                if "codex" in line and not line.lstrip().startswith(("//", "#"))
                for new in [line.replace("codex.", "people.").replace("codex-latest", "people-latest")]
                if new not in lines and new != line
            ]
            if extra:
                f.write_text(text.rstrip("\n") + "\n" + "\n".join(extra) + "\n", encoding="utf-8")
        if d == stop or (d / ".git").exists():
            break


def migrate_people_db(brain_dir: Path) -> bool:
    """Move codex.sqlite to people.sqlite: copy, check, then retire the original. Returns True if it moved."""
    old, new = brain_dir / OLD_DB, brain_dir / NEW_DB
    if not old.is_file() or new.exists():
        return False
    with (brain_dir / "codex.write.lock").open("a+", encoding="utf-8") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        if not old.is_file() or new.exists():  # another process finished it while this one waited
            return False
        _guard_ignore_files(brain_dir)
        tmp = brain_dir / f"{NEW_DB}.incoming"
        tmp.unlink(missing_ok=True)
        label = _label(brain_dir)
        try:
            with contextlib.closing(sqlite3.connect(str(old), timeout=15.0, isolation_level=None)) as src:
                src.execute("BEGIN IMMEDIATE")  # no one can write to the original while it is copied
                want = _tables(src)
                with contextlib.closing(sqlite3.connect(str(old), timeout=15.0)) as reader:
                    with contextlib.closing(sqlite3.connect(str(tmp))) as dst:
                        reader.backup(dst)
                        healthy = dst.execute("PRAGMA quick_check").fetchone()[0]
                        got = _tables(dst)
                if healthy != "ok" or got != want or not want:
                    raise MigrationError(f"the copy does not match ({healthy}; {len(got)} of {len(want)} tables)")
                # The checked copy is also the backup: unlike the bare file, it includes unflushed writes.
                keep = backup_root() / label / OLD_DB
                keep.parent.mkdir(parents=True, exist_ok=True)
                os.chmod(backup_root(), 0o700)
                if not keep.exists():
                    shutil.copy2(tmp, keep)
                os.chmod(tmp, old.stat().st_mode & 0o777)
                os.replace(tmp, new)
                src.execute("ROLLBACK")
        except (sqlite3.Error, OSError, MigrationError) as exc:
            tmp.unlink(missing_ok=True)
            raise MigrationError(
                f"contacts were not upgraded, and {old} was left exactly as it was: it could not be copied ({exc}). "
                "Restore it from a backup or move it aside, then run `khudi sync`"
            ) from exc
        for leftover in (old, brain_dir / f"{OLD_DB}-wal", brain_dir / f"{OLD_DB}-shm"):
            leftover.unlink(missing_ok=True)
        snap = brain_dir / "snapshots" / "codex-latest.sqlite"
        if snap.is_file() and not (snap.parent / "people-latest.sqlite").exists():
            snap.rename(snap.parent / "people-latest.sqlite")
    (brain_dir / "codex.write.lock").unlink(missing_ok=True)
    return True


def _rename_overrides(brain_dir: Path) -> list[str]:
    """Rename the user's own versions of built-in skills so that they still win."""
    notes: list[str] = []
    root = brain_dir / "skills"
    for old, new in RENAMED_SKILLS.items():
        src, dst = root / old, root / new
        if not (src / "SKILL.md").is_file():
            continue
        if dst.exists():
            notes.append(f"kept your skill '{old}' under its old name, because you already have one called '{new}'")
            continue
        src.rename(dst)
        notes.append(f"your skill '{old}' is now '{new}'")
    return notes


def _layers_for(prof: dict) -> list[str]:
    """Everything the old install offered, so no skill disappears."""
    packs = [str(x) for x in prof.get("skill_packs") or ("agent", "packs")]
    want = list(BUNDLED_LAYERS)
    if "packs" not in packs:
        want = [x for x in want if x not in ("people", "day", "upkeep")]
    if "agent" not in packs:
        want = [x for x in want if x not in ("writing", "craft")]
    return want + [x for x in packs if Path(x).expanduser().is_absolute() and Path(x).expanduser().is_dir()]


def needs_migration() -> bool:
    if not config_path().is_file():
        return False
    return int(load_config().get("khudi", {}).get("schema") or 1) < CONFIG_SCHEMA


def migrate() -> list[str]:
    """Upgrade khudi.toml, layers, contacts, and private skills. Returns notes for the user, or [] if nothing was due."""
    if not needs_migration():
        return []
    home = khudi_home()
    with (home / ".migrate.lock").open("a+", encoding="utf-8") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        if not needs_migration():
            return []
        return _migrate_locked(home)


def _migrate_locked(home: Path) -> list[str]:
    from .harnesses import HARNESSES, resolve_harness_paths
    from .layers import _load_manifest, _save_manifest, add_layer, bundled_dir, layer_skill_root, seed_stubs

    cfg = load_config()
    profiles: dict[str, dict] = cfg.get("profiles") or {}
    _keep(config_path())
    _keep(home / "layers.json")
    notes = [f"Khudi 0.7: your setup was upgraded. The originals are in {backup_root()}"]

    brains = [(name, Path(str(p["brain_dir"])).expanduser()) for name, p in profiles.items() if p.get("brain_dir")]
    for name, brain in brains:
        if not brain.is_dir():
            continue
        try:
            if migrate_people_db(brain):
                notes.append(f"contacts in '{name}' moved from {OLD_DB} to {NEW_DB}, checked table by table")
        except MigrationError as exc:
            notes.append(str(exc))
        notes += _rename_overrides(brain)

    active = profiles.get(str(cfg.get("khudi", {}).get("active_profile") or "default"), {})
    layers = _layers_for(active)
    old_lock = _load_manifest()
    _save_manifest([{"rev": "", "overrides": [], **x} for x in old_lock if x.get("spec")])
    layers += [str(x["spec"]) for x in old_lock if x.get("spec") and str(x["spec"]) not in layers]

    # Copies of community and private skills used to carry a khudi- prefix and no marker.
    stale: set[str] = set()
    for entry in old_lock:
        stale |= {p.parent.name for p in layer_skill_root(Path(str(entry.get("path") or ""))).glob("*/SKILL.md")}
    for _, brain in brains:
        stale |= {p.parent.name for p in (brain / "skills").glob("*/SKILL.md")}
    for spec in HARNESSES:
        found, skills_dir, _ = resolve_harness_paths(spec)
        for s in stale if found else ():
            dst = skills_dir / f"khudi-{s}"
            if dst.is_symlink():
                dst.unlink()
            elif dst.is_dir():
                shutil.rmtree(dst)

    for name, p in profiles.items():
        off = list(dict.fromkeys(new_skill_name(str(x)) for x in p.get("disabled_skills") or ()))
        # Two old skills can share one new name. Keep it on unless every old one was off.
        was_off = {str(x).removeprefix("khudi-") for x in p.get("disabled_skills") or ()}
        shipped = {"starter-wisdoms", "onboarding"}
        if "setup" in off and not shipped <= was_off:
            off.remove("setup")
        update_config(f"profiles.{name}", disabled_skills=off, skill_packs=None, focus=None)
    update_config("khudi", layers=layers, schema=CONFIG_SCHEMA)
    (home / "layers.json").unlink(missing_ok=True)
    for path in [x for x in layers if Path(x).is_absolute() and x not in {str(e.get("spec")) for e in old_lock}]:
        add_layer(path, None, allow_override=True)
    for _, brain in brains:
        for x in layers:
            if x in BUNDLED_LAYERS and brain.is_dir():
                seed_stubs(bundled_dir(x), brain)
    note = "\n".join(notes) + (
        "\nTell the user briefly: `khudi codex` is now `khudi people`, and skills have shorter names. "
        "If they use the Khudi plugin instead of the command line, the optional skills are now their own plugins: "
        + ", ".join(f"khudi-{x}" for x in BUNDLED_LAYERS) + "."
    )
    (home / "upgrade-note.txt").write_text(note, encoding="utf-8")
    notes.append("all the skills you had are still on, now grouped into layers: see `khudi layer list`")
    return notes


def migrate_or_explain() -> bool:
    """Run the upgrade from any command. Returns True if it ran. Notes go to stderr so command output stays clean."""
    try:
        notes = migrate()
    except (MigrationError, OSError, ValueError) as exc:
        print(f"khudi: upgrade to 0.7 stopped, nothing was lost: {exc}", file=sys.stderr)
        return False
    for n in notes:
        print(f"khudi: {n}", file=sys.stderr)
    return bool(notes)


__all__ = ["MigrationError", "backup_root", "migrate", "migrate_or_explain", "migrate_people_db", "needs_migration"]
