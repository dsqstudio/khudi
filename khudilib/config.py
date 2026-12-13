"""Configuration and profile resolution for Khudi (stdlib only, no tomllib hard dep)."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

try:
    import tomllib  # Python 3.11+
except ModuleNotFoundError:  # pragma: no cover
    tomllib = None  # type: ignore[assignment]


REPO_ROOT = Path(__file__).resolve().parent.parent

FOCUS_DISABLED_SKILLS: dict[str, tuple[str, ...]] = {
    "both": (),
    "work": ("groceries-and-meals", "smart-shopper"),
    "personal": ("bench-collaboration",),
}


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


def _parse_simple_toml(text: str) -> dict:
    """Minimal TOML parser for flat sections, strings, and string lists (Python 3.8+ fallback)."""
    if tomllib is not None:
        return tomllib.loads(text)
    data: dict = {}
    cur = data
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            parts = [p.strip().strip('"').strip("'") for p in line[1:-1].split(".")]
            cur = data
            for part in parts:
                cur = cur.setdefault(part, {})
            continue
        if "=" in line:
            k, _, v = line.partition("=")
            k = k.strip()
            v = v.strip()
            if v.startswith("[") and v.endswith("]"):
                items = [x.strip().strip('"').strip("'") for x in v[1:-1].split(",") if x.strip()]
                cur[k] = items
            elif (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
                cur[k] = v[1:-1]
            elif v in ("true", "false"):
                cur[k] = v == "true"
            elif v.isdigit():
                cur[k] = int(v)
            else:
                cur[k] = v
    return data


def load_config() -> dict:
    """Load ~/.khudi/khudi.toml if present, else empty dict."""
    p = config_path()
    if not p.exists():
        return {}
    return _parse_simple_toml(p.read_text(encoding="utf-8"))


def save_profile_config(
    profile: str,
    brain_dir: Path,
    db_path: Path | None = None,
    *,
    skill_packs: list[str] | None = None,
    focus: str | None = None,
    disabled_skills: list[str] | None = None,
    set_active: bool = True,
) -> Path:
    """Create or update ~/.khudi/khudi.toml cleanly without external deps."""
    cfg = load_config()
    kh = cfg.setdefault("khudi", {})
    if set_active or "active_profile" not in kh:
        kh["active_profile"] = profile
    profiles = cfg.setdefault("profiles", {})
    prof = profiles.setdefault(profile, {})
    prof["brain_dir"] = str(brain_dir)
    prof["db_path"] = str(db_path or (brain_dir.parent / "khudi.sqlite"))
    prof["skill_packs"] = skill_packs if skill_packs is not None else prof.get("skill_packs", ["agent", "packs"])
    if focus is not None:
        prof["focus"] = focus
    if disabled_skills is not None:
        prof["disabled_skills"] = list(disabled_skills)

    lines = [
        "# Khudi configuration — local sovereign memory settings",
        "",
        "[khudi]",
        f'active_profile = "{kh["active_profile"]}"',
        "",
    ]
    for name, pdata in sorted(profiles.items()):
        lines.append(f"[profiles.{name}]")
        lines.append(f'brain_dir = "{pdata["brain_dir"]}"')
        lines.append(f'db_path = "{pdata["db_path"]}"')
        packs_lit = ", ".join(f'"{x}"' for x in pdata.get("skill_packs", ["agent", "packs"]))
        lines.append(f"skill_packs = [{packs_lit}]")
        if pdata.get("focus"):
            lines.append(f'focus = "{pdata["focus"]}"')
        if pdata.get("disabled_skills") is not None:
            dis_lit = ", ".join(f'"{x}"' for x in pdata.get("disabled_skills", []))
            lines.append(f"disabled_skills = [{dis_lit}]")
        if pdata.get("pronoun_name"):
            lines.append(f'pronoun_name = "{pdata["pronoun_name"]}"')
        if pdata.get("pronouns"):
            lines.append(f'pronouns = "{pdata["pronouns"]}"')
        lines.append("")

    cp = config_path()
    cp.parent.mkdir(parents=True, exist_ok=True)
    tmp = cp.with_suffix(".toml.tmp")
    tmp.write_text("\n".join(lines), encoding="utf-8")
    os.replace(tmp, cp)
    return cp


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
