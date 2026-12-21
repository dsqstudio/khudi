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
import subprocess
import sys
from pathlib import Path

from .config import CONFIG_SCHEMA, brain_at, config_path, edit_config, khudi_home, load_config
from .names import BUNDLED_LAYERS, MERGED_SKILLS, RENAMED_SKILLS, SHIPPED_BEFORE_07, new_skill_name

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


def _ignored_by_git(path: Path) -> bool:
    try:
        rc = subprocess.run(["git", "-C", str(path.parent), "check-ignore", "-q", path.name], capture_output=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return rc.returncode == 0


def guard_ignore_files(brain_dir: Path) -> list[str]:
    """Wherever the old contacts database is hidden from git or Syncthing, hide the new one too. Returns warnings."""
    warnings: list[str] = []
    folder = brain_dir.resolve()
    home = Path.home().resolve()
    for d in (folder, *folder.parents):
        for name in (".gitignore", ".stignore"):
            f = d / name
            if not f.is_file():
                continue
            lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
            extra: list[str] = []
            for line in lines:
                if "codex" not in line or line.lstrip().startswith(("//", "#")):
                    continue
                # The same rule for the new name, no wider: hiding more could drop contacts from a backup.
                new = line.replace("codex-latest", "people-latest").replace("codex.", "people.")
                if "codex" in new or re.search(r"people\.\*[^/]*$", new):  # "codex*" or "codex.*" would also hide people.md
                    new = re.sub(r"(?:codex|people\.\*)[^/]*$", "people.sqlite*", new)
                if new != line and new not in lines and new not in extra:
                    extra.append(new)
            if extra:
                try:
                    with f.open("a", encoding="utf-8") as fh:
                        fh.write(("" if not lines or f.read_bytes().endswith(b"\n") else "\n") + "\n".join(extra) + "\n")
                except OSError:
                    warnings.append(f"add this to {f} yourself, so your contacts stay private: {' '.join(extra)}")
        if d == home or (d / ".git").exists():
            break
    # Rules kept elsewhere, such as .git/info/exclude or a global ignore file.
    if _ignored_by_git(brain_dir / OLD_DB) and not _ignored_by_git(brain_dir / NEW_DB):
        try:
            with (brain_dir / ".gitignore").open("a", encoding="utf-8") as fh:
                fh.write(f"{NEW_DB}*\n")
        except OSError:
            warnings.append(f"git can now see {brain_dir / NEW_DB}: add {NEW_DB}* to your ignore rules")
    return warnings


def migrate_people_db(brain_dir: Path) -> bool:
    """Move codex.sqlite to people.sqlite: copy, check, then retire the original. Returns True if it moved."""
    link, new_link = brain_dir / OLD_DB, brain_dir / NEW_DB
    if not link.is_file() or new_link.exists():
        return False
    with (brain_dir / "codex.write.lock").open("a+", encoding="utf-8") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        if not link.is_file() or new_link.exists():  # another process finished it while this one waited
            return False
        guard_ignore_files(brain_dir)
        old = link.resolve()  # a symlinked database stays where the user put it
        new = old.with_name(NEW_DB)
        tmp = old.with_name(f"{NEW_DB}.incoming")
        tmp.unlink(missing_ok=True)
        try:
            with contextlib.closing(sqlite3.connect(str(old), timeout=15.0, isolation_level=None)) as src:
                src.execute("BEGIN IMMEDIATE")  # no one can write to the original while it is copied
                want = _tables(src)
                if new.exists():  # only possible behind a link: an earlier run stopped just before making the new one
                    with contextlib.closing(sqlite3.connect(str(new))) as done:
                        if _tables(done) != want:
                            raise MigrationError(f"{new} already exists and is different")
                with contextlib.closing(sqlite3.connect(str(old), timeout=15.0)) as reader:
                    with contextlib.closing(sqlite3.connect(str(tmp))) as dst:
                        reader.backup(dst)
                        healthy = dst.execute("PRAGMA quick_check").fetchone()[0]
                        got = _tables(dst)
                if healthy != "ok" or got != want or not want:
                    raise MigrationError(f"the copy does not match ({healthy}; {len(got)} of {len(want)} tables)")
                # The checked copy is also the backup: unlike the bare file, it includes unflushed writes.
                keep = people_backup(brain_dir)
                keep.parent.mkdir(parents=True, exist_ok=True)
                os.chmod(backup_root(), 0o700)
                if not keep.exists():
                    shutil.copy2(tmp, keep)
                os.chmod(tmp, old.stat().st_mode & 0o777)
                os.replace(tmp, new)
                if link.is_symlink():
                    new_link.symlink_to(new)
                src.execute("ROLLBACK")
        except (sqlite3.Error, OSError, MigrationError) as exc:
            tmp.unlink(missing_ok=True)
            raise MigrationError(
                f"contacts were not upgraded, and {old} was left exactly as it was: it could not be copied ({exc}). "
                "Restore it from a backup or move it aside, then run `khudi sync`"
            ) from exc
        for leftover in {link, old, *(old.with_name(f"{OLD_DB}{x}") for x in ("-wal", "-shm"))}:
            leftover.unlink(missing_ok=True)
        snap = brain_dir / "snapshots" / "codex-latest.sqlite"
        if snap.is_file() and not (snap.parent / "people-latest.sqlite").exists():
            snap.rename(snap.parent / "people-latest.sqlite")
    (brain_dir / "codex.write.lock").unlink(missing_ok=True)
    return True


def people_backup(brain_dir: Path) -> Path:
    """Where the pre-0.7 copy of this brain's contacts is kept."""
    return backup_root() / _label(brain_dir) / OLD_DB


def _rename_overrides(brain_dir: Path) -> list[str]:
    """Rename the user's own versions of built-in skills so that they still win."""
    notes: list[str] = []
    root = brain_dir / "skills"
    for old, new in RENAMED_SKILLS.items():
        src, dst = root / old, root / new
        if not (src / "SKILL.md").is_file():
            continue
        if old in MERGED_SKILLS.get(new, ()):
            notes.append(f"kept your skill '{old}' under its own name: Khudi's '{new}' now does more than that one did")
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
    cfg = load_config()
    if "mcp" in cfg and not ({"profiles", "khudi"} & cfg.keys()):
        return False  # A new server-only setup never had pre-0.7 skills.
    return int(cfg.get("khudi", {}).get("schema") or 1) < CONFIG_SCHEMA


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
    from .harnesses import adopt_old_copies
    from .layers import _load_manifest, _save_manifest, bundled_dir, layer_skill_root, seed_stubs

    cfg = load_config()
    profiles: dict[str, dict] = cfg.get("profiles") or {}
    old_lock = _load_manifest()
    _keep(config_path())
    _keep(home / "layers.json")
    notes = [f"Khudi 0.7: your setup was upgraded. The originals are in {backup_root()}"]

    brains = [(name, brain_at(name, str(p["brain_dir"]))) for name, p in profiles.items() if p.get("brain_dir")]
    for name, brain in brains:
        if not brain.is_dir() and brain.parts[-4:] != (".khudi", "profiles", name, "brain"):
            raise MigrationError(f"the memory of '{name}' is not where khudi.toml says: {brain}. Connect that disk, and run this again. If it is gone for good, take the brain_dir line out of khudi.toml")
    for name, brain in brains:
        if not brain.is_dir():
            continue
        notes += guard_ignore_files(brain)
        try:
            if migrate_people_db(brain):
                notes.append(f"contacts in '{name}' moved from {OLD_DB} to {NEW_DB}, checked table by table")
        except MigrationError as exc:
            notes.append(str(exc))
        notes += _rename_overrides(brain)

    # Everything any profile offered stays on. Custom packs become layers, which `khudi sync` then installs.
    wanted = [x for p in (profiles.values() or [{}]) for x in _layers_for(p)]
    layers = [x for x in BUNDLED_LAYERS if x in wanted]
    layers += [x for x in dict.fromkeys(wanted) if x not in BUNDLED_LAYERS]
    layers += [str(x["spec"]) for x in old_lock if x.get("spec") and str(x["spec"]) not in layers]
    _save_manifest([{"rev": "", "overrides": [], **x} for x in old_lock if x.get("spec")])
    theirs: set[str] = set()
    for x in old_lock:
        names = {p.parent.name for p in layer_skill_root(Path(str(x.get("path") or ""))).glob("*/SKILL.md")}
        theirs |= names
        for s in sorted(names & set(SHIPPED_BEFORE_07)):
            notes.append(f"layer '{x.get('slug')}' used to replace Khudi's '{s}'. Both are on now: its '{s}' and Khudi's '{new_skill_name(s)}'")
    theirs |= {p.parent.name for _, brain in brains for p in (brain / "skills").glob("*/SKILL.md")}
    adopt_old_copies(theirs, backup_root())

    changes: dict[tuple[str, ...], dict[str, object]] = {("khudi",): {"layers": layers, "schema": CONFIG_SCHEMA}}
    for name, p in profiles.items():
        was_off = [str(x).removeprefix("khudi-") for x in p.get("disabled_skills") or ()]
        off = list(dict.fromkeys(new_skill_name(x) for x in was_off))
        off = [x for x in off if x not in MERGED_SKILLS or MERGED_SKILLS[x] <= set(was_off)]
        changes[("profiles", name)] = {"disabled_skills": off, "skill_packs": None, "focus": None}
        if dict(brains).get(name) == (home / "profiles" / name / "brain").resolve():
            changes[("profiles", name)]["brain_dir"] = None  # the usual place, so the file can move between computers
            if Path(str(p.get("db_path") or "khudi.sqlite")).name == "khudi.sqlite":
                changes[("profiles", name)]["db_path"] = None
    edit_config(changes)  # one write: before it, the next run starts over, and after it, the upgrade is complete

    (home / "layers.json").unlink(missing_ok=True)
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


class UpgradePending(RuntimeError):
    """The upgrade could not finish. Nothing may change the setup until it does."""


def migrate_or_explain() -> bool:
    """Run the upgrade from any command. Returns True if it ran. Notes go to stderr so command output stays clean."""
    from .layers import LayerError

    try:
        notes = migrate()
    except (MigrationError, LayerError, OSError, ValueError) as exc:
        raise UpgradePending(f"the upgrade to 0.7 is not finished. Your memory still works, but nothing else will change until this is fixed: {exc}") from exc
    for n in notes:
        print(f"khudi: {n}", file=sys.stderr)
    return bool(notes)
