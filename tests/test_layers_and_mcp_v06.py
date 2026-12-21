"""Unit tests for v0.6.0 Spacemacs + Nix layer system, Layer Hub UI routes, and 6-tool TDQS MCP."""
from __future__ import annotations

import functools
import json
import os
from isolated_env import isolated_env
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from khudilib.layers import LayerError, _load_manifest, add_layer, parse_layer_toml  # noqa: E402
from khudilib.names import CORE_SKILLS  # noqa: E402
from khudilib.mcp import handle_request  # noqa: E402
from khudilib.server import KhudiUIHandler  # noqa: E402


def _make_sample_layer(root: Path, *, missing_bin: str | None = None) -> Path:
    ldir = root / "sample-layer"
    (ldir / "skills" / "household-chef").mkdir(parents=True)
    (ldir / "stubs").mkdir()
    (ldir / "ui").mkdir()
    bins_line = f'bins = ["{missing_bin}"]' if missing_bin else "bins = []"
    nix_line = f'nix_pkgs = ["{missing_bin}"]' if missing_bin else "nix_pkgs = []"
    (ldir / "pack.toml").write_text(
        f"""[layer]
name = "sample-layer"
version = "0.1.0"
description = "Test layer."

[requires]
{bins_line}
{nix_line}

[ui]
title = "Sample Layer"
badge = "Test Layer"
description = "Sample card."
""",
        encoding="utf-8",
    )
    (ldir / "skills" / "household-chef" / "SKILL.md").write_text(
        "---\nname: household-chef\ndescription: Batch meal test.\n---\n# Household Chef\nOriginal layer skill.\n",
        encoding="utf-8",
    )
    (ldir / "stubs" / "layer-note.md").write_text("# Layer Note\n", encoding="utf-8")
    (ldir / "ui" / "index.html").write_text("<html><body><h1>Sample Layer UI</h1></body></html>\n", encoding="utf-8")
    return ldir


