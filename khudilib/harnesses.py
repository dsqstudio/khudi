"""Harness detection and skill projection for Rakazo, Antigravity, Claude Code, Codex, and Cursor."""
from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from .config import REPO_ROOT


@dataclass(frozen=True)
class HarnessSpec:
    id: str
    label: str
    detect_paths: tuple[str, ...]
    skills_dir: str


HARNESSES: tuple[HarnessSpec, ...] = (
    HarnessSpec("rakazo", "Rakazo", ("~/.rakazo", "~/.config/rakazo"), "~/.rakazo/skills"),
    HarnessSpec("antigravity", "Antigravity", ("~/.gemini/antigravity",), "~/.gemini/antigravity/skills"),
    HarnessSpec("claude", "Claude Code", ("~/.claude",), "~/.claude/skills"),
    HarnessSpec("codex", "Codex", ("~/.codex", "~/.agents"), "~/.codex/skills"),
    HarnessSpec("cursor", "Cursor", ("~/.cursor",), "~/.cursor/skills"),
)


def detect_harnesses() -> list[tuple[HarnessSpec, bool, Path]]:
    """Return [(spec, detected, resolved_skills_dir)] for known harnesses."""
    out: list[tuple[HarnessSpec, bool, Path]] = []
    for spec in HARNESSES:
        found = any(Path(p).expanduser().exists() for p in spec.detect_paths)
        # Prefer ~/.config/rakazo/skills if ~/.config/rakazo exists and ~/.rakazo doesn't
        sdir = Path(spec.skills_dir).expanduser()
        if spec.id == "rakazo" and not Path("~/.rakazo").expanduser().exists() and Path("~/.config/rakazo").expanduser().exists():
            sdir = Path("~/.config/rakazo/skills").expanduser()
        out.append((spec, found, sdir))
    return out


def collect_skill_folders(packs: list[str] | None = None) -> list[tuple[str, Path]]:
    """Return [(projected_skill_name, source_dir)] from agent/ and packs/."""
    selected = packs or ["agent", "packs"]
    skills: list[tuple[str, Path]] = []
    for pack in selected:
        root = REPO_ROOT / pack
        if not root.is_dir():
            continue
        for skill_md in sorted(root.glob("*/SKILL.md")):
            sdir = skill_md.parent
            skills.append((f"khudi-{sdir.name}", sdir))
    return skills


def sync_skills_to_harnesses(
    packs: list[str] | None = None,
    *,
    force_all: bool = False,
) -> dict[str, dict]:
    """Project skills via symlinks (with copy fallback) into detected harnesses without touching brain/."""
    skills = collect_skill_folders(packs)
    report: dict[str, dict] = {}
    for spec, detected, skills_dir in detect_harnesses():
        if not detected and not force_all:
            report[spec.id] = {"label": spec.label, "detected": False, "synced": 0, "path": str(skills_dir)}
            continue
        skills_dir.mkdir(parents=True, exist_ok=True)
        count = 0
        mode = "symlink"
        for proj_name, src_dir in skills:
            dst = skills_dir / proj_name
            if dst.is_symlink():
                if dst.resolve() == src_dir.resolve():
                    count += 1
                    continue
                dst.unlink()
            elif dst.exists():
                shutil.rmtree(dst)
            try:
                os.symlink(src_dir, dst, target_is_directory=True)
            except OSError:
                shutil.copytree(src_dir, dst)
                mode = "copy"
            count += 1
        report[spec.id] = {
            "label": spec.label,
            "detected": True,
            "synced": count,
            "mode": mode,
            "path": str(skills_dir),
        }
    return report
