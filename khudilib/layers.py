"""Layers: folders of skills plus the tools they need. Bundled ones ship with Khudi, the rest come from git or disk.

khudi.toml lists what the user wants; khudi.lock records what was installed and at which commit.
"""
from __future__ import annotations

import datetime
import json
import os
import re
import shutil
import subprocess
import tempfile
import sys
from pathlib import Path

from .config import _parse_simple_toml, data_root, enabled_layers, full_spec, khudi_home, layer_lines, short_path, split_choice, update_config
from .names import BUNDLED_LAYERS


class LayerError(Exception):
    """A layer could not be read, installed, or updated. The message is written for the user."""


def layers_root() -> Path:
    """Folder where git layers are cloned."""
    return khudi_home() / "layers"


def lock_path() -> Path:
    return khudi_home() / "khudi.lock"


def _load_manifest() -> list[dict]:
    """Installed community and local layers from khudi.lock (or layers.json, from before 0.7)."""
    p = lock_path() if lock_path().is_file() else khudi_home() / "layers.json"
    if not p.is_file():
        return []
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise LayerError(f"cannot read {p}: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("layers"), list):
        raise LayerError(f"cannot read {p}: expected an object with a 'layers' list")
    entries = [x for x in data["layers"] if isinstance(x, dict)]
    # A copied lock may still point at a mounted home on another computer.
    # Keep the shared checkout name, including for a collection of layers.
    for entry in entries:
        if entry.get("kind") == "git":
            old = _checkout(entry)
            suffix = Path(entry["path"]).relative_to(old)
            if old.name in ("", "..") or ".." in suffix.parts:
                raise LayerError(f"invalid checkout path in {p}")
            entry["path"] = str(layers_root() / old.name / suffix)
    return entries


def _save_manifest(entries: list[dict]) -> Path:
    p = lock_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name("khudi.lock.tmp")
    tmp.write_text(json.dumps({"layers": entries}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, p)
    return p


def _set_enabled(spec: str, on: bool) -> None:
    now = [x for x in layer_lines() if full_spec(x) != spec]
    update_config("khudi", layers=[*now, short_path(spec) if spec.startswith("/") else spec] if on else now)


def bundled_dir(name: str) -> Path:
    return data_root() / "layers" / name


def layer_on(name: str) -> bool:
    """A bundled layer may be selected directly or included by a recipe."""
    return any(e["kind"] == "bundled" and e["spec"] == name for e in _active_entries())


def parse_layer_toml(layer_dir: Path, default_name: str = "") -> dict:
    """Read layer.toml (or the older pack.toml), filling sensible defaults."""
    raw: dict = {}
    toml_file = next((f for f in (layer_dir / "layer.toml", layer_dir / "pack.toml") if f.is_file()), None)
    if toml_file:
        try:
            raw = _parse_simple_toml(toml_file.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise LayerError(f"cannot read {toml_file}: {exc}") from exc

    def section(parent: dict, key: str) -> dict:
        return parent[key] if isinstance(parent.get(key), dict) else {}

    layer, req, ui = section(raw, "layer"), section(raw, "requires"), section(raw, "ui")
    bins = req.get("bins")
    if isinstance(bins, dict):  # [requires.bins] rg = "ripgrep"
        programs = {str(k): str(v) for k, v in bins.items()}
    elif not isinstance(bins or [], list) or not isinstance(req.get("nix_pkgs") or [], list):
        raise LayerError(f"{layer_dir}: expected a list or table of programs")
    else:  # older paired lists
        pkgs = [str(p).strip() for p in req.get("nix_pkgs") or ()]
        names = [str(b).strip() for b in bins or () if str(b).strip()]
        programs = {b: (pkgs[i] if i < len(pkgs) and pkgs[i] else b) for i, b in enumerate(names)}
    if any(not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.+-]*", part) for pair in programs.items() for part in pair):
        raise LayerError(f"{layer_dir}: expected program and package names, without options or paths")
    if "mcp" in raw:
        raise LayerError(f"{layer_dir}: MCP belongs in your private mcp.toml. Mention optional tools in the skill.")
    name = str(layer.get("name") or default_name or layer_dir.name).strip()
    includes = layer.get("includes", [])
    if not isinstance(includes, list) or not all(isinstance(i, str) and i for i in includes):
        raise LayerError(f"{layer_dir}: includes must be a list of layer names")
    about = str(layer.get("description") or "").strip()
    return {
        "name": name,
        "includes": includes,
        "version": str(layer.get("version") or "0.1.0").strip(),
        "description": about,
        "bins": programs,
        "ui": {
            "title": str(ui.get("title") or name).strip(),
            "badge": str(ui.get("badge") or "Layer").strip(),
            "description": str(ui.get("description") or about or f"{name} layer").strip(),
        },
    }


def suggest_install_command(bin_name: str, nix_pkg: str | None = None) -> tuple[str, list[str] | None]:
    """Return (hint, command) for installing a missing program, Nix first."""
    pkg = (nix_pkg or bin_name).strip()
    if shutil.which("nix"):
        return f"nix profile install nixpkgs#{pkg}", ["nix", "profile", "install", f"nixpkgs#{pkg}"]
    if sys.platform != "darwin" and shutil.which("apt-get"):
        return f"sudo apt-get install -y {bin_name}", ["sudo", "apt-get", "install", "-y", bin_name]
    if shutil.which("brew"):
        return f"brew install {bin_name}", ["brew", "install", bin_name]
    return f"install '{bin_name}', or install Nix (https://nixos.org/download) and Khudi will fetch it when needed", None


def check_layer_deps(programs: dict[str, str]) -> dict:
    """Check a layer's programs against PATH. Installs nothing."""
    ok: list[str] = []
    missing: list[dict] = []
    for name, pkg in programs.items():
        if shutil.which(name):
            ok.append(name)
        else:
            hint, cmd = suggest_install_command(name, pkg)
            missing.append({"bin": name, "nix_pkg": pkg, "hint": hint, "cmd": cmd})
    return {"ok": ok, "missing": missing}


def layer_skill_root(layer_dir: Path) -> Path:
    """Where a layer keeps its skills: skills/, or one of the places other skill collections use, or the folder itself."""
    for place in ("skills", ".agents/skills", ".claude/skills"):
        if (layer_dir / place).is_dir():
            return layer_dir / place
    return layer_dir


def _skills_in(root: Path, *, deep: bool = False) -> dict[str, Path]:
    """{name: folder} for the skills directly in a folder. With deep=True also those that a collection sorts into folders."""
    found: dict[str, Path] = {}
    taken: set[Path] = set()
    for depth in ("*/SKILL.md", "*/*/SKILL.md", "*/*/*/SKILL.md")[: 3 if deep else 1] if root.is_dir() else ():
        for p in sorted(root.glob(depth)):
            folders = p.relative_to(root).parts[:-1]
            if taken & set(p.parents) or "evals" in folders or any(x.startswith((".", "_")) and x not in (".curated", ".experimental", ".system") for x in folders):
                continue  # a skill inside a skill is only a file of it, and _archive is put away on purpose
            taken.add(p.parent)
            if not re.search(r"(?m)^\s+internal:\s*[\"']?(?:true|1)\b", p.read_text(encoding="utf-8", errors="replace").split("\n---", 1)[0]):
                found.setdefault(p.parent.name, p.parent.resolve())
    return found


def layer_skills(layer_dir: Path) -> dict[str, Path]:
    """Every skill a layer holds, also when the whole layer is one skill."""
    root = layer_skill_root(layer_dir)
    found = _skills_in(root, deep=root != layer_dir)
    if not found and (root / "SKILL.md").is_file():
        m = re.search(r"(?m)^name:[ \t]*[\"']?([\w.-]+)", (root / "SKILL.md").read_text(encoding="utf-8", errors="replace"))
        found = {m.group(1) if m else root.resolve().name: root.resolve()}
    return found


def skills_of(layer_dir: Path, spec: str) -> dict[str, Path]:
    """A layer's skills, or only those the user chose from it."""
    only = split_choice(spec)[1]
    return {k: v for k, v in layer_skills(layer_dir).items() if not only or k in only}


def left_out(brain_dir: Path | None = None) -> set[str]:
    """Skills that came along with a layer but were not chosen, so that memory search does not offer them."""
    all_of_them = {s for e in _active_entries() if split_choice(e["spec"])[1] for s in layer_skills(Path(e["path"]))}
    return all_of_them - {name.removeprefix("khudi-") for name, _ in collect_skills(brain_dir)} if all_of_them else set()


def _bundled(name: str) -> dict:
    return dict(slug=name, name=name, spec=name, kind="bundled", url="", path=str(bundled_dir(name)))


def _active_entries() -> list[dict]:
    """Only roots are preferences. Walk the approved edges in the lock, once per layer."""
    lock = {e["spec"]: e for e in _load_manifest()}
    out: dict[str, dict] = {}
    seen = set()

    def visit(spec: str) -> None:
        if spec in seen:
            return
        seen.add(spec)
        entry = _bundled(spec) if spec in BUNDLED_LAYERS else lock.get(spec)
        if entry:
            for child in entry.get("includes", []):
                visit(child)
            out[spec] = entry

    for root in enabled_layers():
        visit(root)
    return list(out.values())


def list_installed_layers() -> list[dict]:
    """Every active layer with its skills, tools, Hub page, and missing programs. One broken layer does not hide the rest."""
    out: list[dict] = []
    for entry in _active_entries():
        lp = Path(entry["path"]).expanduser()
        exists = lp.is_dir()
        meta = {"name": entry.get("name", ""), "version": "?", "description": "", "bins": {}, "ui": {}}
        error = "" if exists else "its folder is missing"
        if exists:
            try:
                meta = parse_layer_toml(lp)
            except LayerError as exc:
                error = str(exc)
        out.append(
            {
                **entry,
                "exists": exists,
                "name": meta["name"] or entry.get("slug", ""),
                "version": meta["version"],
                "description": meta["description"],
                "skills": sorted(skills_of(lp, entry["spec"])) if exists else [],
                "ui": meta["ui"],
                "ui_dir": lp / "ui" if (lp / "ui" / "index.html").is_file() else None,
                "tools_dir": lp / "tools" if (lp / "tools").is_dir() else None,
                "deps": check_layer_deps(meta["bins"]),
                "error": error,
            }
        )
    return out


def layer_tool_dirs() -> list[Path]:
    """The tools/ folder of each active layer."""
    return [Path(e["path"]).resolve() / "tools" for e in _active_entries() if (Path(e["path"]) / "tools").is_dir()]


def skill_roots() -> list[Path]:
    """Folders holding skills, strongest first: the last layer listed, earlier layers, then Khudi's core."""
    layers = [layer_skill_root(Path(e["path"])).resolve() for e in _active_entries() if Path(e["path"]).is_dir()]
    return [*reversed(layers), (data_root() / "core").resolve()]


def collect_skills(brain_dir: Path | None = None, disabled: set[str] | list[str] | tuple[str, ...] = ()) -> list[tuple[str, Path]]:
    """Return [(installed name, folder)].

    Khudi's own and the user's skills install as `khudi-<name>`, and a community skill under its author's name, so a
    layer can never replace one of Khudi's. The user's own version of any skill, in brain/skills, always wins.
    """
    off = {d.removeprefix("khudi-") for d in disabled}
    own: dict[str, Path] = {}
    community: dict[str, Path] = {}
    own.update(_skills_in(data_root() / "core"))
    for e in _active_entries():  # later layers win
        (own if e["kind"] == "bundled" else community).update(skills_of(Path(e["path"]), e["spec"]))
    if brain_dir:
        mine = _skills_in(brain_dir / "skills")
        own.update(mine)
        community = {k: v for k, v in community.items() if k not in mine}
    out = [(f"khudi-{name}", folder) for name, folder in own.items() if name not in off]
    out += [(name, folder) for name, folder in community.items() if name not in off and not name.startswith("khudi-")]
    return sorted(out)


def resolve_layer(identifier: str) -> dict | None:
    """Find an active layer by owner/repo, URL, name, or folder."""
    want = identifier.strip().rstrip("/").removesuffix(".git")
    folder = str(Path(want).expanduser().resolve()) if Path(want).expanduser().is_dir() else ""
    layers = list_installed_layers()
    for layer in layers:
        if want == layer["slug"] or want == layer["spec"]:
            return layer
    matches = []
    for layer in layers:
        names = {str(layer.get(k) or "").rstrip("/").removesuffix(".git").lower() for k in ("spec", "slug", "name", "url")} | {split_choice(layer["spec"])[0].lower()}
        if want.lower() in names or (folder and folder == str(layer.get("path"))):
            matches.append(layer)
    if len(matches) > 1:
        raise LayerError(f"choose a layer: {', '.join(m['slug'] for m in matches)}")
    return matches[0] if matches else None


def _clean_slug(raw: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9._-]+", "-", raw.strip().rstrip("/").removesuffix(".git")).strip("-.").lower()
    return slug or "layer"


def _expand_source(spec: str) -> tuple[str, str, str]:
    """Return (kind, spec as recorded, git URL) for a bundled name, folder, owner/repo, or URL."""
    s = re.sub(r"^(?:https://)?(?:www\.)?github\.com/([\w.-]+/[\w.-]+)/?$", r"\1", spec.strip())
    if s in BUNDLED_LAYERS:
        return "bundled", s, ""
    if s.startswith("http://"):
        raise LayerError(f"{s} is not a safe address, because anyone on the way could change what you get. Use https://")
    if "#" in s and not Path(s).expanduser().exists():
        raise LayerError(f"Khudi follows a repository's main branch, and khudi.lock keeps the exact version. Leave out '#{s.split('#', 1)[1]}'")
    if m := re.fullmatch(r"https://github\.com/([\w.-]+/[\w.-]+)/(?:tree|blob)/[^/]+/(.+?)(?:/SKILL\.md)?/?", s):
        s = f"{m.group(1)}@{m.group(2).split('/')[-1]}"  # a link to one skill, copied from the browser
    base, only = split_choice(s)
    if only:
        kind, base, url = _expand_source(base)
        if kind != "git":
            raise LayerError("you can choose single skills from owner/repo or a web address. For a folder, give the folder of that one skill's layer")
        return kind, f"{base}@{','.join(only)}", url
    if re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", s) and not s.startswith("."):
        return "git", s.removesuffix(".git"), f"https://github.com/{s.removesuffix('.git')}.git"
    if s.startswith(("https://", "http://", "ssh://", "git@", "file://")):
        return "git", s, s
    folder = Path(s).expanduser()
    if folder.is_dir():
        return "local", str(folder.resolve()), ""
    if folder.exists():
        raise LayerError(f"not a folder: {folder}")
    if s.startswith((".", "/", "~")):
        raise LayerError(f"there is no folder {folder}")
    if m := re.fullmatch(r"([\w.-]+/[\w.-]+)/(?:[\w.-]+/)*([\w.-]+)", s.removeprefix("github.com/")):  # owner/repo/skills/pdf
        return _expand_source(f"{m.group(1)}@{m.group(2)}")
    raise LayerError(
        f"no layer called '{spec}'. Bundled layers: {', '.join(BUNDLED_LAYERS)}. "
        "For others, use owner/repo, owner/repo@skill, a web address, or a folder (start it with ./ or ~/)"
    )


def _git(dest: Path, *args: str) -> str:
    rc = subprocess.run(["git", "-C", str(dest), *args], capture_output=True, text=True)
    return rc.stdout.strip() if rc.returncode == 0 else ""


def _clone(url: str, dest: Path, rev: str = "") -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    depth = [] if rev else ["--depth", "1"]
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}  # a name with a typing mistake must not stop to ask for a password
    rc = subprocess.run(["git", "clone", "-q", *depth, "--", url, str(dest)], capture_output=True, text=True, env=env)
    if rc.returncode != 0 and "terminal prompts disabled" in rc.stderr:
        raise LayerError(f"there is no public repository at {url}. Check the spelling. If it is a private one, sign in to git first (for GitHub: gh auth login)")
    if rc.returncode != 0:
        raise LayerError(f"could not fetch {url}: {(rc.stderr or rc.stdout).strip()}")
    if rev and _git(dest, "rev-parse", "HEAD") != rev:
        branch = _git(dest, "symbolic-ref", "--short", "HEAD")
        if subprocess.run(["git", "-C", str(dest), "reset", "-q", "--hard", rev], capture_output=True).returncode != 0:
            shutil.rmtree(dest)
            raise LayerError(f"{url} no longer has commit {rev[:12]} recorded in khudi.lock (branch {branch})")


def _free_slug(name: str, url: str, spec: str, reserved=()) -> str:
    """Pick the install name: the layer's own, or `owner-name` when someone else's layer already has it."""
    parts = [x for x in re.split(r"[/:]", url.removesuffix(".git").rstrip("/")) if x]
    owner = parts[-2] if len(parts) > 1 else "other"
    lock = _load_manifest()
    names = (name, _clean_slug(f"{owner}-{name}"))
    for cand in names[::-1] if name in ("skills", "agent-skills") and url else names:  # says nothing about whose they are
        taken = cand in reserved or cand in BUNDLED_LAYERS or any(x.get("slug") == cand and x.get("spec") != spec for x in lock)
        if not taken:
            return cand
    raise LayerError(f"two other layers already use the name '{name}': remove one first")


STUB_NAMES_TAKEN = {"wisdom.md", "playbooks.md", "log.md", "index.md", "dreams.md", "readme.md", "people.md", "open-loops.md", "week-ahead.md", "import-staging.md"}


def layer_dangers(layer_dir: Path) -> list[str]:
    """Reasons not to install a community layer at all: it reaches outside its folder or poses as Khudi or the user."""
    root = layer_dir.resolve()
    skills = layer_skill_root(root)
    parts = [(skills / s, False) for s in _skills_in(skills)]  # copied into every AI app, so no links at all
    parts += [(at, False) for at in layer_skills(root).values() if at.is_relative_to(skills) and at.parent != skills and at != root]
    parts += [(root / "stubs", False), (root / "tools", True), (root / "ui", True)]
    out: list[str] = ["skills is a link: put the real folder there"] if (root / "skills").is_symlink() else []
    for part, inner_links_ok in parts:
        found = [part] if part.is_symlink() else []
        for folder, dirs, files in os.walk(part):
            found += [f for f in (Path(folder) / n for n in (*dirs, *files)) if f.is_symlink()]
        for f in found:
            if not inner_links_ok:
                out.append(f"{f.relative_to(root)} is a link: put the real file there")
            elif not f.resolve().is_relative_to(root):
                out.append(f"{f.relative_to(root)} is a link to something outside the layer")
    for at, dirs, files in os.walk(root):  # anywhere else, a link may stay inside the layer, but never lead out of it
        dirs[:] = [d for d in dirs if d not in (".git", ".venv", "node_modules")]
        for f in (Path(at) / n for n in (*dirs, *files)):
            line = f"{f.relative_to(root)} is a link to something outside the layer"
            if f.is_symlink() and not f.resolve().is_relative_to(root) and not any(x.startswith(f"{f.relative_to(root)} is a link") for x in out):
                out.append(line)
    out += [f"the skill name '{s}' is reserved: names starting with khudi- are Khudi's own" for s in layer_skills(root) if s.startswith("khudi-")]
    for f in sorted((root / "stubs").glob("*")) if (root / "stubs").is_dir() else []:
        if f.name.lower() in STUB_NAMES_TAKEN or f.name.lower().startswith("inbox-"):
            out.append(f"stubs/{f.name} would pose as one of the user's own memory files")
    return out


def skill_clashes(layer_dir: Path, spec: str) -> dict[str, str]:
    """Return {skill: layer} for names another community layer already uses. Khudi's own never clash: they start with khudi-."""
    owners: dict[str, str] = {}
    for e in _active_entries():
        if split_choice(e["spec"])[0] != split_choice(spec)[0] and e["kind"] != "bundled":
            owners.update({s: f"layer '{e['slug']}'" for s in skills_of(Path(e["path"]), e["spec"])})
    return {s: owners[s] for s in skills_of(layer_dir, spec) if s in owners}


def _clash_text(clashes: dict[str, str]) -> str:
    return ", ".join(f"{name} (from {owner})" for name, owner in clashes.items())


def seed_stubs(layer_dir: Path, brain_dir: Path | None) -> list[str]:
    """Copy a layer's blank starting files into the brain where they do not exist yet."""
    created: list[str] = []
    if brain_dir is not None and (layer_dir / "stubs").is_dir():
        brain_dir.mkdir(parents=True, exist_ok=True)
        for src in sorted((layer_dir / "stubs").glob("*.md")):
            if src.is_file() and not src.is_symlink() and not (brain_dir / src.name).exists():
                shutil.copyfile(src, brain_dir / src.name)
                created.append(src.name)
    return created


def _source(spec: str) -> tuple[str, str, str, str]:
    """A colon after the repository selects one native layer. @ still selects skills."""
    base, sep, member = spec.rpartition(":")
    if sep and ("/" in base or base in (".", "..") or Path(base).is_dir()) and re.fullmatch(r"[a-z][a-z0-9_-]*", member):
        kind, source, url = _expand_source(base)
        if kind == "bundled" or split_choice(source)[1]:
            raise LayerError("choose a layer or individual skills")
        return kind, source, url, member
    return (*_expand_source(spec), "")


def _members(root: Path) -> dict[str, Path]:
    """Never follow a collection link while scanning a repository."""
    folder = root / "layers"
    if folder.is_symlink():
        raise LayerError("layers is a link")
    result = {}
    for path in sorted(folder.iterdir()) if folder.is_dir() else ():
        manifest = path / "layer.toml"
        if path.is_symlink() or manifest.is_symlink():
            raise LayerError(f"linked layer or manifest: {path.name}")
        if manifest.is_file() and re.fullmatch(r"[a-z][a-z0-9_-]*", path.name):
            result[path.name] = path
    return result


def _checked(path: Path, spec: str, default: str = "") -> dict:
    if problems := layer_dangers(path):
        raise LayerError("; ".join(problems))
    meta = parse_layer_toml(path, default)
    skills = layer_skills(path)
    if missing := set(split_choice(spec)[1]) - skills.keys():
        raise LayerError(f"no skill called {', '.join(sorted(missing))} in {spec}. It has: {', '.join(sorted(skills)) or 'none'}")
    if not skills and not meta["includes"]:
        if (path / "HEAD").is_file():
            raise LayerError(f"bare git repository: use file://{path}")
        raise LayerError(f"there are no skills in {spec}. A layer needs skills/<name>/SKILL.md or includes.")
    return meta


def _plan(root: Path, kind: str, source: str, url: str, member: str, before: str, allow_override: bool) -> list[dict]:
    """Validate the whole selection before enabling anything. Manifests cannot fetch new sources."""
    members = _members(root)
    if not member and members and not layer_skills(root) and not (root / "layer.toml").is_file():
        raise LayerError(f"choose a layer with --layer: {', '.join(members)}")
    known = {e["spec"]: e for e in _load_manifest()}
    plan: dict[str, dict] = {}
    visiting: list[str] = []
    owners = {s: e["spec"] for e in _active_entries() if e["kind"] != "bundled" and e["spec"] != before
              for s in skills_of(Path(e["path"]), e["spec"])}

    base = split_choice(source)[0]

    def visit(key: str) -> str:
        spec = base + ":" + key if key else source
        if spec in visiting:
            raise LayerError("layer cycle: " + " -> ".join([*visiting, spec]))
        if spec in plan:
            return spec
        if len(visiting) >= 64:
            raise LayerError("layer includes too deeply nested")
        if key and key not in members:
            raise LayerError(f"no layer called {key}. Available: {', '.join(members) or 'none'}")
        path = members[key] if key else root
        default = key or re.split(r"[/:]", (url or source).removesuffix(".git").rstrip("/"))[-1]
        meta = _checked(path, spec, default)
        visiting.append(spec)
        includes = []
        for dep in meta["includes"]:
            if dep in BUNDLED_LAYERS:
                includes.append(dep)
            elif re.fullmatch(r":[a-z][a-z0-9_-]*", dep) or dep.startswith(base + ":"):
                includes.append(visit(dep.rsplit(":", 1)[1]))
            else:
                raise LayerError(f"unknown include '{dep}': use a bundled name or :sibling")
        visiting.pop()
        old = known.get(spec) or (known.get(before, {}) if key == member else {})
        slug = old.get("slug") or _free_slug(_clean_slug(meta["name"]), url or source, spec, [x["slug"] for x in plan.values()])
        clashes = {}
        for skill in skills_of(path, spec):
            owner = owners.get(skill)
            if owner and owner != spec:
                clashes[skill] = owner
            owners[skill] = spec
        if not allow_override and set(clashes) - set(old.get("overrides", [])):
            raise LayerError(f"layer '{slug}' would replace {_clash_text(clashes)}. Read it first, then add with --override")
        plan[spec] = dict(spec=spec, slug=slug, name=meta["name"], kind=kind, url=url, member=key,
                          path=str(path), includes=includes, overrides=sorted(clashes))
        return spec

    visit(member)
    return list(plan.values())


def check_composition(path: Path) -> None:
    """Use the installer's cycle, safety and name checks on the author's own checkout."""
    if path.parent.name == "layers":
        root, member = path.parent.parent, path.name
    else:
        root, member = path, ""
    _plan(root, "local", str(root), "", member, str(path), False)


def _checkout(entry: dict) -> Path:
    path = Path(entry["path"])
    return path.parent.parent if entry.get("member") else path


def add_layer(spec: str, brain_dir: Path | None = None, *, allow_override: bool = False, rev: str = "") -> dict:
    """A Git source has one checkout, even when several of its layers are enabled."""
    kind, source, url, member = _source(spec)
    spec = source + (":" + member if member else "")
    narrowed = False
    if kind == "bundled":
        entry = _bundled(spec)
    else:
        lock = _load_manifest()
        same = [x for x in lock if x["spec"] == spec or (url and x.get("url") == url)]
        same.sort(key=lambda e: not _checkout(e).is_dir())
        known = next((x for x in same if x.get("member", "") == member), None)
        before = known["spec"] if known else spec
        if before != spec and split_choice(spec)[1] and split_choice(before)[1] and before in enabled_layers():
            source = spec = f"{split_choice(spec)[0]}@{','.join(sorted({*split_choice(spec)[1], *split_choice(before)[1]}))}"
        staged = None
        if kind == "local":
            root = Path(source)
        elif same and _checkout(same[0]).is_dir():
            root = _checkout(same[0])
            if _git(root, "config", "--get", "remote.origin.url") != url:
                raise LayerError(f"{root} is not a copy of {url}: move it away, then try again")
        else:
            layers_root().mkdir(parents=True, exist_ok=True)
            staged = tempfile.TemporaryDirectory(dir=layers_root())
            root = Path(staged.name) / "source"
        try:
            if staged:
                _clone(url, root, rev)
            plan = _plan(root, kind, source, url, member, before, allow_override)
            entry = plan[-1]
            if kind == "git":
                commit = _git(root, "rev-parse", "HEAD")
                if staged:
                    dest = layers_root() / entry["slug"]
                    if dest.exists():
                        if any(_checkout(e) == dest for e in lock):
                            raise LayerError(f"already installed at {dest}")
                        stamp = datetime.datetime.now().strftime("%Y%m%d%H%M%S%f")
                        shutil.move(dest, dest.with_name(f"{dest.name}.bak-{stamp}"))
                    os.replace(root, dest)
                for item in plan:
                    if staged:
                        item["path"] = str(dest / Path(item["path"]).relative_to(root))
                    item["rev"] = commit
        finally:
            if staged:
                staged.cleanup()
        replaced = {before, *(item["spec"] for item in plan)}
        _save_manifest([x for x in lock if x["spec"] not in replaced] + plan)
        if before != spec:
            narrowed = before in enabled_layers() and not split_choice(before)[1]
            _set_enabled(before, False)
    if spec not in enabled_layers():
        _set_enabled(spec, True)
    dest = Path(entry["path"])
    meta = parse_layer_toml(dest)
    created = [name for e in _active_entries() for name in seed_stubs(Path(e["path"]), brain_dir)]
    return {
        **entry, "version": meta["version"], "description": meta["description"],
        "skills": sorted(skills_of(dest, spec)),
        "now_off": sorted(set(layer_skills(dest)) - set(skills_of(dest, spec))) if narrowed else [],
        "stubs_created": created, "has_ui": (dest / "ui" / "index.html").is_file(),
        "deps": check_layer_deps(meta["bins"]),
    }


def peek(spec: str) -> dict[str, str]:
    """What a collection holds, without adding it: {skill: description}."""
    kind, spec, url, member = _source(spec)
    with tempfile.TemporaryDirectory(prefix="khudi-peek-") as tmp:
        folder = bundled_dir(spec) if kind == "bundled" else Path(split_choice(spec)[0])
        if kind == "git":
            folder = Path(tmp) / "layer"
            _clone(url, folder)
        members = _members(folder)
        if member:
            if member not in members:
                raise LayerError(f"no layer called {member}")
            folder = members[member]
        elif members and not layer_skills(folder) and not (folder / "layer.toml").is_file():
            result = {}
            for key, path in members.items():
                meta = parse_layer_toml(path)
                extra = ", ".join(meta["includes"])
                result["--layer " + key] = meta["description"] + (f" (includes {extra})" if extra else "")
            return result
        out = {}
        if includes := parse_layer_toml(folder)["includes"]:
            out["includes"] = ", ".join(includes)
        for name, at in skills_of(folder, spec).items():
            head = (at / "SKILL.md").read_text(encoding="utf-8", errors="replace").split("\n---", 1)[0]
            m = re.search(r"(?ms)^description:[ \t]*[>|]?-?[ \t]*(.+?)(?=^\S|\Z)", head)
            out[name] = "".join(x for x in " ".join((m.group(1) if m else "").split()).strip("\"'") if x.isprintable())
        return out


def restore_layers(brain_dir: Path | None = None) -> list[str]:
    """Make disk match khudi.toml: install what it lists, at the locked commit, and forget what it dropped."""
    notes: list[str] = []
    wanted = enabled_layers()
    lock = {str(x.get("spec")): x for x in _load_manifest()}
    for spec in wanted:
        entry = lock.get(spec)
        if spec in BUNDLED_LAYERS:
            continue
        if entry and entry.get("kind") == "git" and entry.get("rev") and _checkout(entry).is_dir():
            root = _checkout(entry)
            if (_git(root, "config", "--get", "remote.origin.url") != entry["url"]
                    or _git(root, "rev-parse", "HEAD") != entry["rev"]):
                raise LayerError(f"{root} differs from khudi.lock. Check your changes before restoring this layer.")
        if entry is None or not Path(str(entry.get("path"))).is_dir():
            try:
                add_layer(spec, brain_dir, rev=str((entry or {}).get("rev") or ""))
                notes.append(f"installed layer '{spec}' from khudi.toml")
            except LayerError as exc:
                raise LayerError(f"layer '{spec}' is in khudi.toml but not installed: {exc}") from exc
    active = _active_entries()
    for e in active:
        if not Path(e["path"]).is_dir():
            raise LayerError(f"missing layer {e['spec']} at {e['path']}")
        seed_stubs(Path(e["path"]), brain_dir)
    wanted = set(wanted) | {e["spec"] for e in active}
    for spec, entry in {str(x.get("spec")): x for x in _load_manifest()}.items():  # read again: installing may have changed it
        if spec not in wanted:
            kept = _forget(entry)
            notes.append(f"removed layer '{entry.get('slug')}', which khudi.toml no longer lists{'. ' + kept if kept else ''}")
    return notes


def _overlaps(entries: list[dict]) -> set[tuple[str, str, str]]:
    """Every pair sharing an installed skill, in activation order."""
    owners: dict[str, list[str]] = {}
    overlaps = set()
    for entry in entries:
        if entry["kind"] == "bundled":
            continue
        spec = entry["spec"]
        for name in skills_of(Path(entry["path"]), spec):
            prior = owners.setdefault(name, [])
            overlaps.update((name, other, spec) for other in prior)
            prior.append(spec)
    return overlaps


def _remote_head(folder: Path) -> str:
    branch = _git(folder, "symbolic-ref", "--short", "-q", "HEAD")
    ref = _git(folder, "config", "--get", f"branch.{branch}.merge")
    if not branch or not ref.startswith("refs/heads/") or _git(folder, "config", "--get", f"branch.{branch}.remote") != "origin":
        raise LayerError("cannot identify the tracked branch")
    try:
        remote = subprocess.run(["git", "-C", str(folder), "ls-remote", "--exit-code", "origin", ref],
                                capture_output=True, text=True, timeout=15,
                                env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    except subprocess.TimeoutExpired:
        raise LayerError("timed out checking the tracked branch") from None
    for line in remote.stdout.splitlines():
        rev, _, branch = line.partition("\t")
        if not remote.returncode and branch == ref and re.fullmatch("[0-9a-f]{40,64}", rev):
            return rev
    raise LayerError("could not check the tracked branch. Check network access and Git sign-in")


def update_layers(identifier: str | None = None, brain_dir: Path | None = None, *,
                  check: bool = False, approved: dict[str, str] | None = None) -> list[dict]:
    """Pull updates for one or all git layers. An update that would replace another skill is undone."""
    if identifier:
        one = resolve_layer(identifier)
        if one is None:
            raise LayerError(f"layer not installed: {identifier}")
        targets = [one]
    else:
        targets = list_installed_layers()
    results: list[dict] = []
    updated = set()
    for layer in targets:
        lp, slug = _checkout(layer), layer["slug"]
        if layer["kind"] != "git":
            how = "updates with Khudi" if layer["kind"] == "bundled" else "your own folder, nothing to pull"
            results.append({"slug": slug, "status": how})
            continue
        if lp in updated:
            continue
        updated.add(lp)
        lock = _load_manifest()
        group = [e for e in lock if _checkout(e) == lp]
        before = _git(lp, "rev-parse", "HEAD")
        try:
            if not before or any(e.get("rev") and e["rev"] != before for e in group):
                raise LayerError("checkout differs from khudi.lock")
            if _git(lp, "config", "--get", "remote.origin.url") != layer["url"]:
                raise LayerError("remote differs from khudi.lock")

            if check:
                head = _remote_head(lp)
                status = "up to date" if head == before else f"remote changed {before[:8]} → {head[:8]}"
                results.append({"slug": ", ".join(e["slug"] for e in group), "status": status,
                                "checkout": str(lp), "change": head if head != before else ""})
                continue
            if approved is not None and str(lp) not in approved:
                continue

            def git(*args: str) -> None:
                rc = subprocess.run(["git", "-C", str(lp), *args], capture_output=True, text=True,
                                    env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
                if rc.returncode:
                    raise LayerError((rc.stderr or rc.stdout).strip())

            git("fetch", "-q", "origin")
            after = _git(lp, "rev-parse", "@{upstream}")
            if not after or (approved is not None and after != approved[str(lp)]):
                raise LayerError("upstream changed since the preview. Check again")
            if after != before:
                # Check every selected member before moving the live checkout.
                with tempfile.TemporaryDirectory() as tmp:
                    trial = Path(tmp) / "review"
                    git("worktree", "add", "-q", "--detach", str(trial), after)
                    try:
                        # A shared revision can change two independent roots at once.
                        # Compare complete selections, preserving only existing overrides.
                        active = _active_entries()
                        candidates = {}
                        for e in group:
                            kind, source, url, member = _source(e["spec"])
                            plan = _plan(trial, kind, source, url, member, e["spec"], True)
                            candidates[e["spec"]] = plan[-1]
                            if plan[-1]["includes"] != e.get("includes", []):
                                raise LayerError(f"{e['slug']} changed its includes. Review the new selection before switching.")
                        proposed = [candidates.get(e["spec"], e) for e in active]
                        if new := _overlaps(proposed) - _overlaps(active):
                            name, first, second = sorted(new)[0]
                            raise LayerError(f"{second} would replace '{name}' from {first}")
                    finally:
                        git("worktree", "remove", str(trial))
                if _git(lp, "merge-base", before, after) != before:
                    raise LayerError("upstream is not a fast-forward")
                git("merge", "-q", "--ff-only", after)
                if _git(lp, "rev-parse", "HEAD") != after:
                    raise LayerError("checkout did not reach the proposed revision")
        except LayerError as exc:
            results.append({"slug": slug, "failed": True, "status": f"error: update refused, kept your version: {exc}"})
            continue
        for entry in group:
            entry["rev"] = after
        _save_manifest(lock)
        changed = _git(lp, "diff", "--name-only", before, after).splitlines() if after != before else []
        yours = [s for s in (_skills_in(brain_dir / "skills") if brain_dir else {}) if any(s in Path(x).parts for x in changed)]
        results.append({"slug": slug, "updated": after != before, "status": f"updated to {after[:7]}" if after != before else "up to date", "yours": yours})
    return results


def _forget(entry: dict) -> str:
    """Drop a layer from the lock and move its clone aside. Nothing is deleted: it may hold the user's own changes."""
    _save_manifest([x for x in _load_manifest() if x.get("spec") != entry.get("spec")])
    lp = _checkout(entry)
    if any(_checkout(e) == lp for e in _load_manifest()):
        return ""
    if entry.get("kind") != "git" or not lp.is_dir() or lp.resolve().parent != layers_root().resolve():
        return ""  # the user's own folder stays where it is
    kept = khudi_home() / "backups" / "layers" / f"{lp.name}-{datetime.datetime.now():%Y%m%d%H%M%S%f}"
    kept.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(lp), str(kept))
    return f"its files are kept in {kept}"


def remove_layer(identifier: str) -> dict:
    """Turn a layer off. The brain is never touched."""
    layer = resolve_layer(identifier)
    if layer is None:
        raise LayerError(f"layer not installed: {identifier}")
    if layer["spec"] not in enabled_layers():
        raise LayerError(f"{identifier} is included by another layer. Remove the parent first.")
    _set_enabled(layer["spec"], False)
    active = {e["spec"] for e in _active_entries()}
    kept = [_forget(e) for e in _load_manifest() if e["spec"] not in active and e["spec"] not in enabled_layers()]
    return {**layer, "still_on": layer["spec"] in active, "kept": " ".join(filter(None, kept))}


def install_layer_deps(identifier: str, *, dry_run: bool = False) -> list[dict]:
    """Install a layer's missing programs. Call only after the user agrees."""
    layer = resolve_layer(identifier)
    if layer is None:
        raise LayerError(f"layer not installed: {identifier}")
    outcomes: list[dict] = []
    for item in layer["deps"]["missing"]:
        if not item["cmd"] or dry_run:
            outcomes.append({"bin": item["bin"], "status": "planned" if item["cmd"] else "manual", "detail": item["hint"]})
            continue
        rc = subprocess.run(item["cmd"], capture_output=True, text=True)
        good = rc.returncode == 0
        outcomes.append(
            {"bin": item["bin"], "status": "installed" if good else "failed", "detail": item["hint"] if good else (rc.stderr or rc.stdout).strip()}
        )
    return outcomes
