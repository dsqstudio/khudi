"""Upgrade Claude Code settings in a disposable home."""
from __future__ import annotations

import json

from test_v07_setup_layers_migration import Isolated
from khudilib.harnesses import HOOK_EVENTS, claude_hook_program, install_claude_hook, khudi_command


def group(command, **options):
    return {"matcher": "", "hooks": [{"type": "command", "command": command, **options}]}


class ClaudeHooks(Isolated):
    def setUp(self):
        super().setUp()
        self.settings = self.home / ".claude/settings.json"
        self.settings.parent.mkdir()
        self.launcher = self.home / ".local/bin/khudi"
        self.launcher.parent.mkdir(parents=True)
        self.launcher.write_text("#!/bin/sh\nexit 0\n")
        self.launcher.chmod(0o755)
        self.program = '"$HOME/.local/bin/khudi"'
        self.guarded = f"if [ -x {self.program} ]; then {self.program} hook; fi"
        self.plain = group(f"{khudi_command()} hook")

    def test_sync_repairs_old_duplicate_groups_once(self):
        self.khudi("init")
        peer = group("echo ready")
        guarded = group(self.guarded, timeout=10)
        other = group(f"[ ! -x {self.program} ] || {self.program} hook", timeout=10)
        before = {"SessionStart": [peer, guarded, self.plain], "UserPromptSubmit": [self.plain, other]}
        self.settings.write_text(json.dumps({"hooks": before, "theme": "dark"}))
        self.khudi("sync")
        saved = self.settings.read_bytes()
        for entry in (guarded, other):
            hook = entry["hooks"][0]
            hook["command"] = hook["command"].replace(f"{self.program} hook", f"{khudi_command()} hook")
        self.assertEqual(json.loads(saved), {
            "hooks": {"SessionStart": [peer, guarded], "UserPromptSubmit": [other]}, "theme": "dark",
        })
        self.khudi("sync")
        self.assertEqual(self.settings.read_bytes(), saved)

    def test_keep_distinct_or_ambiguous_commands(self):
        for custom in (
            dict(group(self.guarded), matcher="resume"),
            group(self.guarded.replace("hook;", "hook --profile work;")),
            group(self.guarded.replace("hook;", "hook --offline;")),
            group(self.guarded, **{"if": "Bash"}),
            group(self.guarded.replace("then ", "then KHUDI_HOME=/work ")),
            group(self.guarded.replace("hook;", "hook; echo done;")),
            group(f'if [ -x "/some/other/tool" ]; then {self.program} hook; fi'),
        ):
            with self.subTest(custom=custom):
                data = {"hooks": {event: [custom, self.plain] for event in HOOK_EVENTS}}
                self.settings.write_text(json.dumps(data))
                self.assertTrue(install_claude_hook(self.settings, khudi_command()))
                hook = custom["hooks"][0]
                hook["command"] = hook["command"].replace(f"{self.program} hook", f"{khudi_command()} hook")
                self.assertEqual(json.loads(self.settings.read_text()), data)

    def test_inactive_guard_never_removes_the_only_working_hook(self):
        self.launcher.chmod(0o644)
        data = {"SessionStart": [group(self.guarded), self.plain], "UserPromptSubmit": [self.plain, self.plain]}
        self.settings.write_text(json.dumps({"hooks": data}))
        for _ in range(2):
            self.assertTrue(install_claude_hook(self.settings, khudi_command()))
            hooks = json.loads(self.settings.read_text())["hooks"]
            self.assertEqual(hooks["SessionStart"][1:], [self.plain])
            self.assertEqual(hooks["UserPromptSubmit"], [self.plain])

    def test_only_retarget_the_khudi_command(self):
        old = "echo hook && /old/khudi hook --profile work; echo done"
        self.assertEqual(claude_hook_program(old), "/old/khudi")
        self.settings.write_text(json.dumps({"hooks": {"SessionStart": [group(old)]}}))
        self.assertTrue(install_claude_hook(self.settings, "/new/khudi"))
        hooks = json.loads(self.settings.read_text())["hooks"]
        self.assertEqual(hooks["SessionStart"], [group(old.replace("/old/", "/new/"))])
