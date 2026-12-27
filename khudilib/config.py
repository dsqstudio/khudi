"""Configuration and profile resolution for Khudi (stdlib only, no tomllib hard dep)."""
from __future__ import annotations

import hashlib
import json
import os
import re
import socket
import tempfile
from pathlib import Path

try:
    import tomllib  # Python 3.11+
except ModuleNotFoundError:  # pragma: no cover
    tomllib = None  # type: ignore[assignment]


REPO_ROOT = Path(__file__).resolve().parent.parent

CONFIG_SCHEMA = 2  # 1 (or absent) is any install made before 0.7


def data_root() -> Path:
    """Return REPO_ROOT inside a source checkout, or khudilib/_bundle inside an installed wheel."""
    if (REPO_ROOT / "stubs").is_dir():
        return REPO_ROOT
    bundled = Path(__file__).resolve().parent / "_bundle"
    if (bundled / "stubs").is_dir():
        return bundled
    return REPO_ROOT


def khudi_home() -> Path:
    """Return the root ~/.khudi directory (override via KHUDI_HOME)."""
    env = os.environ.get("KHUDI_HOME")
    return Path(env).expanduser() if env else Path.home() / ".khudi"


def local_state_dir() -> Path:
    """Host-local state outside portable ~/.khudi (never synced across computers)."""
    base = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state")
    if not base.is_absolute():
        base = Path.home() / ".local/state"
    raw = json.dumps({"host": socket.gethostname(), "root": str(khudi_home().resolve())}, sort_keys=True, separators=(",", ":"))
    scope = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
    return base / "khudi" / scope


def server_name(name: str) -> bool:
    return name not in ("khudi", "t3-code", "t3-code-direct") and bool(re.fullmatch(r"[a-z][a-z0-9_-]{0,47}", name))


def endpoint(url: object) -> bool:
    """Literal HTTPS only. Some clients expand variables in their settings."""
    if not isinstance(url, str):
        return False
    match = re.fullmatch(r"https://([a-zA-Z0-9.-]+)(?::([0-9]{1,5}))?(?:/[a-zA-Z0-9._~/-]*)?", url)
    if not match or not 0 < int(match[2] or "443") <= 65535 or len(match[1]) > 253:
        return False
    return all(re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?", label)
               for label in match[1].split("."))