class TestLayersAndMCPv06(unittest.TestCase):
    def test_stdio_setup_switches_this_session_unless_pinned(self) -> None:
        calls = [("khudi_init", {"profile": "work", "sync_harnesses": False}), ("khudi_status", {})]
        lines = "".join(json.dumps({"jsonrpc": "2.0", "id": i, "method": "tools/call",
                                   "params": {"name": name, "arguments": args}}) + "\n"
                        for i, (name, args) in enumerate(calls, 1))
        for flags, expected in (([], "work"), (["--profile", "default"], "default")):
            with tempfile.TemporaryDirectory() as home:
                env = {"HOME": home, "KHUDI_HOME": str(Path(home) / ".khudi"), "PATH": os.environ["PATH"], "KHUDI_NO_UPDATE_CHECK": "1"}
                result = subprocess.run([sys.executable, str(REPO_ROOT / "khudi"), "mcp", *flags],
                                        env=env, input=lines, capture_output=True, text=True, check=True, timeout=30)
                setup, status = [json.loads(line)["result"] for line in result.stdout.splitlines()]
                self.assertEqual(setup["isError"], bool(flags))
                self.assertIn(f"profile '{expected}'", status["content"][0]["text"])

    def test_layer_add_override_doctor_ui_and_symmetric_remove(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-v06-") as tmp:
            t = Path(tmp)
            home = t / "home"
            home.mkdir()
            (home / ".claude").mkdir()
            ldir = _make_sample_layer(t, missing_bin="khudi-nonexistent-test-bin-xyz")
            env = {
                **isolated_env(),
                "HOME": str(home),
                "KHUDI_HOME": str(home / ".khudi"),
                "XDG_DATA_HOME": str(home / ".local/share"),
                "KHUDI_NO_UPDATE_CHECK": "1",
            }

            subprocess.run([str(REPO_ROOT / "khudi"), "init"], env=env, check=True, capture_output=True, timeout=20)
            r_add = subprocess.run(
                [str(REPO_ROOT / "khudi"), "layer", "add", str(ldir)],
                env=env,
                check=True,
                capture_output=True,
                text=True,
                timeout=20,
            )
            self.assertIn("household-chef", r_add.stdout)
            self.assertIn("needs 'khudi-nonexistent-test-bin-xyz'", r_add.stdout)
            self.assertIn("/layers/sample-layer/", r_add.stdout)

            brain = home / ".khudi/profiles/default/brain"
            self.assertTrue((brain / "layer-note.md").is_file())
            self.assertTrue((home / ".claude/skills/household-chef/SKILL.md").is_file())

            # Brain/skills overrides layer skill cleanly
            ov = brain / "skills" / "household-chef"
            ov.mkdir(parents=True)
            (ov / "SKILL.md").write_text("---\nname: household-chef\n---\nUser override wins.\n", encoding="utf-8")
            subprocess.run([str(REPO_ROOT / "khudi"), "sync"], env=env, check=True, capture_output=True, timeout=20)
            self.assertIn("User override wins", (home / ".claude/skills/khudi-household-chef/SKILL.md").read_text(encoding="utf-8"))

            r_doc = subprocess.run(
                [str(REPO_ROOT / "khudi"), "doctor"],
                env=env,
                check=True,
                capture_output=True,
                text=True,
                timeout=20,
            )
            base_count = len(CORE_SKILLS)
            self.assertIn(f"Skills: {base_count + 1} active", r_doc.stdout)
            self.assertIn("missing bin 'khudi-nonexistent-test-bin-xyz'", r_doc.stdout)

            # Verify live Hub UI exposes /api/hub.json card + /layers/sample-layer/ + blocks path traversal
            prev_kh = os.environ.get("KHUDI_HOME")
            os.environ["KHUDI_HOME"] = str(home / ".khudi")
            try:
                handler = functools.partial(KhudiUIHandler, brain_dir=brain, prof_cfg={})
                srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
                port = srv.server_address[1]
                th = threading.Thread(target=srv.serve_forever, daemon=True)
                th.start()
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/hub.json", timeout=5) as resp:
                        apps = json.loads(resp.read().decode("utf-8"))["apps"]
                        self.assertIn("layer-sample-layer", [a["slug"] for a in apps])
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/layers/sample-layer/", timeout=5) as resp:
                        self.assertEqual(resp.status, 200)
                        self.assertIn("Sample Layer UI", resp.read().decode("utf-8"))
                    with self.assertRaises(urllib.error.HTTPError) as err:
                        urllib.request.urlopen(f"http://127.0.0.1:{port}/layers/sample-layer/../../pack.toml", timeout=5)
                    self.assertEqual(err.exception.code, 404)
                finally:
                    srv.shutdown()
                    srv.server_close()
                    th.join(timeout=2)
            finally:
                if prev_kh is None:
                    os.environ.pop("KHUDI_HOME", None)
                else:
                    os.environ["KHUDI_HOME"] = prev_kh

            # Symmetric removal using exact spec (without touching brain/ or user override)
            (ov / "SKILL.md").unlink()
            ov.rmdir()
            r_rem = subprocess.run(
                [str(REPO_ROOT / "khudi"), "layer", "remove", str(ldir)],
                env=env,
                check=True,
                capture_output=True,
                text=True,
                timeout=20,
            )
            self.assertIn("is off", r_rem.stdout)
            self.assertFalse((home / ".claude/skills/household-chef").exists())
            self.assertTrue((brain / "layer-note.md").is_file())

    def test_mcp_six_tools_init_append_supersede_lint_status(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-mcp6-") as tmp:
            t = Path(tmp)
            prev_kh = os.environ.get("KHUDI_HOME")
            prev_state = os.environ.get("KHUDI_STATE")
            os.environ["KHUDI_HOME"] = str(t / ".khudi")
            os.environ["KHUDI_STATE"] = str(t / "baseline.json")
            try:
                brain = t / ".khudi/profiles/default/brain"
                db = t / ".khudi/profiles/default/khudi.sqlite"

                st0 = handle_request(
                    {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "khudi_status", "arguments": {}}},
                    brain_dir=brain,
                    db_path=db,
                    prof_cfg={},
                )
                self.assertIn("initialised: False", st0["result"]["content"][0]["text"])

                r_init = handle_request(
                    {
                        "jsonrpc": "2.0",
                        "id": 2,
                        "method": "tools/call",
                        "params": {"name": "khudi_init", "arguments": {"sync_harnesses": False}},
                    },
                    brain_dir=brain,
                    db_path=db,
                    prof_cfg={},
                )
                self.assertFalse(r_init["result"]["isError"])
                self.assertIn("Initialised Khudi", r_init["result"]["content"][0]["text"])

                entry1 = (
                    "### 2026-10-01-short-bullets · Keep weekly digests concise\n"
                    "meta: rule · task: comms · lanes: all · tags: clarity · people: — · status: active\n"
                    "by: builder · source: chat turn 1 · supersedes: —\n"
                    '> "Keep digests under five bullets" — User\n'
                    "**Call:** Cap weekly summaries at five bullets.\n"
                    "**Read:** *Builder's read, interpretation, not the user's words.* Concise bullets win."
                )
                r_app = handle_request(
                    {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "khudi_append", "arguments": {"entry": entry1}}},
                    brain_dir=brain,
                    db_path=db,
                    prof_cfg={},
                )
                self.assertFalse(r_app["result"]["isError"], msg=r_app)

                entry2 = (
                    "### 2026-10-02-short-bullets-v2 · Three bullets max for digests\n"
                    "meta: rule · task: comms · lanes: all · tags: clarity · people: — · status: active\n"
                    "by: builder · source: chat turn 5 · supersedes: 2026-10-01-short-bullets\n"
                    '> "Actually three bullets max" — User\n'
                    "**Call:** Tightened weekly summaries to three bullets.\n"
                    "**Read:** *Builder's read, interpretation, not the user's words.* Tighter cap requested."
                )
                r_sup = handle_request(
                    {
                        "jsonrpc": "2.0",
                        "id": 4,
                        "method": "tools/call",
                        "params": {
                            "name": "khudi_supersede",
                            "arguments": {"target_id": "2026-10-01-short-bullets", "replacement_entry": entry2},
                        },
                    },
                    brain_dir=brain,
                    db_path=db,
                    prof_cfg={},
                )
                self.assertFalse(r_sup["result"]["isError"], msg=r_sup)
                self.assertIn("superseded: 2026-10-01-short-bullets", r_sup["result"]["content"][0]["text"])
                self.assertIn("appended replacement: 2026-10-02-short-bullets-v2", r_sup["result"]["content"][0]["text"])

                # File new active ID in index.md (as Dreaming/index step does), then verify lint passes cleanly
                idx_file = brain / "index.md"
                idx_file.write_text(
                    idx_file.read_text(encoding="utf-8") + "\n- **clarity**: 2026-10-02-short-bullets-v2\n",
                    encoding="utf-8",
                )

                r_lint = handle_request(
                    {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "khudi_lint", "arguments": {}}},
                    brain_dir=brain,
                    db_path=db,
                    prof_cfg={},
                )
                self.assertFalse(r_lint["result"]["isError"], msg=r_lint)
                self.assertIn("clean", r_lint["result"]["content"][0]["text"])

                # Also verify `khudi lint --dir <layer> --leaks-only` works on layer trees without log.md
                ldir = _make_sample_layer(t)
                r_clean = subprocess.run(
                    [str(REPO_ROOT / "khudi"), "lint", "--dir", str(ldir), "--leaks-only"],
                    capture_output=True,
                    text=True,
                    timeout=20,
                )
                self.assertEqual(r_clean.returncode, 0, msg=r_clean.stdout + r_clean.stderr)
                (ldir / "stubs" / "leak.md").write_text("Contact private.person@example.org for key\n", encoding="utf-8")
                r_dirty = subprocess.run(
                    [str(REPO_ROOT / "khudi"), "lint", "--dir", str(ldir), "--leaks-only"],
                    capture_output=True,
                    text=True,
                    timeout=20,
                )
                self.assertEqual(r_dirty.returncode, 1)
                self.assertIn("email address found", r_dirty.stdout)

                r_hyd = handle_request(
                    {"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "khudi_hydrate", "arguments": {"query": "weekly digests bullets"}}},
                    brain_dir=brain,
                    db_path=db,
                    prof_cfg={},
                )
                txt = r_hyd["result"]["content"][0]["text"]
                self.assertIn("2026-10-02-short-bullets-v2", txt)
                self.assertNotIn("2026-10-01-short-bullets ·", txt)
            finally:
                if prev_kh is None:
                    os.environ.pop("KHUDI_HOME", None)
                else:
                    os.environ["KHUDI_HOME"] = prev_kh
                if prev_state is None:
                    os.environ.pop("KHUDI_STATE", None)
                else:
                    os.environ["KHUDI_STATE"] = prev_state

    def test_layers_hardening_errors_and_backup_non_git_dir(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-layh-") as tmp:
            t = Path(tmp)
            khome = t / ".khudi"
            khome.mkdir()
            prev_kh = os.environ.get("KHUDI_HOME")
            os.environ["KHUDI_HOME"] = str(khome)
            try:
                # Corrupt khudi.lock raises LayerError rather than silently returning []
                (khome / "khudi.lock").write_text("{corrupt json", encoding="utf-8")
                with self.assertRaises(LayerError):
                    _load_manifest()
                (khome / "khudi.lock").unlink()

                # Corrupt pack.toml raises LayerError rather than silently returning defaults
                bad_layer = t / "bad-layer"
                bad_layer.mkdir()
                (bad_layer / "pack.toml").write_text("not = [unterminated", encoding="utf-8")
                with self.assertRaises(LayerError):
                    parse_layer_toml(bad_layer)

                # Non-git directory at layers_root() / slug is backed up to .bak-<ts> on add_layer
                seed_repo = _make_sample_layer(t)
                subprocess.run(["git", "init", "-b", "main", str(seed_repo)], check=True, capture_output=True)
                subprocess.run(["git", "-C", str(seed_repo), "config", "user.email", "test@example.com"], check=True)
                subprocess.run(["git", "-C", str(seed_repo), "config", "user.name", "Tester"], check=True)
                subprocess.run(["git", "-C", str(seed_repo), "add", "."], check=True)
                subprocess.run(["git", "-C", str(seed_repo), "commit", "-m", "init"], check=True, capture_output=True)

                existing_dest = khome / "layers" / "sample-layer"
                existing_dest.mkdir(parents=True)
                (existing_dest / "user-keep.txt").write_text("do not delete me\n", encoding="utf-8")

                add_layer(f"file://{seed_repo}")
                backups = list((khome / "layers").glob("sample-layer.bak-*"))
                self.assertEqual(len(backups), 1)
                self.assertEqual((backups[0] / "user-keep.txt").read_text(encoding="utf-8"), "do not delete me\n")
                self.assertTrue((existing_dest / ".git").is_dir())
            finally:
                if prev_kh is None:
                    os.environ.pop("KHUDI_HOME", None)
                else:
                    os.environ["KHUDI_HOME"] = prev_kh

    def test_mcp_tools_resources_prompts_and_error_recovery(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-mcp15-") as tmp:
            t = Path(tmp)
            prev_kh = os.environ.get("KHUDI_HOME")
            prev_state = os.environ.get("KHUDI_STATE")
            os.environ["KHUDI_HOME"] = str(t / ".khudi")
            os.environ["KHUDI_STATE"] = str(t / "baseline.json")
            try:
                brain = t / ".khudi/profiles/studio/brain"
                db = t / ".khudi/profiles/studio/khudi.sqlite"

                def rpc(req: dict) -> dict:
                    resp = handle_request(req, brain_dir=brain, db_path=db, prof_cfg={}, profile_name="studio")
                    assert resp is not None
                    return resp

                def call(name: str, args: dict | object) -> dict:
                    return rpc({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": args}})["result"]

                # 1. Protocol version negotiation + capabilities + instructions
                init_2025 = rpc({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26"}})["result"]
                self.assertEqual(init_2025["protocolVersion"], "2025-03-26")
                self.assertIn("resources", init_2025["capabilities"])
                self.assertIn("prompts", init_2025["capabilities"])
                self.assertIn("khudi_hydrate", init_2025["instructions"])

                init_fallback = rpc({"jsonrpc": "2.0", "id": 2, "method": "initialize", "params": {"protocolVersion": "1999-01-01"}})["result"]
                self.assertEqual(init_fallback["protocolVersion"], "2025-11-25")
                for revision in ("2024-11-05", "2025-06-18", "2025-11-25"):
                    init = rpc({"jsonrpc": "2.0", "id": 2, "method": "initialize", "params": {"protocolVersion": revision}})
                    self.assertEqual(init["result"]["protocolVersion"], revision)

                # 2. Invalid arguments recovery + uninitialised lint/resource checks
                bad_args = call("khudi_status", ["not", "a", "dict"])
                self.assertTrue(bad_args["isError"])
                self.assertIn("expected a JSON object", bad_args["content"][0]["text"])

                lint_uninit = call("khudi_lint", {})
                self.assertTrue(lint_uninit["isError"])
                self.assertIn("Call khudi_init first", lint_uninit["content"][0]["text"])

                res_uninit = rpc({"jsonrpc": "2.0", "id": 3, "method": "resources/read", "params": {"uri": "khudi://brain/wisdom"}})["result"]
                self.assertIn("not initialised yet", res_uninit["contents"][0]["text"])

                # 3. Profile propagation in status & init
                st0 = call("khudi_status", {})
                self.assertIn("profile 'studio'", st0["content"][0]["text"])
                init_res = call("khudi_init", {"sync_harnesses": False, "layers": ["people", "day"]})
                self.assertFalse(init_res["isError"])
                self.assertIn("profile 'studio'", init_res["content"][0]["text"])

                # Lint warnings return isError=False with structured count (distinguished from uninitialised)
                original = (brain / "WISDOM.md").read_bytes()
                (brain / "WISDOM.md").write_text("# Wisdom\n- Broken cite (2026-99-99-missing-id)\n", encoding="utf-8")
                lint_warn = call("khudi_lint", {})
                self.assertFalse(lint_warn["isError"], msg=lint_warn)
                self.assertIn("warning(s)", lint_warn["content"][0]["text"])
                self.assertTrue(call("khudi_dream", {"action": "mark_done"})["isError"])
                (brain / "WISDOM.md").write_bytes(original)

                # 4. khudi_brain_read: allowlist, tail_lines, entry_id, path traversal blocked
                rd_ok = call("khudi_brain_read", {"file": "log.md", "tail_lines": 5})
                self.assertFalse(rd_ok["isError"])
                self.assertIn("last", rd_ok["content"][0]["text"])
                rd_bad = call("khudi_brain_read", {"file": "../khudi.toml"})
                self.assertTrue(rd_bad["isError"])
                self.assertIn("not allowed", rd_bad["content"][0]["text"])

                # 5. khudi_open_loops: add, list, update, close
                ol_add = call("khudi_open_loops", {"action": "add", "status": "BUY", "what": "Oat milk", "who_qty": "2L", "next_action": "Grab on walk"})
                self.assertFalse(ol_add["isError"], msg=ol_add)
                ol_list = call("khudi_open_loops", {"action": "list"})
                self.assertIn("[BUY] Oat milk", ol_list["content"][0]["text"])
                ol_upd = call("khudi_open_loops", {"action": "update", "what": "Oat milk", "status": "WAIT", "next_action": "Waiting on delivery"})
                self.assertFalse(ol_upd["isError"], msg=ol_upd)
                ol_close = call("khudi_open_loops", {"action": "close", "what": "Oat milk", "outcome": "Bought 2L"})
                self.assertFalse(ol_close["isError"], msg=ol_close)
                ol_done = call("khudi_open_loops", {"action": "list", "include_done": True})
                self.assertIn("Bought 2L", ol_done["content"][0]["text"])

                # 6. khudi_dream: status, handback (preserves last_success), mark_done (clears handback)
                dr0 = json.loads(call("khudi_dream", {"action": "status"})["content"][0]["text"])
                self.assertIn("due", dr0)
                dr_hb = json.loads(call("khudi_dream", {"action": "handback", "reason": "waiting on transcript"})["content"][0]["text"])
                self.assertIsNone(dr_hb["last_success"])
                self.assertEqual(dr_hb["handed_back"]["reason"], "waiting on transcript")
                dr_done = json.loads(call("khudi_dream", {"action": "mark_done", "cutoff": "2026-10-10", "summary": "consolidated 3 entries"})["content"][0]["text"])
                self.assertIsNotNone(dr_done["last_success"])
                self.assertIsNone(dr_done["handed_back"])

                # 7. Codex 4 tools: record, query, proof_stage, privacy
                self.assertFalse(call("khudi_people_record", {"action": "init"})["isError"])
                no_src = call("khudi_people_record", {"action": "person", "name": "No Source"})
                self.assertTrue(no_src["isError"])
                self.assertFalse(call("khudi_people_record", {"action": "org", "name": "Harbour Lab", "source": "user-said"})["isError"])
                self.assertFalse(call("khudi_people_record", {"action": "person", "name": "Maya Lin", "org": "Harbour Lab", "title": "Lead", "warmth": 2, "source": "user-said"})["isError"])
                self.assertFalse(call("khudi_people_record", {"action": "person", "name": "Maya L.", "source": "user-said"})["isError"])
                self.assertFalse(call("khudi_people_record", {"action": "room", "name": "Civic Salon", "door_status": "invited", "source": "user-said"})["isError"])
                self.assertFalse(call("khudi_people_record", {"action": "edge", "src": "self", "dst": "Maya Lin", "edge_type": "knows", "source": "user-said"})["isError"])
                self.assertFalse(call("khudi_people_record", {"action": "touch", "person": "Maya Lin", "channel": "coffee", "summary": "Chatted about tools", "source": "user-said"})["isError"])

                brief = json.loads(call("khudi_people_query", {"action": "brief", "target": "Maya Lin"})["content"][0]["text"])
                self.assertEqual(brief["person"]["name"], "Maya Lin")
                intro = json.loads(call("khudi_people_query", {"action": "intro", "target": "Maya Lin"})["content"][0]["text"])
                self.assertEqual(len(intro["paths"]), 1)
                gaps = json.loads(call("khudi_people_query", {"action": "gaps"})["content"][0]["text"])
                self.assertGreaterEqual(gaps["count"], 1)
                summary = json.loads(call("khudi_people_query", {"action": "summary"})["content"][0]["text"])
                self.assertTrue(summary["present"])
                self.assertGreaterEqual(summary["counts"]["people"], 2)

                p_add = json.loads(call("khudi_people_proof_stage", {"action": "proof_add", "title": "Demo", "evidence_ref": "https://example.org/demo", "entity": "Maya Lin", "source": "user-said"})["content"][0]["text"])
                self.assertFalse(call("khudi_people_proof_stage", {"action": "proof_verify", "proof_id": p_add["proof_id"], "source": "user-said"})["isError"])
                st_set = json.loads(call("khudi_people_proof_stage", {"action": "stage_set", "person": "Maya Lin", "stage": "met", "source": "user-said"})["content"][0]["text"])
                self.assertEqual(st_set["status"], "candidate")
                st_conf = json.loads(call("khudi_people_proof_stage", {"action": "stage_confirm", "hist_id": st_set["hist_id"], "source": "user-said"})["content"][0]["text"])
                self.assertEqual(st_conf["status"], "confirmed")
                snap = json.loads(call("khudi_people_proof_stage", {"action": "snapshot"})["content"][0]["text"])
                self.assertEqual(snap["quick_check"], "ok")

                mrg = json.loads(call("khudi_people_privacy", {"action": "merge", "keep": "Maya Lin", "drop": "Maya L.", "source": "user-said"})["content"][0]["text"])
                self.assertEqual(mrg["kept"], "Maya Lin")
                dnc = json.loads(call("khudi_people_privacy", {"action": "dnc_add", "kind": "name", "value": "Blocked Person"})["content"][0]["text"])
                self.assertEqual(dnc["action"], "dnc_add")
                dnc_chk = json.loads(call("khudi_people_query", {"action": "dnc_check", "name": "Blocked Person"})["content"][0]["text"])
                self.assertTrue(dnc_chk["suppressed"])
                blocked_add = call("khudi_people_record", {"action": "person", "name": "Blocked Person", "source": "user-said"})
                self.assertTrue(blocked_add["isError"])
                fgt = json.loads(call("khudi_people_privacy", {"action": "forget", "target": "Maya Lin"})["content"][0]["text"])
                self.assertEqual(fgt["forgotten"], "Maya Lin")

                # 8. status, with the full checks
                full = call("khudi_status", {"full": True})["content"][0]["text"]
                self.assertIn("SQLite FTS5", full)
                self.assertIn("active skills:", full)

                # 9. Resources list/read
                rlist = rpc({"jsonrpc": "2.0", "id": 10, "method": "resources/list"})["result"]["resources"]
                self.assertEqual(len(rlist), 6)
                rstat = rpc({"jsonrpc": "2.0", "id": 11, "method": "resources/read", "params": {"uri": "khudi://status"}})["result"]
                stat_json = json.loads(rstat["contents"][0]["text"])
                self.assertTrue(stat_json["initialised"])
                self.assertEqual(stat_json["profile"], "studio")
                rlps = rpc({"jsonrpc": "2.0", "id": 12, "method": "resources/read", "params": {"uri": "khudi://brain/open-loops"}})["result"]
                self.assertIn("Bought 2L", rlps["contents"][0]["text"])
                runk = rpc({"jsonrpc": "2.0", "id": 13, "method": "resources/read", "params": {"uri": "khudi://nope"}})
                self.assertEqual(runk["error"]["code"], -32602)

                # 10. Prompts list/get
                plist = rpc({"jsonrpc": "2.0", "id": 14, "method": "prompts/list"})["result"]["prompts"]
                self.assertEqual([p["name"] for p in plist], ["khudi_onboarding", "khudi_morning_brief", "khudi_dreaming_pass", "khudi_people_pre_room", "khudi_improve_skill"])
                p_pre = rpc({"jsonrpc": "2.0", "id": 15, "method": "prompts/get", "params": {"name": "khudi_people_pre_room", "arguments": {"target": "Sam Example"}}})["result"]
                self.assertIn("Sam Example", p_pre["messages"][0]["content"]["text"])
                p_miss = rpc({"jsonrpc": "2.0", "id": 16, "method": "prompts/get", "params": {"name": "khudi_people_pre_room", "arguments": {}}})
                self.assertEqual(p_miss["error"]["code"], -32602)
            finally:
                if prev_kh is None:
                    os.environ.pop("KHUDI_HOME", None)
                else:
                    os.environ["KHUDI_HOME"] = prev_kh
                if prev_state is None:
                    os.environ.pop("KHUDI_STATE", None)
                else:
                    os.environ["KHUDI_STATE"] = prev_state


if __name__ == "__main__":
    unittest.main()
