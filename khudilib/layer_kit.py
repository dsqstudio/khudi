"""Make, check, run, and find layers."""
from __future__ import annotations

import hashlib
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
from .layers import LayerError, _clean_slug, check_composition, layer_dangers, parse_layer_toml, resolve_layer, skill_clashes, skills_of
from .wisdoms import check_leaks_tree

TOOL_SUFFIXES = {".py", ".sh"}
LAYER_TEST_TIMEOUT = 60


def data_dir(identifier: str, brain_dir: Path, *, create: bool = True) -> Path:
    """Where a layer keeps what it makes for this user: in their brain, so it is private, backed up, and never shared."""
    layer = resolve_layer(identifier)
    if layer is None:
        raise LayerError(f"layer not installed: {identifier}. See `khudi layer list`")
    folder = brain_dir / "data" / str(layer["slug"])
    if layer.get("member"):
        # A freed display name can later belong to another source.
        source = layer["url"] or layer["spec"].rsplit(":", 1)[0]
        folder = brain_dir / "data" / ".collections" / hashlib.sha256(source.encode()).hexdigest()[:16] / layer["member"]
    if create:
        folder.mkdir(parents=True, exist_ok=True)
    return folder


def _tools(layer_dir: Path, spec: str = "") -> dict[str, Path]:
    """Programs in tools/, and those that skills bring in their own scripts/ folder, as the Agent Skills layout has it."""
    out: dict[str, Path] = {}
    for at, skill in [(layer_dir / "tools", ""), *((d / "scripts", name) for name, d in skills_of(layer_dir, spec).items())]:
        for f in sorted(at.iterdir()) if at.is_dir() else []:
            if f.is_file() and not f.name.startswith((".", "_")) and (f.suffix in TOOL_SUFFIXES or os.access(f, os.X_OK)):
                out[f.stem if f.stem not in out else f"{skill}-{f.stem}"] = f
    return out


def run_command(identifier: str, args: list[str]) -> list[str]:
    """Build the command for one of a layer's tools, adding Nix packages for programs this machine lacks."""
    layer = resolve_layer(identifier)
    if layer is None:
        raise LayerError(f"layer not installed: {identifier}. See `khudi layer list`")
    tools = _tools(Path(layer["path"]), layer["spec"])
    if not tools:
        raise LayerError(f"layer '{layer['slug']}' has skills but no tools to run")
    pick = args[0].removesuffix(".py").removesuffix(".sh") if args else ""
    if pick in tools:
        tool, rest = tools[pick], args[1:]
    elif len(tools) == 1 or len(main := [t for t in tools.values() if t.parent.name == "tools"]) == 1:
        tool, rest = next(iter(tools.values())) if len(tools) == 1 else main[0], args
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


def new_layer(name: str, parent: Path, *, skill: Path | None = None) -> Path:
    """Write a small working layer from the template shipped with the make-layer skill, or put a skill you have into one."""
    slug = _clean_slug(name)
    if slug != name.strip():
        raise LayerError(f"use lowercase letters, digits, and dashes for a layer name, for example '{slug}'")
    dest = parent.expanduser().resolve() / slug
    if dest.exists():
        raise LayerError(f"{dest} already exists")
    if skill:
        from .evals import refuse_dangers

        refuse_dangers(skill)  # copying follows links, and this copy is meant to be shared
    module = re.sub(r"[^a-z0-9]+", "_", slug)
    for src in sorted((data_root() / "core" / "make-layer" / "template").rglob("*")):
        if src.is_file() and "__pycache__" not in src.parts:
            rel = str(src.relative_to(data_root() / "core" / "make-layer" / "template"))
            if skill and rel.split("/")[0] in ("skills", "tools", "tests"):
                continue
            out = dest / rel.removesuffix(".in").replace("NAME", slug).replace("MODULE", module).replace("dot-", ".")
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(src.read_text(encoding="utf-8").replace("{{name}}", slug).replace("{{module}}", module), encoding="utf-8")
    if skill:
        shutil.copytree(skill, dest / "skills" / skill.name, ignore=shutil.ignore_patterns(".git", "__pycache__", ".khudi", "evals"))  # tests may hold the user's own words
        toml = dest / "layer.toml"
        toml.write_text(toml.read_text(encoding="utf-8").replace('python3 = "python3"\n', ""), encoding="utf-8")
        readme = dest / "README.md"  # there is no tool yet, so the README does not promise one
        text = re.sub(r"Or run the tool yourself:\n\n```bash\n.*?```\n\n", "", readme.read_text(encoding="utf-8"), flags=re.S)
        text = re.sub(r"(Copy `skills/)[^`]*(`[^\n]*?folder)[^\n]*", rf"\g<1>{skill.name}/\g<2>.", text)
        readme.write_text(text, encoding="utf-8")
    return dest


def skill_metadata(skill_md: Path) -> dict[str, str]:
    text = skill_md.read_text(encoding="utf-8", errors="replace")
    parts = text.split("---", 2) if text.startswith("---") else []
    if len(parts) < 3:
        return {}
    flat = re.sub(r":\s*[>|]-?\s*\n\s+", ": ", parts[1])
    flat = re.sub(r"\n[ \t]+", " ", flat)
    return {m.group(1): m.group(2).strip().strip("\"'") for m in re.finditer(r"^(\w+):[ \t]*(\S.*)$", flat, re.M)}


