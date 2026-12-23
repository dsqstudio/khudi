"""Discovery has no side effects, even with settings from a previous app."""
import json
from pathlib import Path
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

    def test_hermes_toolchain_warning_is_separate_from_config_errors(self):
        from subprocess import CompletedProcess
        from unittest.mock import patch
        from khudilib.connections import _hermes

        path = self.home / ".hermes/config.yaml"
        warning = "⚠ install out of sync (node: not installed or outdated) — rebuild the artifact\n"
        entry = {"command": "khudi", "args": ["mcp"]}
        missing = CompletedProcess([], 1, "", warning + "Config key not set: mcp_servers\n")
        ready = CompletedProcess([], 0, json.dumps({"khudi": entry}), warning)
        with patch("khudilib.connections.subprocess.run", side_effect=[missing, CompletedProcess([], 0), ready]):
            self.assertEqual(_hermes(path, "khudi", entry, None), "added")
        for code, out in [(1, ""), (0, "{}")]:
            error = CompletedProcess([], code, out, warning + "Failed to parse config.yaml")
            with patch("khudilib.connections.subprocess.run", return_value=error) as run:
                with self.assertRaises(ValueError):
                    _hermes(path, "khudi", entry, None)
                run.assert_called_once()

    def test_names_only_and_exclusions(self):
        self.put(".cursor/mcp.json", {"mcpServers": {"notes": {"url": "private-value"}}})
        self.put(".codex/config.toml", '[mcp_servers.notes]\nenabled=false\n')
        self.put(".claude.json", {"mcpServers": {"notes": {"command": "private-value"}}})
        self.put(".gemini/config/mcp_config.json", {"mcpServers": {"notes": {"disabled": True}}})
        self.put(".hermes/config.yaml", "mcp_servers:\n  notes:\n    command: private-value\n")
        out = self.khudi("mcp", "legacy", "studio").stdout
        self.assertEqual(out.count("all names configured"), 3)
        self.assertEqual(out.count("missing notes"), 2)
        self.assertNotIn("private-value", out)
        self.assertEqual(self.khudi("mcp", "legacy", "limited").stdout.count("excluded by profile"), 4)
        self.assertFalse((self.home / ".khudi").exists())

    def test_unknown_is_not_missing_and_errors_are_redacted(self):
        self.put(".cursor/mcp.json", "private-value")
        self.put(".hermes/config.yaml", 'mcp_servers: {notes: {command: example}}')
        out = self.khudi("mcp", "legacy", "studio").stdout
        self.assertEqual(out.count("unverified settings"), 2)
        self.assertNotIn("private-value", out)
        self.put(self.catalogue, '{"private-value": true}')
        result = self.khudi("mcp", "legacy", ok=False)
        self.assertNotIn("private-value", result.stderr)
        self.assertNotIn("studio", result.stdout)

    def test_synced_skill_and_help(self):
        (self.home / ".claude").mkdir()
        self.khudi("init", "--no-hooks")
        self.assertIn("khudi-mcp-profile", self.skills())
        self.assertIn("khudi mcp profiles", self.khudi("help").stdout)
        self.assertIn("studio", self.khudi("mcp", "legacy").stdout)

    def test_init_registers_only_declared_servers_and_repeats_cleanly(self):
        self.put(".khudi/mcp.toml", '[servers.notes]\ncommand = "python3"\nargs = ["-m", "example"]\napps = ["codex", "claude", "cursor", "antigravity", "hermes"]\n'
                 '[servers.index]\nurl = "https://example.org/mcp"\napps = ["claude", "cursor", "antigravity"]\n')
        for folder in (".codex", ".claude", ".gemini/config", ".hermes"):
            (self.home / folder).mkdir(parents=True)
        self.put(".claude.json", {"keep": 17})
        self.put(".codex/config.toml", '# retain me\nmodel = "custom"\n')
        self.put(".cursor/mcp.json", {"mcpServers": {"other": {"command": "keep"}}})
        self.use_mcp("default")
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
        self.put(".khudi/mcp.toml", '[servers.notes]\nurl = "https://example.org/mcp?credential=private-value"\n')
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

    def test_profiles_share_servers_and_do_not_switch_memory(self):
        self.put(".cursor/mcp.json", {"mcpServers": {"existing": {"command": "keep"}}})
        self.khudi("init", "--with", "research")
        address = self.home / ".cursor/mcp.json"
        before = address.read_bytes()
        memory = (self.home / ".khudi/khudi.toml").read_bytes()
        self.assertFalse((self.home / ".khudi/mcp.toml").exists())
        self.assertNotIn("consensus", address.read_text())
        self.put(".khudi/mcp.toml", '[servers.library]\nurl="https://example.org/mcp"\n'
                 'apps=["cursor"]\nprofiles=["work","home"]\n'
                 '[servers.studio]\nurl="https://example.net/mcp"\napps=["cursor"]\nprofiles=["work"]\n')
        self.khudi("init")
        self.assertEqual(address.read_bytes(), before)
        self.assertIn("work · library, studio", self.khudi("mcp", "profiles").stdout)
        preview = self.khudi("mcp", "use", "work").stdout
        self.assertIn("https://example.net/mcp", preview)
        self.assertEqual(address.read_bytes(), before)
        self.use_mcp("work")
        self.assertEqual(set(json.loads(address.read_text())["mcpServers"]), {"existing", "khudi", "library", "studio"})
        self.use_mcp("home")
        self.assertEqual(set(json.loads(address.read_text())["mcpServers"]), {"existing", "khudi", "library"})
        self.assertIn("home *", self.khudi("help").stdout)
        self.khudi("mcp", "use", "unknown", ok=False)
        self.assertIn("home *", self.khudi("mcp", "profiles").stdout)
        self.use_mcp("off")
        self.assertEqual(json.loads(address.read_text()), json.loads(before))
        self.assertEqual((self.home / ".khudi/khudi.toml").read_bytes(), memory)

    def test_changed_profile_needs_review_before_new_app_gets_access(self):
        self.put(".cursor/mcp.json", {})
        self.khudi("mcp", "add", "notes", "--url", "https://example.org", "--apps", "cursor")
        self.use_mcp("default")
        self.put(".claude.json", {})
        self.put(".khudi/mcp.toml", '[servers.notes]\nurl="https://example.net"\napps=["claude"]\n')
        self.assertIn("Profile changed", self.khudi("mcp", "sync", ok=False).stdout)
        self.assertIn("example.org", (self.home / ".cursor/mcp.json").read_text())
        self.assertEqual((self.home / ".claude.json").read_text(), "{}")
        self.use_mcp("default")
        self.assertIn("example.net", (self.home / ".claude.json").read_text())
        self.assertNotIn("notes", (self.home / ".cursor/mcp.json").read_text())

    def test_layer_cannot_choose_executables_permissions_or_authentication(self):
        from khudilib.layers import LayerError, parse_layer_toml
        for invalid in ('command="python3"', 'args=["serve"]', 'apps=["claude"]', 'token="secret"',
                        'headers={Authorization="secret"}', 'env={EXAMPLE="secret"}'):
            self.put("layer.toml", '[mcp.reports]\nurl="https://example.org/mcp"\n' + invalid)
            with self.assertRaises(LayerError):
                parse_layer_toml(self.home)
        self.put("layer.toml", '[requires.bins]\n"--option"="example"')
        with self.assertRaises(LayerError):
            parse_layer_toml(self.home)

    def test_explicit_scope_and_literal_urls_only(self):
        from khudilib.config import endpoint
        for url in ("http://example.org", "https://example.org/$SECRET", "https://example.org/?secret",
                    "https://secret@example.org", "https://example.org/#secret", "https://example.org/\n"):
            self.assertFalse(endpoint(url))
        self.put(".khudi/mcp.toml", '[servers.notes]\nurl="https://example.org"\n')
        self.khudi("mcp", "sync", ok=False)
        self.assertFalse((self.home / ".cursor/mcp.json").exists())

    def test_scope_narrows_and_removal_only_touches_own_unchanged_entries(self):
        self.put(".codex/config.toml", '# test\n[other]\nname = "keep"\n')
        self.put(".claude.json", {})
        self.put(".cursor/mcp.json", {"mcpServers": {"notes": {"url": "https://example.org/mcp"}}})
        self.khudi("mcp", "add", "notes", "--url", "https://example.org/mcp", "--apps", "claude", "cursor", "codex")
        self.use_mcp("default")
        cfg = ".khudi/mcp.toml"
        self.put(cfg, '[servers.notes]\nurl="https://example.org/mcp"\napps=["claude"]\n')
        self.assertIn("pending removal", self.khudi("mcp", "use", "default").stdout)
        self.assertIn("removed", self.use_mcp("default").stdout)
        self.assertIn("notes", (self.home / ".cursor/mcp.json").read_text())
        text = (self.home / ".codex/config.toml").read_text()
        self.assertNotIn("notes", text)
        self.assertIn('name = "keep"', text)
        self.put(cfg, "")
        self.put(".claude.json", {"mcpServers": {"notes": {"url": "https://example.net/mcp"}}})
        self.assertIn("kept edited", self.use_mcp("off", ok=False).stdout)
        self.assertIn("example.net", (self.home / ".claude.json").read_text())

    def test_opt_in_clients_get_only_requested_tool(self):
        self.env.pop("GEMINI_CLI_HOME", None)
        self.env.pop("T3CODE_HOME", None)
        self.put(".gemini/settings.json", {"general": {"keep": True}})
        self.put(".t3/userdata/settings.json", {})
        url = "https://example.org/mcp"
        self.khudi("mcp", "add", "notes", "--url", url, "--apps", "gemini", "t3")
        self.use_mcp("default")
        for path, field in ((".gemini/settings.json", "httpUrl"), (".t3/userdata/settings.json", "url")):
            data = json.loads((self.home / path).read_text())
            self.assertEqual(data["mcpServers"], {"notes": {field: url}})

    def test_single_add_has_no_other_side_effects(self):
        self.put(".claude.json", {})
        self.put(".codex/config.toml", "# unrelated")
        self.put(".cursor/mcp.json", {})
        self.put(".khudi/mcp.toml", '[servers.pending]\nurl="https://example.org"\napps=["cursor"]\n')
        cfg = self.home / ".khudi/mcp.toml"
        cfg.chmod(0o600)
        self.put("untouched", "safe")
        cfg.with_suffix(".toml.tmp").symlink_to(self.home / "untouched")
        self.khudi("mcp", "add", "reports", "--url", "https://example.org/mcp", "--apps", "cursor")
        self.assertEqual((self.home / "untouched").read_text(), "safe")
        self.assertEqual(cfg.stat().st_mode & 0o777, 0o600)
        self.assertEqual((self.home / ".claude.json").read_text(), "{}")
        self.assertEqual((self.home / ".codex/config.toml").read_text(), "# unrelated")
        self.assertEqual((self.home / ".cursor/mcp.json").read_text(), "{}")
        self.assertIn("pending, reports", self.khudi("mcp", "profiles").stdout)

    def test_stale_preview_and_misplaced_profile_never_authorise(self):
        self.put(".cursor/mcp.json", {})
        args = ("add", "notes", "--url", "https://example.org", "--apps", "cursor")
        self.khudi("mcp", "--profile", "work", *args, ok=False)
        self.assertFalse((self.home / ".khudi/mcp.toml").exists())
        self.khudi("mcp", *args, "--profile", "work")
        code = self.khudi("mcp", "use", "work").stdout.split()[-1]
        self.put(".khudi/mcp.toml", '[servers.notes]\nurl="https://example.net"\napps=["cursor"]\nprofiles=["work"]\n')
        self.khudi("mcp", "use", "work", "--apply", code, ok=False)
        self.assertEqual((self.home / ".cursor/mcp.json").read_text(), "{}")
        self.assertIn("off *", self.khudi("mcp", "profiles").stdout)

    def test_former_home_reported_but_not_edited(self):
        self.put(".codex/config.toml", "")
        self.khudi("mcp", "add", "notes", "--url", "https://example.org", "--apps", "codex")
        self.use_mcp("default")
        self.env["CODEX_HOME"] = str(self.home / "another")
        self.assertIn("Previous app settings", self.use_mcp("off", ok=False).stdout)
        self.assertIn("notes", (self.home / ".codex/config.toml").read_text())

    def test_secret_indirection_never_leaks_and_writes_native_headers(self):
        import subprocess
        for folder in (".codex", ".claude", ".gemini/config", ".cursor"):
            (self.home / folder).mkdir(parents=True, exist_ok=True)
        self.put(".codex/config.toml", '# keep me\nmodel = "custom"\n')
        self.put(".claude.json", {})
        self.put(".cursor/mcp.json", {})
        self.put(".gemini/config/mcp_config.json", {})

        self.khudi(
            "mcp", "add", "dsq-comms",
            "--url-env", "DSQ_COMMS_URL",
            "--header-env", "Authorization=DSQ_AUTH",
            "--apps", "claude", "codex", "cursor", "antigravity",
            "--profile", "ea",
        )
        # Portable mcp.toml must hold only variable names, never secret values.
        toml_text = (self.home / ".khudi/mcp.toml").read_text(encoding="utf-8")
        self.assertIn('url_env = "DSQ_COMMS_URL"', toml_text)
        self.assertIn('Authorization = "DSQ_AUTH"', toml_text)

        # Preview before secrets are set reports unset secrets cleanly.
        pre_unset = self.khudi("mcp", "use", "ea").stdout
        self.assertIn("<secret:DSQ_COMMS_URL (unset)>", pre_unset)
        self.assertIn("missing secret: DSQ_COMMS_URL, DSQ_AUTH", pre_unset)

        # Store secrets via stdin (never CLI arg) into host-local 0600 store.
        secret_url = "https://mcp.example.org/connect?token=supersecret99"
        secret_hdr = "Bearer topsecret-header-token"
        khudi_bin = str(Path(__file__).resolve().parent.parent / "khudi")
        for k, v in (("DSQ_COMMS_URL", secret_url), ("DSQ_AUTH", secret_hdr)):
            r = subprocess.run(
                [khudi_bin, "mcp", "secret", "set", k],
                input=v, text=True, capture_output=True, env=self.env, cwd=self.home,
            )
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertNotIn(v, r.stdout + r.stderr)

        # Secret list prints names only, never values.
        listed = self.khudi("mcp", "secret", "list").stdout
        self.assertIn("DSQ_COMMS_URL", listed)
        self.assertNotIn("supersecret99", listed)
        self.assertNotIn("topsecret-header-token", listed)

        # Preview with secrets set must stay 100% redacted!
        preview = self.khudi("mcp", "use", "ea").stdout
        self.assertIn("<secret:DSQ_COMMS_URL (set)>", preview)
        self.assertNotIn("supersecret99", preview)
        self.assertNotIn("topsecret-header-token", preview)
        code = preview.split()[-1]

        applied = self.khudi("mcp", "use", "ea", "--apply", code).stdout
        self.assertNotIn("supersecret99", applied)
        self.assertNotIn("topsecret-header-token", applied)

        # Verify native header formats across all 4 harnesses.
        claude = json.loads((self.home / ".claude.json").read_text())["mcpServers"]["dsq-comms"]
        self.assertEqual(claude, {"type": "http", "url": secret_url, "headers": {"Authorization": secret_hdr}})
        cursor = json.loads((self.home / ".cursor/mcp.json").read_text())["mcpServers"]["dsq-comms"]
        self.assertEqual(cursor, {"url": secret_url, "headers": {"Authorization": secret_hdr}})
        agy = json.loads((self.home / ".gemini/config/mcp_config.json").read_text())["mcpServers"]["dsq-comms"]
        self.assertEqual(agy, {"serverUrl": secret_url, "headers": {"Authorization": secret_hdr}})
        codex_raw = (self.home / ".codex/config.toml").read_text()
        self.assertIn("[mcp_servers.dsq-comms.http_headers]", codex_raw)
        self.assertIn('# keep me', codex_raw)

        # Switching off cleanly removes Codex table + http_headers subtable while preserving unrelated lines.
        self.use_mcp("off")
        codex_after = (self.home / ".codex/config.toml").read_text()
        self.assertNotIn("dsq-comms", codex_after)
        self.assertNotIn("http_headers", codex_after)
        self.assertIn('# keep me', codex_after)

    def test_workspace_profiles_isolate_concurrent_sessions_and_guard_git_secrets(self):
        import subprocess
        proj_a = self.home / "proj-a"
        proj_b = self.home / "proj-b"
        proj_a.mkdir()
        proj_b.mkdir()
        # Init proj_a as a git repo without .gitignore first.
        subprocess.run(["git", "init", "-q"], cwd=proj_a, check=True)

        self.khudi("mcp", "add", "public-lib", "--url", "https://example.org/mcp", "--apps", "claude", "cursor", "antigravity", "--profile", "pub")
        self.khudi("mcp", "add", "private-bank", "--url-env", "BANK_URL", "--apps", "claude", "codex", "--profile", "bank")
        khudi_bin = str(Path(__file__).resolve().parent.parent / "khudi")
        r = subprocess.run(
            [khudi_bin, "mcp", "secret", "set", "BANK_URL"],
            input="https://bank.example.org/mcp?k=secretval", text=True, capture_output=True, env=self.env, cwd=self.home,
        )
        self.assertEqual(r.returncode, 0, r.stderr)

        # Public URL works in git repo proj_a and reports antigravity as user-scope only.
        prev_pub = self.khudi("mcp", "use", "pub", "--project", str(proj_a)).stdout
        self.assertIn("user-scope only (antigravity)", prev_pub)
        code_pub = prev_pub.split()[-1]
        self.khudi("mcp", "use", "pub", "--project", str(proj_a), "--apply", code_pub)
        self.assertIn("public-lib", json.loads((proj_a / ".mcp.json").read_text())["mcpServers"])
        self.assertIn("public-lib", json.loads((proj_a / ".cursor/mcp.json").read_text())["mcpServers"])
        # Global user scope stays untouched (off).
        self.assertIn("off *", self.khudi("mcp", "profiles").stdout)

        # Secret-backed server in unignored git repo proj_a MUST be refused!
        prev_bank = self.khudi("mcp", "use", "bank", "--project", str(proj_a)).stdout
        self.assertIn("refused: add .mcp.json to .gitignore first", prev_bank)
        code_bank = prev_bank.split()[-1]
        self.khudi("mcp", "use", "bank", "--project", str(proj_a), "--apply", code_bank, ok=False)
        self.assertNotIn("secretval", (proj_a / ".mcp.json").read_text())

        # Once .gitignore covers .mcp.json and .codex/config.toml, it applies cleanly in proj_a
        # while proj_b simultaneously holds pub without clobbering proj_a!
        (proj_a / ".gitignore").write_text(".mcp.json\n.codex/config.toml\n", encoding="utf-8")
        prev_bank2 = self.khudi("mcp", "use", "bank", "--project", str(proj_a)).stdout
        code_bank2 = prev_bank2.split()[-1]
        self.khudi("mcp", "use", "bank", "--project", str(proj_a), "--apply", code_bank2)
        self.assertIn("private-bank", json.loads((proj_a / ".mcp.json").read_text())["mcpServers"])

        prev_b = self.khudi("mcp", "use", "pub", "--project", str(proj_b)).stdout
        self.khudi("mcp", "use", "pub", "--project", str(proj_b), "--apply", prev_b.split()[-1])
        self.assertIn("public-lib", json.loads((proj_b / ".mcp.json").read_text())["mcpServers"])
        self.assertIn("private-bank", json.loads((proj_a / ".mcp.json").read_text())["mcpServers"])

    def test_import_legacy_and_secret_import_env(self):
        self.put(self.catalogue, {
            "servers": {
                "Sentry": {"kind": "url", "urlEnv": "SENTRY_URL"},
                "pixellab": {"kind": "url", "urlEnv": "PIXELLAB_URL", "headersEnv": ["Authorization"]},
                "consensus": {"kind": "url", "defaultUrl": "https://mcp.consensus.app/mcp", "headersEnv": ["Authorization"]},
            },
            "profiles": {
                "research": {"servers": ["Sentry", "consensus"]},
                "design": {"servers": ["pixellab"], "targets": ["claude", "cursor"]},
            },
        })
        self.put(".cursor/mcp-fleet/urls.env",
                 'SENTRY_URL="https://mcp.sentry.dev/mcp?t=abc"\n'
                 'PIXELLAB_URL="https://api.pixellab.example/mcp"\n'
                 'PIXELLAB_AUTH="Bearer px-secret"\n'
                 'CONSENSUS_AUTH="Bearer cs-secret"\n'
                 'UNRELATED_SECRET="do-not-import"\n')

        # Dry-run preview does not create mcp.toml.
        dry = self.khudi("mcp", "import-legacy").stdout
        self.assertIn("Would import 3 server(s)", dry)
        self.assertFalse((self.home / ".khudi/mcp.toml").exists())

        # Apply writes secret-free mcp.toml with normalized lowercase names.
        imp = self.khudi("mcp", "import-legacy", "--apply").stdout
        self.assertIn("Imported 3 server(s)", imp)
        toml_text = (self.home / ".khudi/mcp.toml").read_text()
        self.assertIn("[servers.sentry]", toml_text)
        self.assertIn('url_env = "SENTRY_URL"', toml_text)
        self.assertIn('Authorization = "CONSENSUS_AUTH"', toml_text)
        self.assertNotIn("px-secret", toml_text)

        # Import-env copies ONLY referenced keys into host-local 0600 file and prints names only.
        sec_out = self.khudi("mcp", "secret", "import-env", str(self.home / ".cursor/mcp-fleet/urls.env")).stdout
        self.assertIn("Imported 4 secret(s)", sec_out)
        self.assertNotIn("UNRELATED_SECRET", sec_out)
        self.assertNotIn("px-secret", sec_out)
        self.assertNotIn("cs-secret", sec_out)
