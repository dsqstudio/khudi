"""Tests for Tier-1 marketplace manifests, MCP annotations, plugin/ bundle sync, and layer choice."""
from __future__ import annotations

import json
import os
from isolated_env import isolated_env
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from khudilib import __version__  # noqa: E402
from khudilib.config import _parse_simple_toml  # noqa: E402
from khudilib.names import BUNDLED_LAYERS, CORE_SKILLS  # noqa: E402
from khudilib.mcp import PROMPTS, RESOURCES, TOOLS  # noqa: E402


class TestMarketplaceAndFocus(unittest.TestCase):
    def test_one_description_everywhere(self) -> None:
        project = _parse_simple_toml((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["description"]
        for name in (".claude-plugin/plugin.json", ".grok-plugin/plugin.json", ".cursor-plugin/plugin.json", "plugin/plugin.json"):
            self.assertEqual(json.loads((REPO_ROOT / name).read_text(encoding="utf-8"))["description"], project, msg=name)
        self.assertLessEqual(len(json.loads((REPO_ROOT / "server.json").read_text(encoding="utf-8"))["description"]), 100)  # the registry's limit

    def test_mcp_tool_annotations_present(self) -> None:
        expected = [
            "khudi_init",
            "khudi_hydrate",
            "khudi_append",
            "khudi_supersede",
            "khudi_lint",
            "khudi_skill",
            "khudi_status",
            "khudi_brain_read",
            "khudi_open_loops",
            "khudi_dream",
            "khudi_curate",
            "khudi_people_query",
            "khudi_people_record",
            "khudi_people_proof_stage",
            "khudi_people_privacy",
        ]
        self.assertEqual([t["name"] for t in TOOLS], expected)
        core = [t for t in TOOLS if "people" not in t["name"] and "loops" not in t["name"]]
        self.assertIn(f"offers {len(core)} tools for memory", (REPO_ROOT / "docs/08-under-the-hood.md").read_text(encoding="utf-8"))
        self.assertEqual(len(RESOURCES), 6)
        self.assertEqual(len(PROMPTS), 5)

        ro_expected = {
            "khudi_hydrate",
            "khudi_lint",
            "khudi_skill",
            "khudi_status",
            "khudi_brain_read",
            "khudi_people_query",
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
                t["name"] in {"khudi_people_privacy", "khudi_curate"},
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
        self.assertIn('CMD ["khudi", "mcp"]', dockerfile)

        dockerignore = (REPO_ROOT / ".dockerignore").read_text(encoding="utf-8")
        for pat in ("*", "!khudi", "!khudilib/", "!core/", "!layers/", "!stubs/", "**/__pycache__/", "**/*.pyc"):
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
        package, = srv["packages"]
        self.assertEqual(package["version"], __version__)
        self.assertEqual(package["packageArguments"], [{"type": "positional", "value": "mcp"}])
        self.assertEqual(parsed[".mcp.json"], parsed["plugin/mcp_config.json"])
        args = [package["identifier"] + "@" + __version__, package["packageArguments"][0]["value"]]
        self.assertEqual(args, parsed[".mcp.json"]["mcpServers"]["khudi"]["args"])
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

        # The main plugin is the memory. Each bundled layer is a plugin of its own.
        bundle = {p.parent.name: p for p in (REPO_ROOT / "plugin" / "skills").glob("*/SKILL.md")}
        self.assertEqual(set(bundle), set(CORE_SKILLS))
        for name, path in bundle.items():
            self.assertEqual(path.read_bytes(), (REPO_ROOT / "core" / name / "SKILL.md").read_bytes(), msg=f"Drift in {path}")
        self.assertEqual(len(parsed[".grok-plugin/plugin.json"]["skills"]), len(CORE_SKILLS))
        plugins = {p["name"]: p for p in parsed[".claude-plugin/marketplace.json"]["plugins"]}
        self.assertEqual(set(plugins), {"khudi", *(f"khudi-{x}" for x in BUNDLED_LAYERS)})
        for layer, skills in BUNDLED_LAYERS.items():
            src = REPO_ROOT / plugins[f"khudi-{layer}"]["source"]
            self.assertEqual({p.parent.name for p in src.glob("skills/*/SKILL.md")}, set(skills))
        self.assertEqual(parsed[".claude-plugin/plugin.json"]["version"], __version__)

    def test_chosen_layers_disabled_and_private_skills(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-layer-") as tmp:
            home = Path(tmp)
            env = {
                **isolated_env(),
                "HOME": str(home),
                "KHUDI_HOME": str(home / ".khudi"),
                "XDG_DATA_HOME": str(home / ".local/share"),
                "KHUDI_NO_UPDATE_CHECK": "1",
            }
            (home / ".claude" / "skills" / "khudi-mine").mkdir(parents=True)

            def khudi(*args: str) -> None:
                subprocess.run([str(REPO_ROOT / "khudi"), *args], capture_output=True, text=True, env=env, check=True, timeout=20)

            skills_dir = home / ".claude" / "skills"
            khudi("init", "--with", "craft")
            self.assertTrue((skills_dir / "khudi-delegate").exists())
            self.assertFalse((skills_dir / "khudi-people").exists())

            cfg_path = home / ".khudi" / "khudi.toml"
            cfg_path.write_text(cfg_path.read_text(encoding="utf-8").replace("disabled_skills = []", 'disabled_skills = ["delegate"]'), encoding="utf-8")
            custom = home / ".khudi/profiles/default/brain/skills/fitness-plan"
            custom.mkdir(parents=True)
            (custom / "SKILL.md").write_text("---\nname: fitness-plan\n---\nPersonal fitness skill.\n", encoding="utf-8")
            khudi("sync")
            self.assertFalse((skills_dir / "khudi-delegate").exists())
            self.assertTrue((skills_dir / "khudi-fitness-plan").exists())
            self.assertTrue((skills_dir / "khudi-mine").is_dir())  # not Khudi's, so not Khudi's to delete


if __name__ == "__main__":
    unittest.main()