_ADDRESS = re.compile(r"\b\d{1,5}[A-Za-z]? (?:[A-Z][\w'-]+ ){1,3}(?:Street|St|Road|Rd|Avenue|Ave|Drive|Dr|Lane|Ln|Place|Pl|Court|Ct|Crescent|Cres|Terrace|Tce|Way|Close)\b")


def files_to_share(layer_dir: Path) -> list[str]:
    """What others would receive: every file git would publish, or every file if this is not a repository yet."""
    rc = subprocess.run(["git", "-C", str(layer_dir), "ls-files", "-co", "--exclude-standard"], capture_output=True, text=True)
    if rc.returncode == 0 and rc.stdout.strip():
        return sorted(rc.stdout.split("\n")[:-1])
    skip = {"__pycache__", ".git", ".venv", "node_modules"}
    return sorted(str(f.relative_to(layer_dir)) for f in layer_dir.rglob("*") if f.is_file() and not skip & set(f.parts))


def check_layer(layer_dir: Path, *, run_tests: bool = True, known_names: list[str] | None = None) -> list[tuple[bool | None, str]]:
    """Check that a stranger could install, trust, and use this layer. Returns [(passed, message)], with None for a note."""
    d = layer_dir.expanduser().resolve()
    if not d.is_dir():
        raise LayerError(f"not a folder: {d}")
    out: list[tuple[bool | None, str]] = []
    known_names = known_names or []

    meta = parse_layer_toml(d)
    has_toml = (d / "layer.toml").is_file() or (d / "pack.toml").is_file()
    out.append((has_toml and bool(meta["description"]), f"layer.toml names and describes the layer ('{meta['name']}')"))
    out.append(((d / "README.md").is_file(), "README.md tells people what it does"))

    skills = [p / "SKILL.md" for p in skills_of(d, "").values()]
    out.append((bool(skills or meta["includes"]), f"{len(skills)} skill(s) found"))
    if meta["includes"]:
        try:
            check_composition(d)
            out.append((True, "includes " + ", ".join(meta["includes"])))
        except LayerError as exc:
            out.append((False, str(exc)))
    for s in skills:
        fm = skill_metadata(s)
        ok = fm.get("name") == s.parent.name and len(fm.get("description", "")) >= 20
        out.append((ok, f"skill '{s.parent.name}' has a matching name and a description that says when to use it"))

    text_files = [f for f in d.rglob("*") if f.is_file() and ".git" not in f.parts and not {".venv", "node_modules"} & set(f.parts) and f.suffix in {".md", ".py", ".sh", ".toml", ".txt", ".csv", ".json", ".html", ".js"}]
    bodies = {f: f.read_text(encoding="utf-8", errors="replace") for f in text_files}
    todo = [str(f.relative_to(d)) for f, t in bodies.items() if "TODO" in t]
    out.append((not todo, "no TODO left" + (f": {', '.join(todo)}" if todo else "")))
    made = [x for x in ("data", "output", "outputs", "results") if (d / x).is_dir() and any((d / x).iterdir())]
    out.append((not made, "holds the method, not your results" + (f": move {', '.join(made)} to the folder `khudi layer data {meta['name']}` prints" if made else "")))
    fixed = [str(f.relative_to(d)) for f, t in bodies.items() if re.search(r"/home/\w|/Users/\w|\.khudi/layers/", t)]
    out.append((not fixed, "no path that exists only on one machine" + (f": {', '.join(fixed)} (use `khudi run`)" if fixed else "")))

    leaks = check_leaks_tree(d)
    for f, t in bodies.items():
        leaks += [f"{f.relative_to(d)}: street address '{m.group(0)}'" for m in _ADDRESS.finditer(t)]
        leaks += [f"{f.relative_to(d)}: '{n}' is one of your contacts" for n in known_names if re.search(rf"\b{re.escape(n)}\b", t)]
    out.append((not leaks, "no passwords, emails, phone numbers, street addresses, or contacts of yours" + "".join(f"\n      {x}" for x in leaks[:8])))
    blanks = [str(f.relative_to(d)) for f, t in bodies.items() if "YOUR-GITHUB-NAME" in t]
    out.append((not blanks, "install line has a real name" + (f": replace YOUR-GITHUB-NAME in {', '.join(blanks)}" if blanks else "")))
    dangers = layer_dangers(d)
    out.append((not dangers, "it stays inside its own folder" + "".join(f"\n      {x}" for x in dangers)))
    clashes = skill_clashes(d, str(d))
    out.append((not clashes, "skill names are free" + (f": {', '.join(f'{k} is taken by {v}' for k, v in clashes.items())}" if clashes else "")))

    from .evals import check_evals

    out += check_evals(d)
    if run_tests:
        if list((d / "tests").glob("test*.py")):
            try:
                rc = subprocess.run(
                    [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
                    cwd=d, stdin=subprocess.DEVNULL, timeout=LAYER_TEST_TIMEOUT, capture_output=True, text=True,
                )
            except subprocess.TimeoutExpired:
                out.append((False, f"layer tests timed out after {LAYER_TEST_TIMEOUT} seconds"))
            else:
                out.append((rc.returncode == 0, "its tests pass" if rc.returncode == 0 else "layer tests failed\n" + rc.stderr.strip()[-600:]))
        elif _tools(d):
            out.append((False, "its tools have tests"))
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
