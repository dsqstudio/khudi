#!/usr/bin/env python3
"""Generate and verify plugin/ marketplace bundle and optional temporary wheel data."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from khudilib import __version__  # noqa: E402
from khudilib.harnesses import collect_skill_folders, render_always_on_rule  # noqa: E402


def sync_plugin_dir() -> Path:
    pdir = REPO_ROOT / "plugin"
    skills_dst = pdir / "skills"
    assets_dst = pdir / "assets"
    rules_dst = pdir / "rules"

    if skills_dst.exists():
        shutil.rmtree(skills_dst)
    if assets_dst.exists():
        shutil.rmtree(assets_dst)
    skills_dst.mkdir(parents=True, exist_ok=True)
    assets_dst.mkdir(parents=True, exist_ok=True)
    rules_dst.mkdir(parents=True, exist_ok=True)

    skill_dirs: list[str] = []
    for _, src_dir in collect_skill_folders(["agent", "packs"]):
        shutil.copytree(src_dir, skills_dst / src_dir.name)
        skill_dirs.append(f"./plugin/skills/{src_dir.name}")

    for manifest_rel in (
        Path(".grok-plugin/plugin.json"),
        Path(".claude-plugin/plugin.json"),
        Path(".cursor-plugin/plugin.json"),
    ):
        mp = REPO_ROOT / manifest_rel
        if mp.is_file():
            data = json.loads(mp.read_text(encoding="utf-8"))
            data["version"] = __version__
            data["skills"] = skill_dirs
            if manifest_rel == Path(".cursor-plugin/plugin.json"):
                data["logo"] = "./assets/khudi-icon.png"
            mp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    mkt = REPO_ROOT / ".claude-plugin" / "marketplace.json"
    if mkt.is_file():
        mdata = json.loads(mkt.read_text(encoding="utf-8"))
        for p in mdata.get("plugins", []):
            p["version"] = __version__
        mkt.write_text(json.dumps(mdata, indent=2) + "\n", encoding="utf-8")

    shutil.copy2(REPO_ROOT / "assets" / "khudi-icon.png", assets_dst / "khudi-icon.png")

    manifest = {
        "name": "khudi",
        "displayName": "Khudi: Self-Aligning AI Memory & Portable Layers",
        "version": __version__,
        "description": (
            "Two-Voice local memory (Core Principles (L0), Topic Playbooks (L1), Case Law (L2)), SQLite FTS5 hydration, "
            "Dreaming self-reflection, Social Codex graph, Consensus research, "
            "portable layers, and weekly backup nudges across AI apps."
        ),
        "logo": "assets/khudi-icon.png",
        "author": {"name": "dsq.studio", "url": "https://dsq.studio"},
        "homepage": "https://dsqstudio.github.io/khudi/",
        "repository": "https://github.com/dsqstudio/khudi",
        "suggestedPrompts": [
            "Set up Khudi, ask permission to scan past transcripts, and walk me through onboarding",
            "Check my Khudi wisdoms and run a peer-reviewed Consensus research check on this claim",
            "Initialise my Social Codex and build a 60-second pre-room brief for my next meetup",
        ],
    }
    (pdir / "plugin.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    mcp_cfg = {
        "mcpServers": {
            "khudi": {
                "command": "uvx",
                "args": ["khudi", "mcp"],
            }
        }
    }
    (pdir / "mcp_config.json").write_text(json.dumps(mcp_cfg, indent=2) + "\n", encoding="utf-8")

    rules_dst_file = rules_dst / "AGENTS.md"
    rules_dst_file.write_text(
        render_always_on_rule(Path("khudi"), cursor_frontmatter=False),
        encoding="utf-8",
    )

    plugin_readme = (
        "# Khudi Plugin Bundle\n\n"
        "Self-aligning, self-improving AI memory and portable skills by dsq.studio (MPL-2.0).\n\n"
        "- **Install on Claude Code 2.1.275+:** `/plugin install khudi --marketplace dsqstudio/khudi`\n"
        "- **MCP Server:** runs locally via `uvx khudi mcp` (15 tools across Memory, Open Loops, Dreaming, Social Codex, Doctor, and Layers, plus MCP Resources and Prompts).\n"
        "- **Storage:** plain Markdown and local SQLite in `~/.khudi/`.\n"
        "- **Docs:** https://dsqstudio.github.io/khudi/\n"
    )
    (pdir / "README.md").write_text(plugin_readme, encoding="utf-8")
    return pdir


def sync_wheel_data(*, clean: bool = False) -> Path:
    bundle = REPO_ROOT / "khudilib" / "_bundle"
    if bundle.exists():
        shutil.rmtree(bundle)
    if clean:
        return bundle
    bundle.mkdir(parents=True, exist_ok=True)
    for folder in ("agent", "packs", "stubs"):
        shutil.copytree(REPO_ROOT / folder, bundle / folder)
    return bundle


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Sync Khudi marketplace plugin/ bundle and optional PyPI wheel data")
    ap.add_argument("--wheel-data", action="store_true", help="Also copy agent/, packs/, and stubs/ into khudilib/_bundle/")
    ap.add_argument("--clean-wheel-data", action="store_true", help="Remove temporary khudilib/_bundle/")
    args = ap.parse_args(argv)

    if args.clean_wheel_data:
        b = sync_wheel_data(clean=True)
        print(f"cleaned temporary wheel bundle -> {b}")
        return 0

    pdir = sync_plugin_dir()
    print(f"synced plugin bundle -> {pdir}")
    if args.wheel_data:
        b = sync_wheel_data(clean=False)
        print(f"synced temporary wheel bundle -> {b}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
