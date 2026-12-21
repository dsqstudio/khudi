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
from khudilib.config import _parse_simple_toml  # noqa: E402
from khudilib.harnesses import render_always_on_rule  # noqa: E402
from khudilib.layers import parse_layer_toml  # noqa: E402
from khudilib.names import BUNDLED_LAYERS, CORE_SKILLS  # noqa: E402


SUMMARY = _parse_simple_toml((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["description"]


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
    for name in CORE_SKILLS:
        shutil.copytree(REPO_ROOT / "core" / name, skills_dst / name, ignore=shutil.ignore_patterns("__pycache__"))
        skill_dirs.append(f"./plugin/skills/{name}")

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
            data["description"] = SUMMARY
            if manifest_rel == Path(".cursor-plugin/plugin.json"):
                data["logo"] = "./assets/khudi-icon.png"
            mp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    mkt = REPO_ROOT / ".claude-plugin" / "marketplace.json"
    mdata = json.loads(mkt.read_text(encoding="utf-8"))
    mdata["metadata"]["description"] = "Khudi brings your memory, skills and MCP connections to your AI apps. By dsq.studio."
    main_plugin = next(p for p in mdata["plugins"] if p["name"] == "khudi")
    main_plugin.update(version=__version__, description=SUMMARY, keywords=["khudi", "memory", "preferences", "layers", "mcp"])
    layers = []
    for name in BUNDLED_LAYERS:
        meta = parse_layer_toml(REPO_ROOT / "layers" / name)
        layers.append(
            {
                "name": f"khudi-{name}",
                "source": f"./layers/{name}",
                "description": f"Optional Khudi layer. {meta['description']}",
                "version": __version__,
                "category": "productivity",
                "homepage": "https://dsqstudio.github.io/khudi/",
                "strict": False,
            }
        )
    mdata["plugins"] = [main_plugin, *layers]
    mkt.write_text(json.dumps(mdata, indent=2) + "\n", encoding="utf-8")

    shutil.copy2(REPO_ROOT / "assets" / "khudi-icon.png", assets_dst / "khudi-icon.png")

    manifest = {
        "name": "khudi",
        "displayName": "Khudi · Your portable AI setup",
        "version": __version__,
        "description": SUMMARY,
        "logo": "assets/khudi-icon.png",
        "author": {"name": "dsq.studio", "url": "https://dsq.studio"},
        "homepage": "https://dsqstudio.github.io/khudi/",
        "repository": "https://github.com/dsqstudio/khudi",
        "suggestedPrompts": [
            "Set up Khudi with me",
            "Remember this: ",
            "What do you know about how I like things done?",
        ],
    }
    (pdir / "plugin.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    mcp_cfg = {
        "mcpServers": {
            "khudi": {
                "command": "uvx",
                "args": [f"khudi@{__version__}", "mcp"],
            }
        }
    }
    (REPO_ROOT / ".mcp.json").write_text(json.dumps(mcp_cfg, indent=2) + "\n", encoding="utf-8")
    (pdir / "mcp_config.json").write_text(json.dumps(mcp_cfg, indent=2) + "\n", encoding="utf-8")

    rules_dst_file = rules_dst / "AGENTS.md"
    rules_dst_file.write_text(
        render_always_on_rule(Path("khudi"), cursor_frontmatter=False),
        encoding="utf-8",
    )

    extra = ", ".join(f"`khudi-{x}`" for x in BUNDLED_LAYERS)
    plugin_readme = (
        f"# Khudi\n\n{SUMMARY}\n\n"
        "Install it in Claude Code: `/plugin install khudi --marketplace dsqstudio/khudi`\n\n"
        f"This plugin includes memory and core skills. Run `khudi init` to connect other apps. Optional layer plugins include {extra}.\n\n"
        "Docs: https://dsqstudio.github.io/khudi/\n"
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
    for folder in ("core", "layers", "stubs"):
        shutil.copytree(REPO_ROOT / folder, bundle / folder, ignore=shutil.ignore_patterns("__pycache__"))
    return bundle


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Sync Khudi marketplace plugin/ bundle and optional PyPI wheel data")
    ap.add_argument("--wheel-data", action="store_true", help="Also copy core/, layers/, and stubs/ into khudilib/_bundle/")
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
