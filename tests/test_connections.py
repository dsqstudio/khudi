"""Discovery has no side effects, even with settings from a previous app."""
import json
from test_v07_setup_layers_migration import Isolated


class Connections(Isolated):
    def setUp(self):
        super().setUp()
        for key in ("CODEX_HOME", "HERMES_HOME", "CLAUDE_CONFIG_DIR"):
            self.env.pop(key, None)
        self.catalogue = ".cursor/mcp-fleet/fleet.json"
        self.data = {"servers": {"notes": {"defaultUrl": "private-value"}},
                     "profiles": {"studio": {"servers": ["notes"]},
                                  "limited": {"servers": ["notes"], "targets": ["cursor"]}}}
        self.put(self.catalogue, self.data)

    def put(self, name, value):
        path = self.home / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value if isinstance(value, str) else json.dumps(value), encoding="utf-8")

    def test_names_only_and_exclusions(self):
        self.put(".cursor/mcp.json", {"mcpServers": {"notes": {"url": "private-value"}}})
        self.put(".codex/config.toml", '[mcp_servers.notes]\nenabled=false\n')
        self.put(".claude.json", {"mcpServers": {"notes": {"command": "private-value"}}})
        self.put(".gemini/config/mcp_config.json", {"mcpServers": {"notes": {"disabled": True}}})
        self.put(".hermes/config.yaml", "mcp_servers:\n  notes:\n    command: private-value\n")
        out = self.khudi("mcp", "profiles", "studio").stdout
        self.assertEqual(out.count("all names configured"), 3)
        self.assertEqual(out.count("missing notes"), 2)
        self.assertNotIn("private-value", out)
        self.assertEqual(self.khudi("mcp", "profiles", "limited").stdout.count("excluded by profile"), 4)
        self.assertFalse((self.home / ".khudi").exists())

    def test_unknown_is_not_missing_and_errors_are_redacted(self):
        self.put(".cursor/mcp.json", "private-value")
        self.put(".hermes/config.yaml", 'mcp_servers: {notes: {command: example}}')
        out = self.khudi("mcp", "profiles", "studio").stdout
        self.assertEqual(out.count("unverified settings"), 2)
        self.assertNotIn("private-value", out)
        self.put(self.catalogue, '{"private-value": true}')
        result = self.khudi("mcp", "profiles", ok=False)
        self.assertNotIn("private-value", result.stderr)
        self.assertNotIn("studio", result.stdout)

    def test_synced_skill_and_help(self):
        (self.home / ".claude").mkdir()
        self.khudi("init", "--no-hooks")
        self.assertIn("khudi-mcp-profile", self.skills())
        self.assertIn("khudi mcp profiles", self.khudi("help").stdout)
        self.assertIn("studio", self.khudi("mcp", "profiles").stdout)

    def test_init_registers_only_declared_servers_and_repeats_cleanly(self):
        self.put(".khudi/khudi.toml", '[mcp.notes]\ncommand = "python3"\nargs = ["-m", "example"]\n'
                 '[mcp.index]\nurl = "https://example.org/mcp"\napps = ["claude", "cursor", "antigravity"]\n')
        for folder in (".codex", ".claude", ".gemini/config", ".hermes"):
            (self.home / folder).mkdir(parents=True)
        self.put(".claude.json", {"keep": 17})
        self.put(".codex/config.toml", '# retain me\nmodel = "custom"\n')
        self.put(".cursor/mcp.json", {"mcpServers": {"other": {"command": "keep"}}})
        out = self.khudi("init").stdout
        self.assertIn("memory only", out)
        files = [self.home / f for f in (".claude.json", ".cursor/mcp.json", ".gemini/config/mcp_config.json",
                                         ".hermes/config.yaml", ".codex/config.toml")]
        before = [f.read_bytes() for f in files]
        self.assertEqual(json.loads(before[0])["keep"], 17)
        self.assertEqual(json.loads(before[0])["mcpServers"]["index"]["type"], "http")
        self.assertIn("other", json.loads(before[1])["mcpServers"])
        self.assertEqual(json.loads(before[2])["mcpServers"]["index"]["serverUrl"], "https://example.org/mcp")
        self.assertEqual(set(json.loads(before[3])["mcp_servers"]), {"notes", "khudi"})
        self.assertIn(b"# retain me", before[4])
        self.assertNotIn(b"example.org", before[4])
        self.assertEqual(self.khudi("mcp", "list").stdout.count("notes (configured)"), 5)
        self.khudi("sync")
        self.assertEqual([f.read_bytes() for f in files], before)

    def test_no_hooks_and_protected_configs(self):
        self.put(".cursor/mcp.json", {"mcpServers": {"khudi": {"disabled": True}}})
        self.put("my-settings", "{}")
        (self.home / ".codex").mkdir()
        (self.home / ".codex/config.toml").symlink_to(self.home / "my-settings")
        (self.home / ".claude").mkdir()
        self.khudi("init", "--no-hooks")
        self.assertFalse((self.home / ".claude.json").exists())
        out = self.khudi("mcp", "sync").stdout
        self.assertIn("managed elsewhere", out)
        self.assertIn("disabled", out)
        self.assertTrue((self.home / ".claude.json").exists())
        self.assertEqual((self.home / "my-settings").read_text(), "{}")
        self.assertEqual(json.loads((self.home / ".cursor/mcp.json").read_text())["mcpServers"]["khudi"], {"disabled": True})

    def test_invalid_declaration_never_becomes_an_app_setting(self):
        self.put(".khudi/khudi.toml", '[mcp.notes]\nurl = "https://example.org/mcp?credential=private-value"\n')
        r = self.khudi("mcp", "sync", ok=False)
        self.assertNotIn("private-value", r.stderr)
        self.assertFalse((self.home / ".cursor/mcp.json").exists())

    def test_duplicate_json_refuses_to_lose_either_setting(self):
        text = '{"mcpServers":{"keep":{},"keep":{"disabled":true}}}'
        self.put(".cursor/mcp.json", text)
        result = self.khudi("mcp", "sync", ok=False)
        self.assertIn("check app settings", result.stdout)
        self.assertEqual((self.home / ".cursor/mcp.json").read_text(), text)

    def test_codex_preserves_array_tables(self):
        from khudilib.config import tomllib
        if tomllib is None:
            self.skipTest("Full TOML input needs Python 3.11")
        text = '[[skills.config]]\npath = "example"\nenabled = false\n'
        self.put(".codex/config.toml", text)
        self.khudi("mcp", "sync")
        after = (self.home / ".codex/config.toml").read_text()
        self.assertTrue(after.startswith(text))
        self.assertIn("khudi", tomllib.loads(after)["mcp_servers"])
