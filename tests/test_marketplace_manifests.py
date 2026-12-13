"""Tests for Tier-1 marketplace manifests, MCP annotations, plugin/ bundle sync, and --focus modes."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from khudilib import __version__  # noqa: E402
from khudilib.harnesses import collect_skill_folders  # noqa: E402
from khudilib.mcp import TOOLS  # noqa: E402


class TestMarketplaceAndFocus(unittest.TestCase):
    def test_mcp_tool_annotations_present(self) -> None:
        self.assertEqual([t["name"] for t in TOOLS], ["khudi_hydrate", "khudi_append", "khudi_lint"])
        for t in TOOLS:
            ann = t.get("annotations") or {}
            for key in ("title", "readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint"):
                self.assertIn(key, ann, msg=f"{t['name']} missing annotation {key}")
        self.assertTrue(TOOLS[0]["annotations"]["readOnlyHint"])
        self.assertFalse(TOOLS[1]["annotations"]["readOnlyHint"])
        self.assertTrue(TOOLS[2]["annotations"]["readOnlyHint"])

    def test_marketplace_manifests_valid_and_synced(self) -> None:
        manifest_paths = [
            REPO_ROOT / ".mcp.json",
            REPO_ROOT / "server.json",
            REPO_ROOT / "plugin" / "plugin.json",
            REPO_ROOT / "plugin" / "mcp_config.json",
            REPO_ROOT / ".claude-plugin" / "plugin.json",
            REPO_ROOT / ".claude-plugin" / "marketplace.json",
            REPO_ROOT / ".cursor-plugin" / "plugin.json",
            REPO_ROOT / ".grok-plugin" / "plugin.json",
        ]
        parsed: dict[str, dict] = {}
        for p in manifest_paths:
            self.assertTrue(p.is_file(), msg=f"Missing manifest {p}")
            parsed[str(p.relative_to(REPO_ROOT))] = json.loads(p.read_text(encoding="utf-8"))

        srv = parsed["server.json"]
        self.assertEqual(srv["name"], "io.github.dsqstudio/khudi")
        self.assertEqual(srv["version"], __version__)
        self.assertIn("<!-- mcp-name: io.github.dsqstudio/khudi -->", (REPO_ROOT / "README.md").read_text(encoding="utf-8"))

        antigravity_allowed = {
            "name",
            "description",
            "logo",
            "suggestedPrompts",
            "displayName",
            "version",
            "author",
            "homepage",
            "repository",
            "disabled",
        }
        agy_m = parsed["plugin/plugin.json"]
        self.assertEqual(agy_m["name"], "khudi")
        self.assertTrue(set(agy_m.keys()).issubset(antigravity_allowed))
        self.assertEqual(len(agy_m["suggestedPrompts"]), 3)
        self.assertTrue((REPO_ROOT / "plugin" / agy_m["logo"]).is_file())
        self.assertTrue((REPO_ROOT / "plugin" / "rules" / "AGENTS.md").is_file())

        # Every skill in plugin/skills/<name>/SKILL.md matches agent/ + packs/ byte-for-byte
        src_skills = {src.name: src for _, src in collect_skill_folders(["agent", "packs"])}
        bundle_skills = sorted((REPO_ROOT / "plugin" / "skills").glob("*/SKILL.md"))
        self.assertEqual({p.parent.name for p in bundle_skills}, set(src_skills.keys()))
        for bmd in bundle_skills:
            orig = src_skills[bmd.parent.name] / "SKILL.md"
            self.assertEqual(bmd.read_bytes(), orig.read_bytes(), msg=f"Drift in {bmd}")
        self.assertEqual(len(parsed[".grok-plugin/plugin.json"]["skills"]), len(src_skills))
        self.assertEqual(parsed[".claude-plugin/plugin.json"]["version"], __version__)

    def test_focus_modes_toggle_layers_and_remove_stale_links(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-focus-") as tmp:
            home = Path(tmp)
            env = {
                **os.environ,
                "HOME": str(home),
                "KHUDI_HOME": str(home / ".khudi"),
                "XDG_DATA_HOME": str(home / ".local/share"),
                "KHUDI_NO_UPDATE_CHECK": "1",
            }
            (home / ".claude").mkdir()
            # Init with work focus: groceries-and-meals + smart-shopper must NOT be synced
            r1 = subprocess.run(
                [str(REPO_ROOT / "khudi"), "init", "--focus", "work"],
                capture_output=True,
                text=True,
                env=env,
                check=True,
                timeout=20,
            )
            self.assertIn("focus: work", r1.stdout)
            skills_dir = home / ".claude" / "skills"
            self.assertFalse((skills_dir / "khudi-groceries-and-meals").exists())
            self.assertFalse((skills_dir / "khudi-smart-shopper").exists())
            self.assertTrue((skills_dir / "khudi-codex").exists())
            self.assertTrue((skills_dir / "khudi-consensus-research").exists())

            # Switch to personal focus: groceries returns, bench-collaboration removed
            subprocess.run(
                [str(REPO_ROOT / "khudi"), "sync", "--focus", "personal"],
                capture_output=True,
                text=True,
                env=env,
                check=True,
                timeout=20,
            )
            self.assertTrue((skills_dir / "khudi-groceries-and-meals").exists())
            self.assertFalse((skills_dir / "khudi-bench-collaboration").exists())

            # Switch back to both: all skills present
            subprocess.run(
                [str(REPO_ROOT / "khudi"), "sync", "--focus", "both"],
                capture_output=True,
                text=True,
                env=env,
                check=True,
                timeout=20,
            )
            self.assertTrue((skills_dir / "khudi-bench-collaboration").exists())
            self.assertTrue((skills_dir / "khudi-smart-shopper").exists())


if __name__ == "__main__":
    unittest.main()
