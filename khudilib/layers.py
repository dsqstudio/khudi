"""Spacemacs-inspired, Nix-empowered Layer Manager for Khudi (stdlib only)."""
from __future__ import annotations

import datetime
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from .config import _parse_simple_toml, data_root, khudi_home


class LayerError(Exception):
    """Raised when a layer operation fails or an argument cannot be resolved."""


def layers_root() -> Path:
    """Return ~/.khudi/layers directory where cloned community layers live."""
    return khudi_home() / "layers"


def layers_manifest_path() -> Path:
    """Return ~/.khudi/layers.json storing registered community and local layers."""
    return khudi_home() / "layers.json"


def _load_manifest() -> list[dict]:
    p = layers_manifest_path()
    if not p.is_file():
        return []
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise LayerError(f"failed reading layers manifest {p}: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("layers"), list):
        raise LayerError(f"invalid layers manifest in {p}: expected object with 'layers' list")
    return [x for x in data["layers"] if isinstance(x, dict)]


def _save_manifest(layers: list[dict]) -> Path:
    p = layers_manifest_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps({"layers": layers}, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, p)
    return p


def parse_pack_toml(layer_dir: Path) -> dict:
    """Parse optional pack.toml ([layer], [requires], [ui]) with sensible defaults."""
    raw: dict = {}
    toml_file = layer_dir / "pack.toml"
    if toml_file.is_file():
        try:
            raw = _parse_simple_toml(toml_file.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise LayerError(f"failed parsing {toml_file}: {exc}") from exc
        if not isinstance(raw, dict):
            raise LayerError(f"invalid pack.toml structure in {toml_file}")
    layer_sec = raw.get("layer") if isinstance(raw.get("layer"), dict) else {}
    req_sec = raw.get("requires") if isinstance(raw.get("requires"), dict) else {}
    ui_sec = raw.get("ui") if isinstance(raw.get("ui"), dict) else {}
    bins = [str(b).strip() for b in (req_sec.get("bins") or ()) if str(b).strip()]
    nix_pkgs = [str(p).strip() for p in (req_sec.get("nix_pkgs") or ()) if str(p).strip()]
    mcp = [str(m).strip() for m in (req_sec.get("mcp") or ()) if str(m).strip()]
    name = str(layer_sec.get("name") or layer_dir.name).strip()
    return {
        "name": name,
        "version": str(layer_sec.get("version") or "0.1.0").strip(),
        "description": str(layer_sec.get("description") or "").strip(),
        "requires": {"bins": bins, "nix_pkgs": nix_pkgs, "mcp": mcp},
        "ui": {
            "title": str(ui_sec.get("title") or name).strip(),
            "badge": str(ui_sec.get("badge") or "Layer").strip(),
            "description": str(ui_sec.get("description") or layer_sec.get("description") or f"{name} layer view.").strip(),
        },
    }


def suggest_install_command(bin_name: str, nix_pkg: str | None = None) -> tuple[str, list[str] | None]:
    """Suggest the cleanest reproducible install command (Nix first, then system package manager)."""
    pkg = (nix_pkg or bin_name).strip()
    if shutil.which("nix"):
        return f"nix profile install nixpkgs#{pkg}", ["nix", "profile", "install", f"nixpkgs#{pkg}"]
    if sys.platform == "darwin" and shutil.which("brew"):
        return f"brew install {bin_name}", ["brew", "install", bin_name]
    if shutil.which("apt-get"):
        return f"sudo apt-get install -y {bin_name}", ["sudo", "apt-get", "install", "-y", bin_name]
    if shutil.which("brew"):
        return f"brew install {bin_name}", ["brew", "install", bin_name]
    return (
        f"Install '{bin_name}' on your PATH, or install Nix (https://nixos.org/download) "
        f"and run: nix profile install nixpkgs#{pkg}",
        None,
    )


def check_layer_deps(layer_dir: Path) -> dict:
    """Check declared [requires].bins against PATH without installing anything silently."""
    meta = parse_pack_toml(layer_dir)
    bins = meta["requires"]["bins"]
    nix_pkgs = meta["requires"]["nix_pkgs"]
    ok: list[str] = []
    missing: list[dict] = []
    for idx, b in enumerate(bins):
        npkg = nix_pkgs[idx] if idx < len(nix_pkgs) else b
        if shutil.which(b):
            ok.append(b)
        else:
            hint, cmd = suggest_install_command(b, npkg)
            missing.append({"bin": b, "nix_pkg": npkg, "hint": hint, "cmd": cmd})
    return {"ok": ok, "missing": missing, "mcp": meta["requires"]["mcp"]}


def layer_skill_root(layer_dir: Path) -> Path:
    """Return <layer>/skills when present, else <layer> directly."""
    sub = layer_dir / "skills"
    return sub if sub.is_dir() else layer_dir


def layer_skill_dirs() -> list[Path]:
    """Return skill root folders for all installed layers in registration order."""
    out: list[Path] = []
    for entry in _load_manifest():
        lp = Path(str(entry.get("path") or "")).expanduser()
        if lp.is_dir():
            sroot = layer_skill_root(lp)
            if sroot.is_dir():
                out.append(sroot.resolve())
    return out


def layer_tool_dirs() -> list[Path]:
    """Return <layer>/tools directories for installed layers so khudi hydrate indexes them."""
    out: list[Path] = []
    for entry in _load_manifest():
        lp = Path(str(entry.get("path") or "")).expanduser()
        tdir = lp / "tools"
        if tdir.is_dir():
            out.append(tdir.resolve())
    return out


def _clean_slug(raw: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9._-]+", "-", raw.strip().rstrip("/").removesuffix(".git")).strip("-").lower()
    return slug or "layer"


def list_installed_layers() -> list[dict]:
    """Return metadata, skills, Hub UI info, and binary checks for all registered layers."""
    out: list[dict] = []
    for entry in _load_manifest():
        lp = Path(str(entry.get("path") or "")).expanduser()
        exists = lp.is_dir()
        meta = parse_pack_toml(lp) if exists else {"name": entry.get("name", ""), "version": "?", "description": "", "requires": {"bins": [], "nix_pkgs": [], "mcp": []}, "ui": {"title": entry.get("slug", "layer"), "badge": "Layer", "description": ""}}
        sroot = layer_skill_root(lp) if exists else lp
        skills = sorted(p.parent.name for p in sroot.glob("*/SKILL.md")) if exists and sroot.is_dir() else []
        ui_dir = (lp / "ui") if exists and (lp / "ui" / "index.html").is_file() else None
        tools_dir = (lp / "tools") if exists and (lp / "tools").is_dir() else None
        deps = check_layer_deps(lp) if exists else {"ok": [], "missing": [], "mcp": []}
        out.append(
            {
                **entry,
                "exists": exists,
                "name": meta["name"] or entry.get("slug", ""),
                "version": meta["version"],
                "description": meta["description"],
                "skills": skills,
                "ui": meta["ui"],
                "ui_dir": ui_dir,
                "tools_dir": tools_dir,
                "deps": deps,
            }
        )
    return out


def resolve_layer(identifier: str) -> dict | None:
    """Resolve an installed layer symmetrically by full spec (owner/repo), slug, name, or path."""
    needle = identifier.strip().rstrip("/").removesuffix(".git").lower()
    raw_norm = identifier.strip().rstrip("/")
    expanded = str(Path(raw_norm).expanduser().resolve()) if Path(raw_norm).expanduser().exists() else ""
    for layer in list_installed_layers():
        candidates = {
            str(layer.get("spec") or "").strip().rstrip("/").removesuffix(".git").lower(),
            str(layer.get("slug") or "").strip().lower(),
            str(layer.get("name") or "").strip().lower(),
            Path(str(layer.get("path") or "")).name.lower(),
        }
        if needle in candidates or (expanded and expanded == str(layer.get("path") or "")):
            return layer
    return None


def _expand_source(spec: str) -> tuple[str, str, str, str]:
    """Return (kind, normalized_spec, git_url, slug) from local path, owner/repo, or URL."""
    cand = Path(spec).expanduser()
    if cand.exists():
        if not cand.is_dir():
            raise LayerError(f"local layer path is not a directory: {cand}")
        resolved = cand.resolve()
        meta = parse_pack_toml(resolved)
        slug = _clean_slug(meta["name"] or resolved.name)
        return "local", str(resolved), "", slug

    s = spec.strip()
    if re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", s) and not s.startswith((".", "/")):
        url = f"https://github.com/{s}.git"
        slug = _clean_slug(s.split("/", 1)[1])
        return "git", s, url, slug

    if s.startswith(("https://", "http://", "ssh://", "git@", "file://")):
        tail = s.rstrip("/").rsplit("/", 1)[-1]
        slug = _clean_slug(tail)
        return "git", s, s, slug

    raise LayerError(f"unrecognised layer source '{spec}' (use owner/repo, git URL, or existing local directory)")


def _git_out(dest: Path, *args: str) -> str:
    rc = subprocess.run(["git", "-C", str(dest), *args], capture_output=True, text=True)
    return rc.stdout.strip() if rc.returncode == 0 else ""


def _free_slug(slug: str, url: str) -> str:
    """Keep two repositories that share a name apart: the second becomes `owner-name`."""
    owner = re.split(r"[/:]", url.rstrip("/").removesuffix(".git"))[-2]
    for cand in (slug, _clean_slug(f"{owner}-{slug}")):
        dest = layers_root() / cand
        taken = next((x for x in _load_manifest() if x.get("slug") == cand), None)
        origin = _git_out(dest, "remote", "get-url", "origin") if (dest / ".git").exists() else ""
        if (taken is None or taken.get("url") == url) and origin in ("", url):
            return cand
    raise LayerError(f"another layer already uses the name '{slug}': remove it first with `khudi layer remove {slug}`")


def skill_clashes(layer_dir: Path, slug: str) -> dict[str, str]:
    """Return {skill: current owner} for skills this layer would replace in the core or another layer."""
    sroot = layer_skill_root(layer_dir)
    mine = {p.parent.name for p in sroot.glob("*/SKILL.md")} if sroot.is_dir() else set()
    out = {p.parent.name: "Khudi core" for pack in ("agent", "packs") for p in (data_root() / pack).glob("*/SKILL.md")}
    for entry in _load_manifest():
        if entry.get("slug") != slug:
            other = layer_skill_root(Path(str(entry.get("path") or "")))
            out.update({p.parent.name: f"layer '{entry.get('slug')}'" for p in other.glob("*/SKILL.md")})
    return {name: out[name] for name in sorted(mine & set(out))}


def _clash_text(clashes: dict[str, str]) -> str:
    return ", ".join(f"{name} (from {owner})" for name, owner in clashes.items())


def add_layer(spec: str, brain_dir: Path | None = None, *, allow_override: bool = False) -> dict:
    """Install a layer from owner/repo, git URL, or local directory and seed missing stubs."""
    kind, norm_spec, url, slug = _expand_source(spec)
    if kind == "git":
        slug = _free_slug(slug, url)
    if kind == "local":
        dest = Path(norm_spec)
    else:
        dest = layers_root() / slug
        dest.parent.mkdir(parents=True, exist_ok=True)
        if (dest / ".git").exists():
            rc = subprocess.run(["git", "-C", str(dest), "pull", "--ff-only"], capture_output=True, text=True)
            if rc.returncode != 0:
                raise LayerError(f"failed updating existing layer clone at {dest}: {(rc.stderr or rc.stdout).strip()}")
        else:
            if dest.exists():
                stamp = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
                backup_dest = dest.with_name(f"{dest.name}.bak-{stamp}")
                idx = 1
                while backup_dest.exists():
                    backup_dest = dest.with_name(f"{dest.name}.bak-{stamp}-{idx}")
                    idx += 1
                shutil.move(str(dest), str(backup_dest))
            rc = subprocess.run(["git", "clone", "--depth", "1", url, str(dest)], capture_output=True, text=True)
            if rc.returncode != 0:
                raise LayerError(f"git clone failed for {url}: {(rc.stderr or rc.stdout).strip()}")

    clashes = skill_clashes(dest, slug)
    if clashes and not allow_override:
        if kind == "git" and not any(x.get("slug") == slug for x in _load_manifest()):
            shutil.rmtree(dest)
        raise LayerError(
            f"layer '{slug}' would replace skills you already have: {_clash_text(clashes)}. "
            "Read its version first, then add it with --override if you want the replacement"
        )

    meta = parse_pack_toml(dest)
    stubs_created: list[str] = []
    if brain_dir is not None and (dest / "stubs").is_dir():
        brain_dir.mkdir(parents=True, exist_ok=True)
        for src in sorted((dest / "stubs").glob("*")):
            if not src.is_file():
                continue
            dst = brain_dir / src.name
            if not dst.exists():
                shutil.copy2(src, dst)
                stubs_created.append(src.name)

    manifest = _load_manifest()
    entry = {
        "slug": slug,
        "spec": norm_spec,
        "kind": kind,
        "url": url,
        "path": str(dest.resolve()),
        "name": meta["name"],
        "overrides": sorted(clashes),
    }
    updated = [x for x in manifest if x.get("slug") != slug]
    updated.append(entry)
    _save_manifest(updated)

    sroot = layer_skill_root(dest)
    skills = sorted(p.parent.name for p in sroot.glob("*/SKILL.md")) if sroot.is_dir() else []
    deps = check_layer_deps(dest)
    return {
        **entry,
        "version": meta["version"],
        "skills": skills,
        "stubs_created": stubs_created,
        "has_ui": (dest / "ui" / "index.html").is_file(),
        "deps": deps,
    }


def update_layers(identifier: str | None = None) -> list[dict]:
    """Pull upstream updates for one or all git-backed layers without touching brain/."""
    targets = [resolve_layer(identifier)] if identifier else list_installed_layers()
    if identifier and targets == [None]:
        raise LayerError(f"layer not installed: {identifier}")
    results: list[dict] = []
    for layer in targets:
        assert layer is not None
        lp = Path(layer["path"])
        if layer.get("kind") != "git" or not (lp / ".git").exists():
            results.append({"slug": layer["slug"], "status": "local (manage directory directly)"})
            continue
        before = _git_out(lp, "rev-parse", "HEAD")
        rc = subprocess.run(["git", "-C", str(lp), "pull", "--ff-only"], capture_output=True, text=True)
        approved = set(layer.get("overrides") or ())
        new = {k: v for k, v in skill_clashes(lp, str(layer["slug"])).items() if k not in approved}
        if rc.returncode == 0 and new and _git_out(lp, "rev-parse", "HEAD") != before:
            _git_out(lp, "reset", "--keep", before)
            results.append(
                {
                    "slug": layer["slug"],
                    "status": f"update refused, kept your version: it would now replace {_clash_text(new)}. "
                    f"To accept: khudi layer add {layer['spec']} --override",
                }
            )
        elif rc.returncode != 0:
            results.append({"slug": layer["slug"], "status": f"error: {(rc.stderr or rc.stdout).strip()}"})
        else:
            msg = (rc.stdout or "").strip().splitlines()[-1] if rc.stdout.strip() else "up to date"
            results.append({"slug": layer["slug"], "status": msg})
    return results


def remove_layer(identifier: str) -> tuple[dict, list[str]]:
    """Symmetrically unregister a layer and clean its cloned folder if git-managed."""
    layer = resolve_layer(identifier)
    if layer is None:
        raise LayerError(f"layer not installed: {identifier}")
    lp = Path(str(layer.get("path") or ""))
    skills = list(layer.get("skills") or ())
    manifest = [x for x in _load_manifest() if x.get("slug") != layer.get("slug")]
    _save_manifest(manifest)

    root_res = layers_root().resolve()
    if layer.get("kind") == "git" and lp.is_dir():
        try:
            lp.resolve().relative_to(root_res)
        except ValueError:
            pass
        else:
            shutil.rmtree(lp)
    return layer, skills


def install_layer_deps(identifier: str, *, dry_run: bool = False) -> list[dict]:
    """Explicitly run missing dependency installs declared by pack.toml (user-confirmed only)."""
    layer = resolve_layer(identifier)
    if layer is None:
        raise LayerError(f"layer not installed: {identifier}")
    lp = Path(layer["path"])
    deps = check_layer_deps(lp)
    outcomes: list[dict] = []
    for item in deps["missing"]:
        cmd = item["cmd"]
        if not cmd:
            outcomes.append({"bin": item["bin"], "status": "manual", "detail": item["hint"]})
            continue
        if dry_run:
            outcomes.append({"bin": item["bin"], "status": "planned", "detail": item["hint"]})
            continue
        rc = subprocess.run(cmd, capture_output=True, text=True)
        if rc.returncode == 0:
            outcomes.append({"bin": item["bin"], "status": "installed", "detail": item["hint"]})
        else:
            outcomes.append({"bin": item["bin"], "status": "failed", "detail": (rc.stderr or rc.stdout).strip()})
    return outcomes
