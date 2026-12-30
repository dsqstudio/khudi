"""The Antigravity CLI only activates modular global rules with a trigger."""
from test_v07_setup_layers_migration import Isolated
from khudilib.harnesses import outdated_rules, refresh_memory


class AntigravityRules(Isolated):
    def test_init_upgrade_and_refresh(self):
        rule = self.home / ".gemini/config/rules/khudi.md"
        rule.parent.mkdir(parents=True)
        header = "---\ntrigger: always_on\n---\n\n"
        self.khudi("init")
        installed = rule.read_text()
        self.assertTrue(installed.startswith(header))
        # Simulate an install made by 0.11.0, then refresh without a full sync.
        rule.write_text(installed[len(header):])
        self.assertIn(rule, [path for _, path in outdated_rules(self.brain)])
        self.assertEqual(refresh_memory(self.brain), [])
        self.assertEqual(rule.read_text(), installed)
        self.khudi("remember", "The stamp is moss.", "--kind", "rule", "--call", "Use the moss stamp.")
        self.khudi("sync")
        updated = rule.read_text()
        self.assertTrue(updated.startswith(header))
        self.assertEqual(updated.count("trigger: always_on"), 1)
        self.assertIn("Use the moss stamp.", updated)
        self.assertEqual(outdated_rules(self.brain), [])

    def test_cursor_keeps_its_own_header(self):
        rule = self.home / ".cursor/rules/khudi.mdc"
        rule.parent.mkdir(parents=True)
        self.khudi("init")
        self.assertIn("alwaysApply: true", rule.read_text())
        self.assertNotIn("trigger: always_on", rule.read_text())
