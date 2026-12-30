"""Test the T3 opt-in flow without touching an actual T3 installation."""
import json
import subprocess

from test_v07_setup_layers_migration import Isolated
from khudilib.config import REPO_ROOT


class T3Memory(Isolated):
    def setUp(self):
        super().setUp()
        self.t3 = self.home / ".t3"
        self.settings = self.t3 / "userdata/settings.json"
        self.settings.parent.mkdir(parents=True)
        self.command = {"command": str(REPO_ROOT / "khudi"), "args": ["mcp"]}

    def read(self, *args):
        return json.loads(self.khudi("mcp", "t3", *args, "--json").stdout)

    def test_scope_preview_never_changes_or_initialises_anything(self):
        self.assertIsNone(self.read()["proposal"])
        p = self.read("--project-id", "mcp:example")["proposal"]
        self.assertEqual(p["name"], "khudi")
        self.assertEqual(p["projectId"], "mcp:example")
        self.assertEqual(p["server"]["env"], {"KHUDI_HOME": self.env["KHUDI_HOME"]})
        self.assertEqual(p["server"]["args"], ["mcp", "--profile", "default", "--dir", str(self.brain)])
        self.assertNotIn("projectId", self.read("--environment")["proposal"])
        out = self.khudi("mcp", "t3", "--project-id", "mcp:example").stdout
        self.assertIn("No project", out)
        self.assertIn("read and change", out)
        self.assertTrue(self.khudi("mcp", "t3", "--environment", "--project-id", "p", ok=False).returncode)
        self.assertTrue(self.khudi("mcp", "t3", "--project-id", "../bad", ok=False).returncode)
        self.assertFalse(self.settings.exists())
        self.assertFalse((self.home / ".khudi").exists())

    def test_preview_holds_for_overrides_and_unusual_launchers(self):
        self.env.pop("KHUDI_HOME")
        self.assertEqual(self.read("--environment")["proposal"]["server"]["env"]["KHUDI_HOME"], str(self.home / ".khudi"))
        for key in ("KHUDI_PROFILE", "KHUDI_DIR", "WISDOMS_DIR"):
            self.env[key] = "elsewhere"
            self.assertIsNone(self.read("--environment")["proposal"])
            self.env.pop(key)
        for command, args in (("python3", ["/some/path/khudi", "mcp"]),
                              ("uv", ["tool", "run", "khudi@0.12.2", "mcp"]), ("python3", ["-m", "khudilib", "mcp"])):
            self.settings.write_text(json.dumps({"mcpServers": {"other": {"command": command, "args": args}}}))
            self.assertIsNone(self.read("--environment")["proposal"])

    def test_discovery_only_on_the_selected_home(self):
        self.env["T3CODE_HOME"] = str(self.home / "another")
        self.assertFalse(self.read("--environment")["detected"])
        self.assertIsNone(self.read("--environment")["proposal"])
        self.env["T3CODE_HOME"] = "~/another"
        (self.home / "another").mkdir()
        self.assertTrue(self.read()["detected"])
        self.khudi("init")
        self.assertFalse(self.settings.exists())
        self.assertIn("khudi mcp t3", self.khudi("doctor").stdout)
        skill = (self.home / "another/skills/khudi-mcp-profile/SKILL.md").read_text()
        self.assertIn("t3_mcp_servers_read", skill)
        self.assertIn("t3_mcp_server_update", skill)
        self.assertIn("explicit approval", skill)
        self.assertFalse((self.home / "another/userdata/settings.json").exists())

    def test_existing_native_connection_conflict_alias_and_disabled_are_preserved(self):
        codex = self.home / ".codex/config.toml"
        codex.parent.mkdir()
        codex.write_text('[mcp_servers.khudi]\ncommand = ' + json.dumps(self.command["command"]) + '\nargs = ["mcp"]\n')
        claude = self.home / ".claude.json"
        claude.write_text(json.dumps({"mcpServers": {"other": self.command}}))
        agy = self.home / ".gemini/config/mcp_config.json"
        agy.parent.mkdir(parents=True)
        agy.write_text(json.dumps({"mcpServers": {"khudi": {"disabled": True, "url": "private-value"}}}))
        before = {f: f.read_bytes() for f in (codex, claude, agy)}
        report = self.read("--environment")
        self.assertEqual(report["providers"], {"codex": "matching", "claude": "alias", "antigravity": "disabled"})
        self.assertIsNone(report["proposal"])
        self.assertNotIn("private-value", str(report))
        self.khudi("init")
        self.assertEqual(before, {f: f.read_bytes() for f in before})
        self.assertFalse(self.settings.exists())
        self.assertIsNone(self.read("--project-id", "p")["proposal"])
        claude.write_text(json.dumps({"mcpServers": {"khudi": {**self.command, "env": {"KHUDI_HOME": "/other"}}}}))
        self.assertEqual(self.read()["providers"]["claude"], "different")

    def test_sync_does_not_add_a_third_route_or_bypass_an_uncertain_setting(self):
        claude = self.home / ".claude.json"
        for entries in ({"a": self.command, "b": self.command}, {"broken": None}):
            claude.write_text(json.dumps({"mcpServers": entries}))
            self.khudi("init")
            self.assertEqual(json.loads(claude.read_text())["mcpServers"], entries)
        claude.write_text("{}")
        self.settings.write_text(json.dumps({"mcpServers": {"khudi": {"enabled": False}}}))
        other = self.home / "other"
        other.mkdir()
        (self.t3 / "rules").rename(self.t3 / "saved")
        (self.t3 / "rules").symlink_to(other, target_is_directory=True)
        self.khudi("sync")
        self.assertEqual(claude.read_text(), "{}")

    def test_shared_server_cannot_be_shadowed_by_sync(self):
        self.settings.write_text(json.dumps({"mcpServers": {"khudi": self.command},
            "projectSettingsOverrides": {"p": {"mcpServers": {"khudi": {"enabled": False}}}}}))
        before = self.settings.read_bytes()
        for folder in (".codex", ".claude", ".gemini/config"):
            (self.home / folder).mkdir(parents=True)
        self.khudi("init")
        self.khudi("sync")
        data = self.read("--project-id", "p")
        self.assertEqual((data["shared"], data["project"]), ("matching", "disabled"))
        self.assertIsNone(data["proposal"])
        self.assertEqual(self.settings.read_bytes(), before)
        self.assertNotIn("codex mcp add khudi", self.khudi("doctor").stdout)
        for path in (".codex/config.toml", ".claude.json", ".gemini/config/mcp_config.json"):
            self.assertFalse((self.home / path).exists())

    def test_disabled_project_and_unreadable_settings_never_look_available(self):
        self.settings.write_text(json.dumps({"projectSettingsOverrides": {
            "p": {"mcpServers": {"khudi": {"enabled": False}}}}}))
        self.assertIsNone(self.read("--project-id", "p")["proposal"])
        self.assertIsNone(self.read("--environment")["proposal"])
        self.assertIsNotNone(self.read("--project-id", "other")["proposal"])
        for broken in ("private-value", '{"mcpServers":{},"mcpServers":{}}', '{"projectSettingsOverrides":[]}',
                       '{"mcpServers":{"khudi":null}}'):
            self.settings.write_text(broken)
            result = self.read("--environment")
            self.assertEqual(result["shared"], "unknown")
            self.assertIsNone(result["proposal"])
            self.assertNotIn("private-value", str(result))
        self.settings.unlink()
        (self.home / ".claude.json").write_text("private-value")
        self.assertIsNone(self.read("--environment")["proposal"])

    def test_proposed_command_delivers_the_right_memory_to_a_new_client(self):
        # Two profiles on the same host. The T3 parent does not inherit the chosen home.
        self.env["KHUDI_HOME"] = str(self.home / "test profile")
        self.khudi("init")
        self.khudi("remember", "Use the silver kite for Harbour Lab.", "--did", "I missed the seal.")
        server = self.read("--project-id", "p")["proposal"]["server"]
        self.settings.write_text(json.dumps({"projectSettingsOverrides": {"p": {"mcpServers": {"khudi": server}}}}))
        self.assertEqual(self.read("--project-id", "p")["project"], "matching")
        self.khudi("init", "--profile", "work")
        self.env["KHUDI_HOME"] = str(self.home / "second")
        self.khudi("init")
        self.khudi("remember", "Use the orange buoy for Harbour Lab.", "--did", "I missed the seal.")
        self.env.update(KHUDI_DIR=str(self.home / "second/profiles/default/brain"), KHUDI_PROFILE="work")
        requests = [
            {"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25",
             "capabilities": {}, "clientInfo": {"name": "delivery", "version": "1"}}},
            {"method": "notifications/initialized"},
            {"id": 2, "method": "tools/list"},
            {"id": 3, "method": "tools/call", "params": {"name": "khudi_hydrate",
             "arguments": {"query": "Harbour Lab seal"}}},
            {"id": 4, "method": "tools/call", "params": {"name": "khudi_status",
             "arguments": {"profile": "other"}}},
        ]
        payload = "".join(json.dumps({"jsonrpc": "2.0", **r}) + "\n" for r in requests)
        result = subprocess.run([server["command"], *server["args"]], input=payload, text=True,
                                capture_output=True, check=True, timeout=30, cwd=self.home,
                                env={**self.env, **server["env"]})
        _, tools, read, status = [json.loads(line)["result"] for line in result.stdout.splitlines()]
        self.assertIn("khudi_hydrate", [t["name"] for t in tools["tools"]])
        self.assertTrue(status["isError"])
        self.assertFalse(read["isError"])
        text = read["content"][0]["text"]
        self.assertIn("silver kite", text)
        self.assertNotIn("orange buoy", text)
