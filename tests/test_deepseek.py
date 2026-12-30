"""DeepSeek Harness reads AGENTS.md and skills from its own home."""
from test_v07_setup_layers_migration import Isolated


class DeepSeekHarness(Isolated):
    def test_memory_refresh_preserves_instructions_skills_and_patches(self):
        root = self.home / ".dsh"
        mine = root / "skills/khudi-remember/SKILL.md"
        mine.parent.mkdir(parents=True)
        mine.write_text("My own shortcut.")
        old_name = root / "skills/khudi-onboarding/SKILL.md"
        old_name.parent.mkdir()
        old_name.write_text("Never installed by Khudi.")
        patch = root / "cordis.patch.yml"
        patch.write_text("# my plugins\n")
        rule = root / "AGENTS.md"
        before = b"My standing instructions.  \r\n"
        rule.write_bytes(before)
        self.assertIn("DeepSeek Harness", self.khudi("init").stdout)
        self.assertTrue((root / "skills/khudi-recall/SKILL.md").is_file())
        rule.write_bytes(rule.read_bytes() + b"My own footer.\n")
        self.khudi("remember", "Moss please.", "--kind", "rule", "--call", "Use the moss stamp.")
        updated = rule.read_bytes()
        self.assertIn(b"Use the moss stamp.", updated)
        self.assertIn(b"<khudi-context>", updated)
        self.assertEqual(updated.count(b"<!-- khudi:start"), 1)
        self.assertTrue(updated.startswith(before))
        self.assertTrue(updated.endswith(b"My own footer.\n"))
        self.khudi("sync")
        self.assertEqual(rule.read_bytes(), updated)
        self.assertEqual(mine.read_text(), "My own shortcut.")
        self.assertEqual(old_name.read_text(), "Never installed by Khudi.")
        self.assertEqual(patch.read_text(), "# my plugins\n")
        self.assertFalse((self.home / ".agents").exists())
        self.assertIn("DeepSeek Harness", self.khudi("doctor").stdout)

    def test_dsh_home_overrides_default_and_respects_managed_files(self):
        default = self.home / ".dsh"
        default.mkdir()
        root = self.home / "another home"
        self.env["DSH_HOME"] = "~/another home"
        self.khudi("init")
        self.assertFalse(root.exists())
        self.assertEqual(list(default.iterdir()), [])
        root.mkdir()
        managed = self.home / "original"
        managed.write_text("Managed elsewhere.")
        rule = root / "AGENTS.md"
        rule.symlink_to(managed)
        self.khudi("sync")
        self.assertTrue((root / "skills/khudi-recall/SKILL.md").is_file())
        self.assertTrue(rule.is_symlink())
        self.assertEqual(managed.read_text(), "Managed elsewhere.")
        rule.unlink()
        self.git(root, "init", "-q")
        self.khudi("sync")
        self.assertIn("hydrate", rule.read_text())
        self.assertNotIn("<khudi-context>\n", rule.read_text())
        self.assertEqual(list(default.iterdir()), [])

    def test_relative_and_linked_homes_cannot_redirect_sync(self):
        project = self.home / "project"
        project.mkdir()
        linked = self.home / ".dsh"
        linked.symlink_to(project, target_is_directory=True)
        for override in ("project", str(linked)):
            self.env["DSH_HOME"] = override
            result = self.khudi("init", "--all-harnesses")
            self.assertIn("Skipped DeepSeek Harness", result.stdout)
            self.assertEqual(list(project.iterdir()), [])
        linked.unlink()
        linked.mkdir()
        (linked / "skills").symlink_to(project, target_is_directory=True)
        self.khudi("sync")
        self.assertEqual(list(project.iterdir()), [])
        self.assertFalse((linked / "AGENTS.md").exists())
