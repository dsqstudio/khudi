"""Exercise the OS adapters without registering a real timer or LaunchAgent."""
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from khudilib import scheduler


@unittest.skipUnless(os.name == "posix", "Linux and macOS only")
class SchedulerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.launcher = self.home / "khudi %u $HOME"
        self.uv = self.home / "uv"
        self.config = self.home / "config"
        self.service = self.config / "systemd/user/khudi-update.service"
        self.timer = self.service.with_suffix(".timer")
        self.agent = self.home / "Library/LaunchAgents/studio.dsq.khudi.update.plist"
        self.env = {"KHUDI_HOME": str(self.home / ".khudi"), "XDG_CONFIG_HOME": str(self.config),
                    "UV_TOOL_DIR": str(self.home / "tools"), "DSH_HOME": str(self.home / 'dsh & "test" %h')}
        for key in ("CODEX_HOME", "HERMES_HOME", "CLAUDE_CONFIG_DIR", "GEMINI_CLI_HOME", "T3CODE_HOME"):
            self.env[key] = str(self.home / key)
        self.native_run = subprocess.run
        for change in (
            patch.dict(os.environ, {**self.env, "HOME": str(self.home), "PATH": os.environ["PATH"],
                                    "UV_INDEX_URL": "private", "XDG_SESSION_ID": "secret"}, clear=True),
            patch.object(os, "getuid", return_value=501, create=True),
            patch("sys.platform", "linux"),
        ):
            self.addCleanup(change.stop)
            change.start()
        run = patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0))
        self.addCleanup(run.stop)
        self.run_mock = run.start()

    def test_systemd(self):
        self.assertEqual(scheduler.configure(True, self.launcher, self.uv), "systemd user timer")
        text = self.service.read_text()
        self.assertIn('ExecStart=":' + str(self.home) + '/khudi %%u $HOME" update --scheduled', text)
        self.assertIn('Environment="DSH_HOME=' + str(self.home) + r'/dsh & \"test\" %%h"', text)
        self.assertIn("WorkingDirectory=/", text)
        self.assertNotIn("private", text)
        self.assertNotIn("secret", text)
        self.assertEqual(self.service.stat().st_mode & 0o777, 0o600)
        self.assertIn("Persistent=true", self.timer.read_text())
        self.assertEqual([c.args[0] for c in self.run_mock.call_args_list], [
            ("systemctl", "--user", "daemon-reload"),
            ("systemctl", "--user", "enable", "--now", self.timer.name)])
        scheduler.configure(False, Path("missing"), Path("gone"))
        self.assertFalse(self.service.exists())
        self.assertFalse(self.timer.exists())
        self.run_mock.reset_mock()
        scheduler.configure(False, self.launcher, self.uv)
        self.run_mock.assert_not_called()

    @unittest.skipUnless(shutil.which("systemd-analyze"), "needs systemd-analyze")
    def test_native_unit_parser(self):
        self.launcher.touch(mode=0o700)
        scheduler.configure(True, self.launcher, self.uv)
        result = self.native_run(["systemd-analyze", "verify", "--man=no", str(self.service), str(self.timer)],
                                 text=True, capture_output=True, timeout=15)
        if "SO_PASSCRED failed: Operation not permitted" in result.stderr:
            self.skipTest("sandbox blocks systemd-analyze sockets")
        self.assertEqual(result.returncode, 0, result.stderr)

    @patch("sys.platform", "darwin")
    def test_launch_agent(self):
        self.assertEqual(scheduler.configure(True, self.launcher, self.uv), "macOS LaunchAgent")
        agent = plistlib.loads(self.agent.read_bytes())
        self.assertEqual(agent["Label"], self.agent.stem)
        self.assertEqual(agent["ProgramArguments"], [str(self.launcher), "update", "--scheduled"])
        self.assertEqual(agent["EnvironmentVariables"], self.env)
        self.assertEqual(agent["StartCalendarInterval"], {"Hour": 10, "Minute": 0})
        self.assertEqual(agent["WorkingDirectory"], "/")
        self.assertEqual(self.run_mock.call_args.args[0], ("launchctl", "bootstrap", "gui/501", str(self.agent)))
        self.run_mock.return_value = subprocess.CompletedProcess([], 113)
        scheduler.configure(False, self.launcher, self.uv)
        self.assertEqual(self.run_mock.call_args.args[0], ("launchctl", "bootout", "gui/501/" + self.agent.stem))
        self.assertFalse(self.agent.exists())

    def test_refuses_unmanaged_files_and_symlinks_before_writing(self):
        self.timer.parent.mkdir(parents=True)
        self.timer.write_text("mine")
        for enable in (False, True):
            with self.assertRaises(ValueError):
                scheduler.configure(enable, self.launcher, self.uv)
            self.assertFalse(self.service.exists())
            self.assertEqual(self.timer.read_text(), "mine")
        self.timer.unlink()
        self.timer.symlink_to(self.home / "missing")
        with self.assertRaises(ValueError):
            scheduler.configure(True, self.launcher, self.uv)
        self.assertTrue(self.timer.is_symlink())
        self.run_mock.assert_not_called()

    def test_rejects_unsafe_paths_root_and_unsupported_platform(self):
        for launcher in ("relative", "/line\nbreak", "/can't"):
            with self.assertRaises(ValueError):
                scheduler.configure(True, Path(launcher), self.uv)
        for change in (patch.dict(os.environ, UV_TOOL_DIR="relative"),
                       patch.object(os, "getuid", return_value=0), patch("sys.platform", "win32")):
            with change, self.assertRaises(ValueError):
                scheduler.configure(True, self.launcher, self.uv)
        self.assertFalse(self.service.exists())
        self.run_mock.assert_not_called()

    def test_enable_failure_removes_units(self):
        ok = subprocess.CompletedProcess([], 0)
        self.run_mock.side_effect = [ok, subprocess.CompletedProcess([], 1, stderr="cannot enable"), ok, ok]
        with self.assertRaisesRegex(OSError, "cannot enable"):
            scheduler.configure(True, self.launcher, self.uv)
        self.assertFalse(self.service.exists())
        self.assertFalse(self.timer.exists())
        self.assertEqual(self.run_mock.call_args_list[2].args[0], ("systemctl", "--user", "disable", "--now", self.timer.name))

    @patch("sys.platform", "darwin")
    def test_failed_replacement_restores_existing_agent(self):
        scheduler.configure(True, self.launcher, self.uv)
        original = self.agent.read_bytes()
        ok = subprocess.CompletedProcess([], 0)
        self.run_mock.side_effect = [ok, subprocess.TimeoutExpired("launchctl", 30), ok]
        with self.assertRaisesRegex(OSError, "timed out"):
            scheduler.configure(True, self.home / "new", self.uv)
        self.assertEqual(self.agent.read_bytes(), original)
        self.assertEqual(self.run_mock.call_args.args[0][1], "bootstrap")
