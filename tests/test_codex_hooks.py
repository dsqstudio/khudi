"""Install the Codex commands in a disposable home and run them without a model."""
from __future__ import annotations

import json
import shlex
import subprocess

from test_v07_setup_layers_migration import Isolated

from khudilib.harnesses import HOOK_EVENTS, install_claude_hook, install_codex_hook, khudi_hooks


class CodexHooks(Isolated):
    def setUp(self):
        super().setUp()
        self.root = self.home / ".codex"
        self.root.mkdir()
        self.env["CODEX_HOME"] = str(self.root)
        self.path = self.root / "hooks.json"
        self.config = self.root / "config.toml"
        self.config.write_text('[mcp_servers.khudi]\nenabled = false\n')

    def test_only_finished_skills_are_discoverable(self):
        self.khudi("init")
        guide = self.root / "skills/khudi-khudi"
        self.assertFalse(guide.is_symlink())
        self.assertIn("name: khudi\n", (guide / "SKILL.md").read_text())
        for link in (self.root / "skills").glob("khudi-*"):
            self.assertEqual(list(link.rglob("SKILL.md")), [link / "SKILL.md"])
        self.khudi("layer", "new", "news")
        self.assertIn("name: news", (self.home / "news/skills/news/SKILL.md").read_text())

    def test_review_once_and_run_both_commands(self):
        mine = {"hooks": [{"type": "command", "command": "echo ready"}]}
        self.path.write_text(json.dumps({"hooks": {"SessionStart": [mine]}, "description": "Extras"}))
        prior = self.path.read_bytes()
        self.khudi("init", "--no-hooks")
        self.assertEqual(self.path.read_bytes(), prior)
        self.assertIn("/hooks", self.khudi("sync").stdout)
        saved = self.path.read_bytes()
        self.khudi("sync")
        self.assertEqual(self.path.read_bytes(), saved)
        self.assertIn("hooks configured", self.khudi("doctor").stdout)
        self.assertEqual(self.config.read_text(), '[mcp_servers.khudi]\nenabled = false\n')
        self.khudi("remember", "Give everyone credit.", "--call", "Keep the names.", "--did", "I dropped the bylines.")
        hooks = json.loads(saved)
        self.assertEqual(hooks["description"], "Extras")
        self.assertEqual(hooks["hooks"]["SessionStart"][0], mine)
        for event, expected in zip(HOOK_EVENTS, ("Keep the names.", "I dropped the bylines.")):
            commands = khudi_hooks(hooks["hooks"][event])
            self.assertEqual(len(commands), 1)
            command = shlex.split(commands[0]["command"])
            self.assertEqual(command[-2:], ["hook", "--offline"])
            data = dict(session_id="one", cwd=str(self.home), hook_event_name=event, prompt="bylines")
            out = subprocess.run(command, cwd=self.home, env=self.env, input=json.dumps(data),
                                 text=True, capture_output=True, check=True).stdout
            self.assertIn("<khudi-context>", out)
            self.assertIn(expected, out)

    def test_managed_broken_and_shared_files_are_untouched(self):
        source = self.home / "managed.json"
        source.write_text("{}")
        self.path.symlink_to(source)
        self.khudi("init")
        report = self.khudi("doctor").stdout
        self.assertIn("hook --offline", report)
        self.assertIn("SessionStart and UserPromptSubmit", report)
        self.assertTrue(self.path.is_symlink())
        self.assertEqual(source.read_text(), "{}")
        self.path.unlink()
        self.path.write_text("{")
        self.khudi("sync")
        self.assertEqual(self.path.read_text(), "{")
        self.path.unlink()
        self.git(self.root, "init", "-q")
        self.khudi("sync")
        self.assertFalse(self.path.exists())
        self.assertIn("khudi_hydrate", (self.root / "AGENTS.md").read_text())

    def test_leave_inline_or_disabled_hooks_alone(self):
        for config in ('[hooks]\nSessionStart = []', '[features]\nhooks = false', '[features]\ncodex_hooks = false'):
            self.config.write_text('[mcp_servers.khudi]\nenabled = false\n' + config + '\n')
            self.assertIn("Left Codex hooks alone", self.khudi("init").stdout)
            self.assertFalse(self.path.exists())

    def test_user_commands_and_pinned_homes_survive_updates(self):
        def group(command):
            return {"hooks": [{"type": "command", "command": command}]}

        other = group("/bin/my-khudi hook --offline")
        pinned = group("env KHUDI_HOME=/work /bin/khudi hook --offline")
        self.path.write_text(json.dumps({"hooks": {"SessionStart": [other], "UserPromptSubmit": [pinned]}}))
        record = {}
        for path in ("/old/khudi", "/new/khudi", "/new/khudi"):
            self.assertTrue(install_codex_hook(self.root, path, record))
            hooks = json.loads(self.path.read_text())["hooks"]
            self.assertEqual(hooks["SessionStart"], [other, group(f"{path} hook --offline")])
            self.assertEqual(hooks["UserPromptSubmit"], [pinned])
        hooks["SessionStart"][1] = group("/manual/khudi hook --offline")
        self.path.write_text(json.dumps({"hooks": hooks}))
        self.assertTrue(install_codex_hook(self.root, "/updated/khudi", record))
        self.assertEqual(json.loads(self.path.read_text())["hooks"], hooks)
        self.assertFalse(record[str(self.path)])

        settings = self.home / ".claude/settings.json"
        settings.parent.mkdir()
        settings.write_text(json.dumps({"hooks": {"SessionStart": [other]}}))
        self.assertTrue(install_claude_hook(settings, "/new/khudi"))
        entries = json.loads(settings.read_text())["hooks"]["SessionStart"]
        self.assertEqual(entries[0], other)
        self.assertEqual(len(khudi_hooks(entries)), 1)

    def test_the_hook_uses_the_home_that_installed_it(self):
        self.env["KHUDI_HOME"] = str(self.home / "private folder")
        self.khudi("init")
        self.khudi("remember", "My own setup.", "--call", "Use the right folder.")
        self.khudi("sync")
        entries = json.loads(self.path.read_text())["hooks"]["SessionStart"]
        command = khudi_hooks(entries)[0]["command"]
        self.env.pop("KHUDI_HOME")
        out = subprocess.run(shlex.split(command), env=self.env, cwd=self.home, text=True, capture_output=True,
                             input='{"hook_event_name":"SessionStart","session_id":"test"}', check=True).stdout
        self.assertIn("Use the right folder.", out)
