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

    def test_unknown_is_not_missing_and_private_catalogue_wins(self):
        self.put(".cursor/mcp.json", "private-value")
        self.put(".hermes/config.yaml", 'mcp_servers: {notes: {command: example}}')
        out = self.khudi("mcp", "profiles", "studio").stdout
        self.assertEqual(out.count("unverified settings"), 2)
        self.assertNotIn("private-value", out)
        self.put(".khudi/mcp.json", '{"private-value": true}')
        result = self.khudi("mcp", "profiles", ok=False)
        self.assertNotIn("private-value", result.stderr)
        self.assertNotIn("studio", result.stdout)

    def test_synced_skill_and_help(self):
        (self.home / ".claude").mkdir()
        self.khudi("init", "--no-hooks")
        self.assertIn("khudi-mcp-profile", self.skills())
        self.assertIn("khudi mcp profiles", self.khudi("help").stdout)
        self.assertIn("studio", self.khudi("mcp", "profiles").stdout)
