"""No live services, user profiles or network access in these tests."""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from khudilib import __version__, automatic, cli
from khudilib.nudges import collect_nudges


class Automatic(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.uv = self.root / "uv"
        self.prefix = self.root / "tools/khudi"
        self.exe = self.prefix / "bin/khudi"
        self.exe.parent.mkdir(parents=True)
        for program in (self.exe, self.uv):
            program.write_text("#!/bin/sh\nexit 1\n")
            program.chmod(0o755)
        self.bin = self.root / "khudi"
        self.bin.symlink_to(self.exe)
        self.receipt = self.prefix / "uv-receipt.toml"
        self.receipt.write_text('[tool]\nrequirements = [{ name = "khudi" }]\n'
                                'entrypoints = [\n    { name = "khudi", install-path = "' + str(self.bin) + '" },\n]\n')
        for change in (
            patch("khudilib.automatic.local_state_dir", return_value=self.root),
            patch("khudilib.automatic.REPO_ROOT", self.prefix / "lib/site-packages"),
            patch("sys.prefix", str(self.prefix)), patch("sys.platform", "linux"),
            patch("os.getuid", return_value=501),
            patch("shutil.which", return_value=str(self.uv)),
            patch.dict(os.environ, HOME=str(self.root), KHUDI_HOME=str(self.root / "home"), KHUDI_NO_UPDATE_CHECK="0"),
        ):
            change.start()
            self.addCleanup(change.stop)

    def test_offer_once_without_network_and_no_consent_by_silence(self):
        def ask():
            return " ".join(collect_nudges(self.root, allow_network=False, moment="start", sparing=True))
        with patch("khudilib.nudges.check_update", return_value={"status": "not-git"}), patch("khudilib.automatic._run") as run:
            self.assertIn("khudi update --auto on", ask())
            self.assertNotIn("khudi update --auto on", ask())
            self.assertFalse(automatic.enabled())
            self.assertEqual(cli.main(["update", "--scheduled"]), 0)
            run.assert_not_called()

    def test_pin_editable_or_mismatched_install_cannot_upgrade(self):
        original = self.receipt.read_text()
        self.assertEqual(automatic.uv_launcher(), self.bin)
        for extra in (', specifier = "==1.0.0"', ', editable = "/somewhere"', ', url = "example"'):
            self.receipt.write_text(original.replace('"khudi" }', '"khudi"' + extra + ' }'))
            self.assertIsNone(automatic.uv_launcher())
            self.assertNotEqual(automatic.update("on")[0], 0)
        self.receipt.write_text(original + '[tool.options]\nfind-links = ["/tmp"]\n')
        self.assertIsNone(automatic.uv_launcher())
        self.receipt.write_text(original)
        self.bin.unlink()
        self.bin.symlink_to(self.uv)
        self.assertIsNone(automatic.uv_launcher())

    @patch("khudilib.scheduler.configure", return_value="test timer")
    def test_upgrades_once_then_quiet_and_off(self, timer):
        self.assertEqual(cli.main(["update", "--auto", "on"]), 0)
        timer.assert_called_once_with(True, self.bin, self.uv)
        with patch("khudilib.automatic._run", side_effect=["", "khudi 9.2.3", ""]) as run:
            self.assertEqual(cli.main(["update", "--scheduled"]), 0)
            commands = [c.args[0] for c in run.call_args_list]
            self.assertEqual(commands[0][-3:], ["--prerelease", "disallow", "khudi"])
            self.assertEqual(commands[1:], [[str(self.bin), "--version"], [str(self.bin), "sync"]])
        with patch("khudilib.automatic._run", side_effect=["", "khudi " + __version__]) as run:
            self.assertEqual(automatic.update("scheduled")[0], 0)
            self.assertEqual(run.call_count, 2)
        with patch("khudilib.automatic._run") as run:
            with patch.dict(os.environ, KHUDI_NO_UPDATE_CHECK="1"):
                automatic.update("scheduled")
            self.assertEqual(cli.main(["update", "--auto", "off"]), 0)
            self.assertFalse(automatic.enabled())
            automatic.update("scheduled")
            run.assert_not_called()

    @patch("khudilib.scheduler.configure", return_value="test timer")
    def test_failed_sync_is_retried_even_when_version_is_unchanged(self, timer):
        automatic.update("on")
        with patch("khudilib.automatic._run", side_effect=["", "khudi 9.2.3", OSError("sync failed")]):
            self.assertEqual(automatic.update("scheduled")[0], 1)
        self.assertIn("incomplete", automatic.status())
        with patch("khudilib.automatic._run", side_effect=["", "khudi " + __version__, ""]) as run:
            self.assertEqual(automatic.update("scheduled")[0], 0)
            self.assertEqual([c.args[0][1] for c in run.call_args_list], ["tool", "--version", "sync"])
        self.assertNotIn("pending_sync", json.loads(automatic._state().read_text()))

    def test_setup_refusal_and_scheduler_failure(self):
        with patch("sys.stdin.isatty", return_value=True), patch("sys.stdout.isatty", return_value=True), \
                patch("builtins.input", return_value="") as prompt, patch("khudilib.scheduler.configure") as install:
            automatic.ask_at_setup()
            automatic.ask_at_setup()
            prompt.assert_called_once()
            install.assert_not_called()
            install.side_effect = OSError("no timer")
            self.assertNotEqual(automatic.update("on")[0], 0)
            self.assertFalse(automatic.enabled())
