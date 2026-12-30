"""T3 can expose one rule to several providers. It should carry no personal memory."""
import os
from unittest import mock

from test_v07_setup_layers_migration import Isolated

from khudilib.harnesses import render_always_on_rule, t3_home


class T3Home(Isolated):
    def test_detection_order_and_override(self):
        for candidate in (".config/t3code", ".t3code", ".t3"):
            root = self.home / candidate
            root.mkdir(parents=True)
            self.assertEqual(t3_home(), root)
        root = self.home / "my t3"
        self.env["T3CODE_HOME"] = "~/my t3"
        self.khudi("init")
        self.assertFalse(root.exists())
        root.mkdir()
        self.assertIn("T3 Code", self.khudi("sync").stdout)
        self.assertTrue((root / "skills/khudi-recall/SKILL.md").is_file())
        self.assertTrue((root / "rules/khudi.md").is_file())
        self.assertFalse((root / "userdata/settings.json").exists())
        self.assertEqual(list((self.home / ".t3").iterdir()), [])
        with mock.patch.dict(os.environ, T3CODE_HOME=str(root)):
            self.assertEqual(t3_home(), root)

    def test_no_personal_memory_on_init_refresh_or_upgrade(self):
        root = self.home / ".t3"
        root.mkdir()
        self.khudi("init")
        rule = root / "rules/khudi.md"
        current = rule.read_bytes()
        self.assertIn(b"khudi_hydrate", current)
        self.assertIn(b"khudi mcp t3", current)
        self.assertNotIn(b"khudi hydrate", current)
        self.assertNotIn(b"<khudi-context>", current)
        before, after = b"My instructions.  \r\n", b"Keep this footer.\n"
        legacy = render_always_on_rule("'/old path/khudi'", memory="Only use the moss stamp.")
        rule.write_bytes(before + legacy.encode() + after)
        self.khudi("remember", "Use green.", "--kind", "rule", "--call", "Use a green stamp.")
        self.assertEqual(rule.read_bytes(), before + current + after)
        self.khudi("sync")
        self.assertEqual(rule.read_bytes(), before + current + after)

    def test_user_files_and_damaged_markers_survive(self):
        root = self.home / ".t3"
        rule = root / "rules/khudi.md"
        rule.parent.mkdir(parents=True)
        own = root / "skills/khudi-recall/SKILL.md"
        own.parent.mkdir(parents=True)
        own.write_text("My own skill.")
        rule.write_text("My own rule.")
        self.khudi("init")
        self.assertEqual(own.read_text(), "My own skill.")
        self.assertEqual(rule.read_text(), "My own rule.")
        other = rule.rename(self.home / "other")
        rule.symlink_to(other)
        self.khudi("sync")
        self.assertEqual(other.read_text(), "My own rule.")
        rule.unlink()
        self.khudi("sync")
        damaged = rule.read_text().replace("<!-- khudi:end -->", "Custom footer")
        rule.write_text(damaged)
        self.khudi("sync")
        self.assertEqual(rule.read_text(), damaged)

    def test_relative_and_linked_homes_cannot_redirect_even_forced_sync(self):
        project = self.home / "project"
        project.mkdir()
        root = self.home / ".t3"
        root.symlink_to(project, target_is_directory=True)
        for override in ("project", str(root)):
            self.env["T3CODE_HOME"] = override
            result = self.khudi("init", "--all-harnesses")
            self.assertIn("Skipped T3 Code", result.stdout)
            self.assertEqual(list(project.iterdir()), [])
        root.unlink()
        root.mkdir()
        for subdir in ("rules", "skills"):
            link = root / subdir
            link.symlink_to(project, target_is_directory=True)
            self.assertIn("Skipped T3 Code", self.khudi("sync", "--all-harnesses").stdout)
            self.assertEqual(list(project.iterdir()), [])
            link.unlink()
