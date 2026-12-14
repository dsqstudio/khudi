"""Configuration and profile resolution for Khudi (stdlib only, no tomllib hard dep)."""
from __future__ import annotations

import hashlib
import json
import os
import re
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


def config_path() -> Path:
    """Return ~/.khudi/khudi.toml."""
    return khudi_home() / "khudi.toml"


def _toml_items(body: str) -> list[str]:
    return [m.group(1) if m.group(1) is not None else m.group(2) for m in re.finditer(r'"([^"]*)"|\'([^\']*)\'', body)]


def _parse_simple_toml(text: str) -> dict:
    """Parse TOML, falling back to sections, scalars, and string lists on Python 3.9 and 3.10."""
    if tomllib is not None:
        return tomllib.loads(text)
    data: dict = {}
    cur = data
    lines = iter(text.splitlines())
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        sec = re.match(r"^\[([^\[\]]+)\]\s*(?:#.*)?$", line)
        if sec:
            cur = data
            for part in sec.group(1).split("."):
                cur = cur.setdefault(part.strip().strip("\"'"), {})
            continue
        if "=" not in line:
            raise ValueError(f"cannot read line: {line}")
        k, _, v = line.partition("=")
        k, v = k.strip().strip("\"'"), v.strip()
        if v.startswith("["):
            while "]" not in re.sub(r'"[^"]*"|\'[^\']*\'', "", v):
                try:
                    v += " " + re.sub(r"^\s*#.*$", "", next(lines))
                except StopIteration:
                    raise ValueError(f"unterminated list: {k}") from None
            cur[k] = _toml_items(v)
        elif v[:1] in ("\"", "'"):
            end = v.find(v[0], 1)
            if end < 0:
                raise ValueError(f"unterminated string: {k}")
            cur[k] = v[1:end]
        else:
            v = v.split("#", 1)[0].strip()
            cur[k] = v == "true" if v in ("true", "false") else int(v) if v.isdigit() else v
    return data


def load_config() -> dict:
    """Load ~/.khudi/khudi.toml if present, else empty dict."""
    p = config_path()
    if not p.exists():
        return {}
    return _parse_simple_toml(p.read_text(encoding="utf-8"))


def _toml_value(v: object) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(json.dumps(str(x), ensure_ascii=False) for x in v) + "]"
    return str(v) if isinstance(v, int) else json.dumps(str(v), ensure_ascii=False)


def _edit_section(text: str, section: str, values: dict[str, object]) -> str:
    """Set (or with None, drop) keys in one [section], leaving every other line and comment as written."""
    head = re.search(rf"^\[{re.escape(section)}\][^\n]*\n?", text, re.M)
    if not head:
        new = "".join(f"{k} = {_toml_value(v)}\n" for k, v in values.items() if v is not None)
        return f"{text.rstrip()}\n\n[{section}]\n{new}" if text.strip() else f"[{section}]\n{new}"
    start = head.end()
    nxt = re.search(r"^\[", text[start:], re.M)
    end = start + nxt.start() if nxt else len(text)
    body = text[start:end]
    if body and not body.endswith("\n"):
        body += "\n"
    for k, v in values.items():
        pat = re.compile(rf"^{re.escape(k)}[ \t]*=[ \t]*(?:\[[^\]]*\]|\"[^\"\n]*\"|'[^'\n]*'|[^\n#]*)", re.M)
        found = pat.search(body)
        if v is None:
            body = re.sub(rf"^{re.escape(k)}[ \t]*=[^\n]*\n", "", body, flags=re.M)
        elif found:
            tail = " " if body[found.end() : found.end() + 1] == "#" else ""
            body = f"{body[: found.start()]}{k} = {_toml_value(v)}{tail}{body[found.end():]}"
        else:
            keep = body.rstrip("\n")
            gap = body[len(keep) :][1:] if keep else body
            body = (f"{keep}\n" if keep else "") + f"{k} = {_toml_value(v)}\n" + gap
    return text[:start] + body + text[end:]