def atomic_write(target: Path, text: str, *, private: bool = False) -> None:
    """Create a private sibling and replace the target in one step."""
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and not os.access(target, os.W_OK):
        raise PermissionError(f"{target} is read-only")
    fd, name = tempfile.mkstemp(dir=target.parent, prefix=".khudi-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        if not private:
            if target.exists():
                os.chmod(name, target.stat().st_mode & 0o777)
            else:
                # Apply normal process umask so shared files (e.g. Git-tracked .khudi/ cases) are not stuck at 0600.
                cur_umask = os.umask(0o022)
                os.umask(cur_umask)
                os.chmod(name, 0o666 & ~cur_umask)
        os.replace(name, target)
    finally:
        Path(name).unlink(missing_ok=True)


def config_path() -> Path:
    """Return ~/.khudi/khudi.toml."""
    return khudi_home() / "khudi.toml"


def _scan_value(text: str, i: int) -> tuple[object, int]:
    """Read one TOML value starting at text[i]. Returns (value, index just after it)."""
    c = text[i : i + 1]
    if c in ('"', "'"):
        if text.startswith(c * 3, i):
            end = text.find(c * 3, i + 3)
            if end < 0:
                raise ValueError("a string is not closed")
            return text[i + 3 : end].removeprefix("\n"), end + 3
        j = i + 1
        while j < len(text) and text[j] not in (c, "\n"):
            j += 2 if c == '"' and text[j] == "\\" else 1
        if text[j : j + 1] != c:
            raise ValueError("a string is not closed")
        raw = text[i + 1 : j]
        return (json.loads(f'"{raw}"') if c == '"' else raw), j + 1
    if c in ("[", "{"):
        close, items, table, j = "]" if c == "[" else "}", [], {}, i + 1
        while True:
            m = re.compile(r"(?:[\s,]|#[^\n]*)*").match(text, j)
            j = m.end()
            if j >= len(text):
                raise ValueError("a list or table is not closed")
            if text[j] == close:
                return (items if c == "[" else table), j + 1
            if c == "{":
                key, j = _scan_key(text, j)
                value, j = _scan_value(text, j)
                _put(table, key, value)
            else:
                value, j = _scan_value(text, j)
                items.append(value)
    m = re.compile(r"[^\s,#\]}]+").match(text, i)
    if not m:
        raise ValueError("a value is missing")
    word = m.group(0)
    if word in ("true", "false"):
        return word == "true", m.end()
    try:
        return int(word.replace("_", "")), m.end()
    except ValueError:
        return word, m.end()


_KEY = re.compile(r"""[ \t]*((?:[A-Za-z0-9_-]+|"[^"\n]*"|'[^'\n]*')(?:[ \t]*\.[ \t]*(?:[A-Za-z0-9_-]+|"[^"\n]*"|'[^'\n]*'))*)[ \t]*""")


def _key_parts(raw: str) -> tuple[str, ...]:
    return tuple(a or b or c for a, b, c in re.findall(r"""([A-Za-z0-9_-]+)|"([^"]*)"|'([^']*)'""", raw))


def _scan_key(text: str, i: int) -> tuple[tuple[str, ...], int]:
    m = _KEY.match(text, i)
    if not m or text[m.end() : m.end() + 1] != "=":
        raise ValueError(f"cannot read this line: {text[i:].splitlines()[0].strip()}")
    eq = m.end() + 1
    return _key_parts(m.group(1)), eq + len(text[eq:]) - len(text[eq:].lstrip(" \t"))


def _put(table: dict, key: tuple[str, ...], value: object) -> None:
    for part in key[:-1]:
        table = table.setdefault(part, {})
    if key[-1] in table:
        raise ValueError(f"'{key[-1]}' is set twice")
    table[key[-1]] = value


def _scan_toml(text: str):
    """Yield ("table", path, start, end) and ("key", path, start, end, value) for each item, with its place in the text."""
    i, table = 0, ()
    while i < len(text):
        line_end = text.find("\n", i)
        line_end = len(text) if line_end < 0 else line_end
        line = text[i:line_end].strip()
        if not line or line.startswith("#"):
            i = line_end + 1
        elif line.startswith("["):
            if line.startswith("[["):
                raise ValueError("lists of tables ([[...]]) are not supported here")
            m = _KEY.match(text, text.index("[", i) + 1)
            if not m or text[m.end() : m.end() + 1] != "]":
                raise ValueError(f"cannot read this line: {line}")
            table = _key_parts(m.group(1))
            yield "table", table, i, line_end
            i = line_end + 1
        else:
            key, at = _scan_key(text, i)
            value, end = _scan_value(text, at)
            rest = text[end : text.find("\n", end) if "\n" in text[end:] else len(text)]
            if rest.strip() and not rest.strip().startswith("#"):
                raise ValueError(f"cannot read this line: {line}")
            yield "key", (*table, *key), i, end, value
            i = end + len(rest) + 1


def _parse_simple_toml(text: str) -> dict:
    """Parse TOML, with a small reader of our own on Python 3.9 and 3.10."""
    if tomllib is not None:
        return tomllib.loads(text)
    data: dict = {}
    for item in _scan_toml(text):
        if item[0] == "table":
            cur = data
            for part in item[1]:
                cur = cur.setdefault(part, {})
        else:
            _put(data, item[1], item[4])
    return data


def load_config() -> dict:
    """Load ~/.khudi/khudi.toml if present, else empty dict."""
    p = config_path()
    if not p.exists():
        return {}
    try:
        return _parse_simple_toml(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ConfigError(f"cannot read {p}: {exc}") from exc


def _toml_value(v: object) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(json.dumps(str(x), ensure_ascii=False) for x in v) + "]"
    return str(v) if isinstance(v, int) else json.dumps(str(v), ensure_ascii=False)


def _edit(text: str, section: tuple[str, ...], values: dict[str, object]) -> str:
    """Set (or with None, drop) keys in one table, leaving every other line and comment as written."""
    for key, value in values.items():
        items = list(_scan_toml(text))
        hit = next((x for x in items if x[0] == "key" and x[1] == (*section, key)), None)
        if hit:
            _, _, start, end, _ = hit
            if value is None:
                nl = text.find("\n", end)
                text = text[:start] + (text[nl + 1 :] if nl >= 0 else "")
            else:
                _, at = _scan_key(text, start)
                text = text[:at] + _toml_value(value) + text[end:]
            continue
        if value is None:
            continue
        line = f"{key} = {_toml_value(value)}\n"
        mine = [x for x in items if x[0] == "key" and x[1][: len(section)] == section and len(x[1]) == len(section) + 1]
        head = next((x for x in items if x[0] == "table" and x[1] == section), None)
        after = mine[-1] if mine and head and mine[-1][2] > head[2] else head
        if after:
            nl = text.find("\n", after[3])
            text = f"{text}\n{line}" if nl < 0 else text[: nl + 1] + line + text[nl + 1 :]
        else:
            name = ".".join(x if re.fullmatch(r"[A-Za-z0-9_-]+", x) else json.dumps(x) for x in section)
            text = f"{text.rstrip()}\n\n[{name}]\n{line}" if text.strip() else f"[{name}]\n{line}"
    return text


class ConfigError(ValueError):
    """khudi.toml could not be read or changed. The message says what to do."""


NEW_CONFIG = """# Your Khudi setup. This file is yours: edit it, then run `khudi sync`.
# With khudi.lock and your brain folder, it rebuilds the same Khudi on any machine.
"""


def edit_config(changes: dict[tuple[str, ...], dict[str, object]]) -> Path:
    """Change keys in khudi.toml in one step, without touching anything else the user wrote there."""
    cp = config_path()
    text = cp.read_text(encoding="utf-8") if cp.is_file() else NEW_CONFIG
    new = text
    try:
        for section, values in changes.items():
            new = _edit(new, section, values)
        _parse_simple_toml(new)  # never replace a readable file with one that does not parse
        if cp.is_file() and new == text:
            return cp
        atomic_write(cp.resolve(), new, private=True)  # preserve the user's dotfiles link
    except (OSError, ValueError) as exc:
        want = "\n".join(
            f"  [{'.'.join(sec)}]\n" + "\n".join(f"  {k} = {_toml_value(v)}" if v is not None else f"  (remove {k})" for k, v in vals.items())
            for sec, vals in changes.items()
        )
        raise ConfigError(f"cannot change {cp} ({exc}). Make this change yourself, then run `khudi sync`:\n{want}") from exc
    return cp


def update_config(section: str, **values: object) -> Path:
    """Change keys in one table, named with dots."""
    return edit_config({tuple(section.split(".", 1)): values})


def layer_lines() -> list[str]:
    """The layers list in khudi.toml, exactly as written."""
    return [str(x).strip() for x in load_config().get("khudi", {}).get("layers") or [] if str(x).strip()]


def short_path(path: Path | str) -> str:
    """Write a path under the home folder as ~/..., so a setup file can move between computers."""
    try:
        return f"~/{Path(path).resolve().relative_to(Path.home().resolve()).as_posix()}"
    except ValueError:
        return str(path)


_CHOICE = re.compile(r"((?:https?|file)://\S+?|[\w.-]+/[\w.-]+)@([\w.-]+(?:,[\w.-]+)*)")


def split_choice(spec: str) -> tuple[str, list[str]]:
    """owner/repo@pdf,docx -> (owner/repo, [docx, pdf]). Anything else has no choice in it: every skill is on."""
    m = _CHOICE.fullmatch(spec)
    return (m.group(1), sorted(set(m.group(2).split(",")))) if m else (spec, [])


def full_spec(spec: str) -> str:
    """One spelling for each spec, so that khudi.toml and khudi.lock agree: whole folder paths, and sorted choices."""
    base, only = split_choice(spec)
    if only:
        return f"{base.removesuffix('.git') if '://' not in base else base}@{','.join(only)}"
    return str(Path(spec).expanduser().resolve()) if spec.startswith(("~", ".", "/")) else spec.removesuffix(".git") if "://" not in spec and "@" not in spec else spec


def enabled_layers() -> list[str]:
    """Layers named in khudi.toml: bundled names, owner/repo, git URLs, or folders."""
    return list(dict.fromkeys(full_spec(x) for x in layer_lines()))


def brain_at(profile: str, written: str) -> Path:
    """The brain folder a profile names. If that is the usual place in another computer's home folder, the usual place here.

    Any other folder that is missing may be a disk that is not connected, so it is never swapped for a different brain.
    """
    named, usual = Path(written).expanduser().resolve(), (khudi_home() / "profiles" / profile / "brain").resolve()
    moved = named.parts[-4:] == (".khudi", "profiles", profile, "brain")
    return usual if moved and usual.is_dir() and not named.is_dir() else named


def save_profile_config(
    profile: str,
    brain_dir: Path,
    db_path: Path | None = None,
    *,
    disabled_skills: list[str] | None = None,
    set_active: bool = True,
) -> Path:
    """Record a profile in khudi.toml."""
    kh = load_config().get("khudi", {})
    values: dict[str, object] = {"schema": CONFIG_SCHEMA}
    if set_active or "active_profile" not in kh:
        values["active_profile"] = profile
    if "layers" not in kh:
        values["layers"] = []
    update_config("khudi", **values)
    # The usual places are not written down, and others are written from ~, so the file works on another computer.
    usual = khudi_home() / "profiles" / profile / "brain"
    db = db_path or brain_dir.parent / "khudi.sqlite"
    prof: dict[str, object] = {
        "brain_dir": None if brain_dir.resolve() == usual.resolve() else short_path(brain_dir),
        "db_path": None if db.resolve() == brain_dir.resolve().parent / "khudi.sqlite" else short_path(db),
    }
    if disabled_skills is not None or "disabled_skills" not in (load_config().get("profiles", {}).get(profile) or {}):
        prof["disabled_skills"] = list(disabled_skills or ())
    return update_config(f"profiles.{profile}", **prof)


def active_brain() -> Path | None:
    """The brain that khudi.toml says is in use. None while --dir-like settings in the environment point somewhere else."""
    if any(os.environ.get(k) for k in ("KHUDI_DIR", "WISDOMS_DIR", "KHUDI_PROFILE")):
        return None
    return resolve_paths()[1]


def kept_elsewhere() -> list[Path]:
    """Brain folders that a profile keeps outside Khudi's own folder."""
    rows = load_config().get("profiles", {}).items()
    return [brain_at(name, str(row["brain_dir"])) for name, row in rows if isinstance(row, dict) and row.get("brain_dir")]


def resolve_paths(profile: str | None = None, dir_override: str | Path | None = None, *, use_overrides: bool = True) -> tuple[str, Path, Path, dict]:
    """Resolve (profile_name, brain_dir, db_path, profile_cfg).

    Priority: explicit --dir / KHUDI_DIR / WISDOMS_DIR > named/active profile in khudi.toml > default ~/.khudi/profiles/<profile>/brain.
    """
    cfg = load_config()
    env = os.environ if use_overrides else {}
    active = profile or env.get("KHUDI_PROFILE") or cfg.get("khudi", {}).get("active_profile") or "default"
    prof_cfg = cfg.get("profiles", {}).get(active, {})

    env_dir = env.get("KHUDI_DIR") or env.get("WISDOMS_DIR")
    if dir_override:
        brain_dir = Path(dir_override).expanduser().resolve()
    elif env_dir:
        brain_dir = Path(env_dir).expanduser().resolve()
    elif prof_cfg.get("brain_dir"):
        brain_dir = brain_at(active, str(prof_cfg["brain_dir"]))
        if brain_dir != Path(prof_cfg["brain_dir"]).expanduser().resolve():
            prof_cfg = {k: v for k, v in prof_cfg.items() if k not in ("brain_dir", "db_path")}
    else:
        brain_dir = (khudi_home() / "profiles" / active / "brain").resolve()

    if dir_override or env_dir:
        # Never write an index file inside or beside an external --dir target; store in XDG data dir unless it matches the profile brain_dir
        if prof_cfg.get("brain_dir") and Path(prof_cfg["brain_dir"]).expanduser().resolve() == brain_dir and prof_cfg.get("db_path"):
            db_path = Path(prof_cfg["db_path"]).expanduser().resolve()
        elif not prof_cfg.get("brain_dir") and brain_dir == (khudi_home() / "profiles" / active / "brain").resolve():
            db_path = brain_dir.parent / "khudi.sqlite"
        else:
            xdg = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "khudi"
            h = hashlib.sha256(str(brain_dir).encode()).hexdigest()[:8]
            db_path = (xdg / f"index-{h}.sqlite").resolve()
    elif prof_cfg.get("db_path"):
        db_path = Path(prof_cfg["db_path"]).expanduser().resolve()
    else:
        db_path = brain_dir.parent / "khudi.sqlite"

    return active, brain_dir, db_path, prof_cfg
