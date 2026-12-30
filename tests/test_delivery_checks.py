"""Configuration checks must be distinct from model-visible delivery."""
import json
import shlex

from test_v07_setup_layers_migration import Isolated, REPO_ROOT
from khudilib.doctor import _check_claude_hook
from khudilib.harnesses import HOOK_EVENTS


class DeliveryChecks(Isolated):
    def test_guards_launchers_and_duplicates(self):
        launcher = self.home / "bin/khudi"
        launcher.parent.mkdir()
        launcher.symlink_to(REPO_ROOT / "khudi")
        settings = self.home / "settings.json"
        guard = 'if [ -x "$HOME/bin/khudi" ]; then "$HOME/bin/khudi" hook; fi'
        events = {k: [{"hooks": [{"type": "command", "command": guard}]}] for k in HOOK_EVENTS}

        def check():
            settings.write_text(json.dumps({"hooks": events}))
            return _check_claude_hook(settings)

        self.assertEqual(check(), (True, ""))
        events["UserPromptSubmit"].append(events["SessionStart"][0])
        self.assertIn("multiple", check()[1])
        events["UserPromptSubmit"].pop()
        events["UserPromptSubmit"][0]["hooks"][0]["command"] = shlex.quote(str(self.home / "missing/khudi")) + " hook"
        self.assertIn("UserPromptSubmit", check()[1])

    def test_doctor_distinguishes_an_installed_rule_from_delivery(self):
        rule = self.home / ".gemini/config/rules/khudi.md"
        rule.parent.mkdir(parents=True)
        self.khudi("init")
        self.assertIn("Delivery is unverified", self.khudi("doctor").stdout)
        rule.write_text("# Khudi\n")
        self.assertIn("activation header", self.khudi("doctor").stdout)
