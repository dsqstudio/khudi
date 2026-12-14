"""Make, check, run, and find layers."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from .config import data_root
from .layers import LayerError, _clean_slug, layer_dangers, layer_skill_root, parse_layer_toml, resolve_layer, skill_clashes
from .wisdoms import check_leaks_tree

TOOL_SUFFIXES = {".py", ".sh"}


def _tools(layer_dir: Path) -> dict[str, Path]:
    folder = layer_dir / "tools"
    files = sorted(folder.iterdir()) if folder.is_dir() else []
    return {f.stem: f for f in files if f.is_file() and not f.name.startswith((".", "_")) and (f.suffix in TOOL_SUFFIXES or os.access(f, os.X_OK))}


def run_command(identifier: str, args: list[str]) -> list[str]:
    """Build the command for one of a layer's tools, adding Nix packages for programs this machine lacks."""
    layer = resolve_layer(identifier)
    if layer is None:
        raise LayerError(f"layer not installed: {identifier}. See `khudi layer list`")
    tools = _tools(Path(layer["path"]))
    if not tools:
        raise LayerError(f"layer '{layer['slug']}' has skills but no tools to run")
    pick = args[0].removesuffix(".py").removesuffix(".sh") if args else ""
    if pick in tools:
        tool, rest = tools[pick], args[1:]
    elif len(tools) == 1:
        tool, rest = next(iter(tools.values())), args
    else:
        raise LayerError(f"say which tool to run: khudi run {identifier} <{' | '.join(tools)}>")
    launcher = {".py": [sys.executable], ".sh": ["sh"]}.get(tool.suffix, [])
    cmd = [*launcher, str(tool), *rest]
    missing = layer["deps"]["missing"]
    if not missing:
        return cmd
    if shutil.which("nix"):
        flags = ["--extra-experimental-features", "nix-command flakes"]
        return ["nix", *flags, "shell", *(f"nixpkgs#{m['nix_pkg']}" for m in missing), "-c", *cmd]
    raise LayerError(f"'{layer['slug']}' needs: " + "; ".join(f"{m['bin']} ({m['hint']})" for m in missing))


def new_layer(name: str, parent: Path) -> Path:
    """Write a small working layer from the template shipped with the make-layer skill."""
    slug = _clean_slug(name)
    if slug != name.strip():
        raise LayerError(f"use lowercase letters, digits, and dashes for a layer name, for example '{slug}'")
    dest = parent.expanduser().resolve() / slug
    if dest.exists():
        raise LayerError(f"{dest} already exists")
    module = re.sub(r"[^a-z0-9]+", "_", slug)
    for src in sorted((data_root() / "core" / "make-layer" / "template").rglob("*")):
        if src.is_file() and "__pycache__" not in src.parts:
            rel = str(src.relative_to(data_root() / "core" / "make-layer" / "template"))
            out = dest / rel.replace("NAME", slug).replace("MODULE", module).replace("dot-", ".")
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(src.read_text(encoding="utf-8").replace("{{name}}", slug).replace("{{module}}", module), encoding="utf-8")
    return dest


def _frontmatter(skill_md: Path) -> dict[str, str]:
    text = skill_md.read_text(encoding="utf-8", errors="replace")
    parts = text.split("---", 2) if text.startswith("---") else []
    if len(parts) < 3:
        return {}
    flat = re.sub(r":\s*[>|]-?\s*\n\s+", ": ", parts[1])
    return {m.group(1): m.group(2).strip().strip("\"'") for m in re.finditer(r"^(\w+):[ \t]*(\S.*)$", flat, re.M)}


def check_layer(layer_dir: Path, *, run_tests: bool = True) -> list[tuple[bool, str]]:
    """Check that a stranger could install, trust, and use this layer. Returns [(passed, message)]."""
    d = layer_dir.expanduser().resolve()
    if not d.is_dir():
        raise LayerError(f"not a folder: {d}")
    out: list[tuple[bool, str]] = []

    meta = parse_layer_toml(d)
    has_toml = (d / "layer.toml").is_file() or (d / "pack.toml").is_file()
    out.append((has_toml and bool(meta["description"]), f"layer.toml names and describes the layer ('{meta['name']}')"))
    out.append(((d / "README.md").is_file(), "README.md tells people what it does"))

    skills = sorted(layer_skill_root(d).glob("*/SKILL.md"))
    out.append((bool(skills), f"{len(skills)} skill(s) found"))
    for s in skills:
        fm = _frontmatter(s)
        ok = fm.get("name") == s.parent.name and len(fm.get("description", "")) >= 20
        out.append((ok, f"skill '{s.parent.name}' has a matching name and a description that says when to use it"))

    text_files = [f for f in d.rglob("*") if f.is_file() and ".git" not in f.parts and f.suffix in {".md", ".py", ".sh", ".toml"}]
    bodies = {f: f.read_text(encoding="utf-8", errors="replace") for f in text_files}
    todo = [str(f.relative_to(d)) for f, t in bodies.items() if "TODO" in t]
    out.append((not todo, "no TODO left" + (f": {', '.join(todo)}" if todo else "")))
    fixed = [str(f.relative_to(d)) for f, t in bodies.items() if re.search(r"/home/\w|/Users/\w|\.khudi/layers/", t)]
    out.append((not fixed, "no path that exists only on one machine" + (f": {', '.join(fixed)} (use `khudi run`)" if fixed else "")))

    leaks = check_leaks_tree(d)
    out.append((not leaks, "no secrets or personal contacts" + "".join(f"\n      {x}" for x in leaks[:5])))
    dangers = layer_dangers(d)
    out.append((not dangers, "it stays inside its own folder" + "".join(f"\n      {x}" for x in dangers)))
    clashes = skill_clashes(d, str(d))
    out.append((not clashes, "skill names are free" + (f": {', '.join(f'{k} is taken by {v}' for k, v in clashes.items())}" if clashes else "")))

    if run_tests:
        if list((d / "tests").glob("test*.py")):
            rc = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=d, capture_output=True, text=True)
            out.append((rc.returncode == 0, "its tests pass" + ("" if rc.returncode == 0 else "\n" + rc.stderr.strip()[-600:])))
        else:
            out.append((not _tools(d), "its tools have tests"))
    return out


def find_layers(words: list[str], *, timeout: int = 8) -> list[dict]:
    """Search public GitHub repositories tagged `khudi-layer`. Sends only the words given."""
    q = urllib.parse.quote_plus(" ".join(["topic:khudi-layer", *words]))
    req = urllib.request.Request(
        f"https://api.github.com/search/repositories?q={q}&sort=stars&per_page=20",
        headers={"User-Agent": "khudi", "Accept": "application/vnd.github+json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except (OSError, ValueError, urllib.error.URLError) as exc:
        raise LayerError(f"could not search GitHub: {exc}") from exc
    return [
        {"spec": r["full_name"], "stars": r.get("stargazers_count", 0), "description": r.get("description") or ""}
        for r in data.get("items") or []
    ]