NEW_CONFIG = """# Your Khudi setup. This file is yours: edit it, then run `khudi sync`.
# With khudi.lock and your brain folder, it rebuilds the same Khudi on any machine.
"""


def update_config(section: str, **values: object) -> Path:
    """Change keys in khudi.toml without touching anything else the user wrote there."""
    cp = config_path()
    text = cp.read_text(encoding="utf-8") if cp.is_file() else NEW_CONFIG
    new = _edit_section(text, section, values)
    _parse_simple_toml(new)  # never replace a readable file with one that does not parse
    if cp.is_file() and new == text:
        return cp
    cp.parent.mkdir(parents=True, exist_ok=True)
    target = cp.resolve()  # keep a dotfiles symlink pointing where it did
    tmp = target.with_suffix(".toml.tmp")
    tmp.write_text(new, encoding="utf-8")
    os.replace(tmp, target)
    return cp


def layer_lines() -> list[str]:
    """The layers list in khudi.toml, exactly as written."""
    return [str(x).strip() for x in load_config().get("khudi", {}).get("layers") or [] if str(x).strip()]


def full_spec(spec: str) -> str:
    """Expand a folder written as ~/x or ./x, so it matches the path in khudi.lock. Other specs are unchanged."""
    return str(Path(spec).expanduser().resolve()) if spec.startswith(("~", ".", "/")) else spec.removesuffix(".git") if "://" not in spec and "@" not in spec else spec


def enabled_layers() -> list[str]:
    """Layers named in khudi.toml: bundled names, owner/repo, git URLs, or folders."""
    return list(dict.fromkeys(full_spec(x) for x in layer_lines()))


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
    prof: dict[str, object] = {
        "brain_dir": str(brain_dir),
        "db_path": str(db_path or (brain_dir.parent / "khudi.sqlite")),
    }
    if disabled_skills is not None:
        prof["disabled_skills"] = list(disabled_skills)
    return update_config(f"profiles.{profile}", **prof)


def resolve_paths(profile: str | None = None, dir_override: str | Path | None = None) -> tuple[str, Path, Path, dict]:
    """Resolve (profile_name, brain_dir, db_path, profile_cfg).

    Priority: explicit --dir / KHUDI_DIR / WISDOMS_DIR > named/active profile in khudi.toml > default ~/.khudi/profiles/<profile>/brain.
    """
    cfg = load_config()
    active = profile or os.environ.get("KHUDI_PROFILE") or cfg.get("khudi", {}).get("active_profile") or "default"
    prof_cfg = cfg.get("profiles", {}).get(active, {})

    env_dir = os.environ.get("KHUDI_DIR") or os.environ.get("WISDOMS_DIR")
    if dir_override:
        brain_dir = Path(dir_override).expanduser().resolve()
    elif env_dir:
        brain_dir = Path(env_dir).expanduser().resolve()
    elif prof_cfg.get("brain_dir"):
        brain_dir = Path(prof_cfg["brain_dir"]).expanduser().resolve()
    else:
        brain_dir = (khudi_home() / "profiles" / active / "brain").resolve()

    if dir_override or env_dir:
        # Never write an index file inside or beside an external --dir target; store in XDG data dir unless it matches the profile brain_dir
        if prof_cfg.get("brain_dir") and Path(prof_cfg["brain_dir"]).expanduser().resolve() == brain_dir and prof_cfg.get("db_path"):
            db_path = Path(prof_cfg["db_path"]).expanduser().resolve()
        else:
            xdg = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "khudi"
            h = hashlib.sha256(str(brain_dir).encode()).hexdigest()[:8]
            db_path = (xdg / f"index-{h}.sqlite").resolve()
    elif prof_cfg.get("db_path"):
        db_path = Path(prof_cfg["db_path"]).expanduser().resolve()
    else:
        db_path = brain_dir.parent / "khudi.sqlite"

    return active, brain_dir, db_path, prof_cfg
