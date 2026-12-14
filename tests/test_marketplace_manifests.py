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
from khudilib.config import _parse_simple_toml  # noqa: E402
from khudilib.harnesses import collect_skill_folders  # noqa: E402
from khudilib.mcp import PROMPTS, RESOURCES, TOOLS  # noqa: E402


class TestMarketplaceAndFocus(unittest.TestCase):
    def test_mcp_tool_annotations_present(self) -> None:
        expected_15 = [
            "khudi_init",
            "khudi_hydrate",
            "khudi_append",
            "khudi_supersede",
            "khudi_lint",
            "khudi_status",
            "khudi_brain_read",
            "khudi_open_loops",
            "khudi_dream",
            "khudi_codex_query",
            "khudi_codex_record",
            "khudi_codex_proof_stage",
            "khudi_codex_privacy",
            "khudi_doctor",
            "khudi_layers",
        ]
        self.assertEqual([t["name"] for t in TOOLS], expected_15)
        self.assertEqual(len(TOOLS), 15)
        self.assertEqual(len(RESOURCES), 6)
        self.assertEqual(len(PROMPTS), 4)

        ro_expected = {
            "khudi_hydrate",
            "khudi_lint",
            "khudi_status",
            "khudi_brain_read",
            "khudi_codex_query",
            "khudi_doctor",
            "khudi_layers",
        }
        for t in TOOLS:
            self.assertTrue(t.get("title"), msg=f"{t['name']} missing top-level title")
            self.assertGreater(len(t.get("description", "")), 80, msg=f"{t['name']} description too short")
            ann = t.get("annotations") or {}
            for key in ("title", "readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint"):
                self.assertIn(key, ann, msg=f"{t['name']} missing annotation {key}")
            self.assertEqual(ann["title"], t["title"])
            self.assertFalse(ann["openWorldHint"], msg=f"{t['name']} must be offline (openWorldHint=False)")
            self.assertEqual(ann["readOnlyHint"], t["name"] in ro_expected, msg=f"{t['name']} readOnlyHint mismatch")
            self.assertEqual(
                ann["destructiveHint"],
                t["name"] == "khudi_codex_privacy",
                msg=f"{t['name']} destructiveHint mismatch",
            )
            schema = t.get("inputSchema") or {}
            self.assertEqual(schema.get("type"), "object")
            self.assertIs(schema.get("additionalProperties"), False, msg=f"{t['name']} must set additionalProperties=False")
            for pname, pspec in (schema.get("properties") or {}).items():
                self.assertTrue(pspec.get("description"), msg=f"{t['name']}.{pname} missing description")

    def test_pyproject_wheel_ui_package_data_globs_and_docker(self) -> None:
        pyproj = _parse_simple_toml((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        pkg_data = pyproj["tool"]["setuptools"]["package-data"]["khudilib"]
        self.assertIn("ui/**/*", pkg_data)
        self.assertIn("_bundle/**/*", pkg_data)

        khudilib_dir = REPO_ROOT / "khudilib"
        matched: set[Path] = set()
        for pattern in pkg_data:
            if pattern.startswith("ui/"):
                matched.update(p.resolve() for p in khudilib_dir.glob(pattern) if p.is_file())
        self.assertIn((khudilib_dir / "ui" / "theme" / "hub-shell.js").resolve(), matched)
        self.assertIn((khudilib_dir / "ui" / "theme" / "themes" / "nocturnal.css").resolve(), matched)

        dockerfile = (REPO_ROOT / "Dockerfile").read_text(encoding="utf-8")
        self.assertIn("KHUDI_NO_UPDATE_CHECK=1", dockerfile)
        self.assertIn("USER khudi", dockerfile)
        self.assertIn("WORKDIR /data", dockerfile)
        self.assertIn('ENTRYPOINT ["khudi", "mcp"]', dockerfile)

        dockerignore = (REPO_ROOT / ".dockerignore").read_text(encoding="utf-8")
        for pat in (".git/", "tests/", "dist/", "__pycache__/", "*.pyc"):
            self.assertIn(pat, dockerignore)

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

        # Every skill in plugin/skills/<name>/SKILL.md matches agent/ + packs/ byte-for-byte (24 built-in skills)
        expected_24 = {
            # 12 agent/
            "bench-collaboration",
            "clear-writing",
            "cli-and-tool-testing",
            "dreaming-autonomous",
            "hub-dataviz",
            "make-the-tool",
            "negative-space-and-retro",
            "outbox-and-gates",
            "smart-recall",
            "two-voice-wisdoms",
            "verify-first",
            "wisdom-distillation",
            # 12 packs/
            "calendar-and-loops",
            "codex",
            "consensus-research",
            "inbox-triage",
            "layer-authoring",
            "migrate-my-skills",
            "morning-brief",
            "onboarding",
            "own-your-tech",
            "social-capital-loop",
            "starter-wisdoms",
            "weekly-maintenance",
        }
        src_skills = {src.name: src for _, src in collect_skill_folders(["agent", "packs"])}
        self.assertEqual(set(src_skills.keys()), expected_24)
        self.assertEqual(len(src_skills), 24)
        bundle_skills = sorted((REPO_ROOT / "plugin" / "skills").glob("*/SKILL.md"))
        self.assertEqual({p.parent.name for p in bundle_skills}, set(src_skills.keys()))
        for bmd in bundle_skills:
            orig = src_skills[bmd.parent.name] / "SKILL.md"
            self.assertEqual(bmd.read_bytes(), orig.read_bytes(), msg=f"Drift in {bmd}")
        self.assertEqual(len(parsed[".grok-plugin/plugin.json"]["skills"]), len(src_skills))
        self.assertEqual(parsed[".claude-plugin/plugin.json"]["version"], __version__)

    def test_disabled_skills_and_brain_skill_overrides(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-layer-") as tmp:
            home = Path(tmp)
            env = {
                **os.environ,
                "HOME": str(home),
                "KHUDI_HOME": str(home / ".khudi"),
                "XDG_DATA_HOME": str(home / ".local/share"),
                "KHUDI_NO_UPDATE_CHECK": "1",
            }
            (home / ".claude").mkdir()
            r1 = subprocess.run(
                [str(REPO_ROOT / "khudi"), "init"],
                capture_output=True,
                text=True,
                env=env,
                check=True,
                timeout=20,
            )
            self.assertIn("Khudi initialized", r1.stdout)
            skills_dir = home / ".claude" / "skills"
            self.assertTrue((skills_dir / "khudi-codex").exists())
            self.assertTrue((skills_dir / "khudi-consensus-research").exists())
            self.assertTrue((skills_dir / "khudi-bench-collaboration").exists())

            # Disabling a skill in khudi.toml removes stale link on sync
            cfg_path = home / ".khudi" / "khudi.toml"
            cfg_txt = cfg_path.read_text(encoding="utf-8").replace(
                "disabled_skills = []",
                'disabled_skills = ["bench-collaboration"]',
            )
            cfg_path.write_text(cfg_txt, encoding="utf-8")
            custom_skill = home / ".khudi" / "profiles" / "default" / "brain" / "skills" / "fitness-plan"
            custom_skill.mkdir(parents=True)
            (custom_skill / "SKILL.md").write_text("---\nname: fitness-plan\n---\nPersonal fitness skill.\n", encoding="utf-8")

            subprocess.run(
                [str(REPO_ROOT / "khudi"), "sync"],
                capture_output=True,
                text=True,
                env=env,
                check=True,
                timeout=20,
            )
            self.assertFalse((skills_dir / "khudi-bench-collaboration").exists())
            self.assertTrue((skills_dir / "khudi-fitness-plan").exists())

            # Legacy --focus flag stays accepted without error
            subprocess.run(
                [str(REPO_ROOT / "khudi"), "sync", "--focus", "both"],
                capture_output=True,
                text=True,
                env=env,
                check=True,
                timeout=20,
            )
            self.assertTrue((skills_dir / "khudi-bench-collaboration").exists())


if __name__ == "__main__":
    unittest.main()
