"""Unit tests for khudi init, sync, import, doctor, and Hub UI HTTP server."""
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
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from khudilib.names import BUNDLED_LAYERS, CORE_SKILLS  # noqa: E402
from khudilib.importer import import_history  # noqa: E402
from khudilib.server import KhudiUIHandler  # noqa: E402
from khudilib.updater import apply_update, check_update  # noqa: E402


class TestCLIInitImportAndUI(unittest.TestCase):
    def test_init_sync_doctor_with_isolated_home(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-home-") as tmp:
            home = Path(tmp)
            # Simulate installed harnesses in fake HOME
            (home / ".claude").mkdir()
            (home / ".gemini" / "antigravity").mkdir(parents=True)
            env = {
                **isolated_env(),
                "HOME": str(home),
                "KHUDI_HOME": str(home / ".khudi"),
                "XDG_DATA_HOME": str(home / ".local/share"),
                "KHUDI_NO_UPDATE_CHECK": "1",
            }

            r_init = subprocess.run(
                [str(REPO_ROOT / "khudi"), "init", "--profile", "studio", "--all"],
                capture_output=True,
                text=True,
                env=env,
                timeout=20,
            )
            self.assertEqual(r_init.returncode, 0, msg=r_init.stdout + r_init.stderr)

            brain = home / ".khudi/profiles/studio/brain"
            for f in ("WISDOM.md", "playbooks.md", "log.md", "index.md", "dreams.md", "people.md", "week-ahead.md", "open-loops.md"):
                self.assertTrue((brain / f).exists(), msg=f"missing {f}")

            self.assertTrue((home / ".khudi/khudi.toml").exists())
            self.assertTrue((home / ".claude/skills/khudi-remember/SKILL.md").exists())
            self.assertTrue((home / ".gemini/config/skills/khudi-dream/SKILL.md").exists())
            self.assertTrue((home / ".gemini/antigravity/skills/khudi-dream/SKILL.md").exists())
            self.assertTrue((home / ".gemini/antigravity/skills/khudi-inbox/SKILL.md").exists())

            # Fresh initialized brain must lint cleanly (exit 0)
            r_lint = subprocess.run(
                [str(REPO_ROOT / "khudi"), "lint", "--profile", "studio"],
                capture_output=True,
                text=True,
                env=env,
                timeout=20,
            )
            self.assertEqual(r_lint.returncode, 0, msg=r_lint.stdout + r_lint.stderr)

            # Sync should succeed without touching brain/
            (brain / "people.md").write_text("# Custom note\n", encoding="utf-8")
            r_sync = subprocess.run(
                [str(REPO_ROOT / "khudi"), "sync", "--profile", "studio"],
                capture_output=True,
                text=True,
                env=env,
                timeout=20,
            )
            self.assertEqual(r_sync.returncode, 0, msg=r_sync.stdout + r_sync.stderr)
            self.assertEqual((brain / "people.md").read_text(encoding="utf-8"), "# Custom note\n")

            base_count = len(CORE_SKILLS) + sum(len(x) for x in BUNDLED_LAYERS.values())
            r_doc = subprocess.run(
                [str(REPO_ROOT / "khudi"), "doctor", "--profile", "studio"],
                capture_output=True,
                text=True,
                env=env,
                timeout=20,
            )
            self.assertEqual(r_doc.returncode, 0, msg=r_doc.stdout + r_doc.stderr)
            self.assertIn("SQLite FTS5", r_doc.stdout)
            self.assertIn("Claude Code", r_doc.stdout)
            self.assertIn(f"Skills: {base_count} active", r_doc.stdout)

            # Layer 2 overrides and custom skills in brain/skills/ win over Layer 1 cleanly
            override_dir = brain / "skills" / "write"
            override_dir.mkdir(parents=True)
            (override_dir / "SKILL.md").write_text("---\nname: write\n---\nUser custom override body.\n", encoding="utf-8")
            custom_dir = brain / "skills" / "my-cooking"
            custom_dir.mkdir(parents=True)
            (custom_dir / "SKILL.md").write_text("---\nname: my-cooking\n---\nPersonal pantry skill.\n", encoding="utf-8")

            r_sync2 = subprocess.run(
                [str(REPO_ROOT / "khudi"), "sync", "--profile", "studio"],
                capture_output=True,
                text=True,
                env=env,
                timeout=20,
            )
            self.assertEqual(r_sync2.returncode, 0, msg=r_sync2.stdout + r_sync2.stderr)
            self.assertIn("User custom override body", (home / ".claude/skills/khudi-write/SKILL.md").read_text(encoding="utf-8"))
            self.assertTrue((home / ".claude/skills/khudi-my-cooking/SKILL.md").exists())
            self.assertNotIn("User custom override body", (REPO_ROOT / "layers/writing/skills/write/SKILL.md").read_text(encoding="utf-8"))

            r_doc2 = subprocess.run(
                [str(REPO_ROOT / "khudi"), "doctor", "--profile", "studio"],
                capture_output=True,
                text=True,
                env=env,
                timeout=20,
            )
            self.assertEqual(r_doc2.returncode, 0, msg=r_doc2.stdout + r_doc2.stderr)
            self.assertIn(f"Skills: {base_count + 1} active ({len(BUNDLED_LAYERS)} layer(s); 2 in brain/skills/)", r_doc2.stdout)

    def test_import_chatgpt_claude_and_markdown(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-imp-") as tmp:
            t = Path(tmp)

            chatgpt_json = t / "chatgpt.json"
            chatgpt_json.write_text(
                json.dumps([
                    {
                        "title": "Writing taste",
                        "create_time": 1700000000,
                        "current_node": "n2",
                        "mapping": {
                            "n1": {
                                "parent": None,
                                "message": {
                                    "author": {"role": "user"},
                                    "content": {"parts": ["Always keep my emails short and never use em dashes. My key is sk-1234567890abcdef123456"]},
                                },
                            },
                            "n2": {
                                "parent": "n1",
                                "message": {
                                    "author": {"role": "assistant"},
                                    "content": {"parts": ["Got it."]},
                                },
                            },
                        },
                    }
                ]),
                encoding="utf-8",
            )
            out1 = t / "out-chatgpt.md"
            st1 = import_history(chatgpt_json, out1)
            self.assertEqual(st1["conversations"], 1)
            self.assertEqual(st1["candidate_cues"], 1)
            txt1 = out1.read_text(encoding="utf-8")
            self.assertIn("never use em dashes", txt1)
            self.assertNotIn("sk-1234567890abcdef123456", txt1)
            self.assertIn("[REDACTED-SECRET]", txt1)

            claude_json = t / "claude.json"
            claude_json.write_text(
                json.dumps([
                    {
                        "name": "Grocery habits",
                        "created_at": "2026-05-01T10:00:00Z",
                        "chat_messages": [
                            {"sender": "human", "text": "I always batch cook dried chickpeas in a pressure cooker."},
                            {"sender": "assistant", "text": "Noted!"},
                        ],
                    }
                ]),
                encoding="utf-8",
            )
            out2 = t / "out-claude.md"
            st2 = import_history(claude_json, out2)
            self.assertEqual(st2["conversations"], 1)
            self.assertIn("pressure cooker", out2.read_text(encoding="utf-8"))

            notes_dir = t / "notes"
            notes_dir.mkdir()
            (notes_dir / "prefs.md").write_text("Prefer British English.\n", encoding="utf-8")
            out3 = t / "out-md.md"
            st3 = import_history(notes_dir, out3)
            self.assertEqual(st3["markdown_files"], 1)
            self.assertIn("British English", out3.read_text(encoding="utf-8"))

    def test_hub_ui_server_endpoints(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-ui-") as tmp:
            # The Hub resolves installed layers through KHUDI_HOME, independently of brain_dir.
            config = mock.patch.dict(os.environ, {"KHUDI_HOME": str(Path(tmp) / ".khudi")})
            config.start()
            self.addCleanup(config.stop)
            brain = Path(tmp) / "brain"
            brain.mkdir()
            for f in ("WISDOM.md", "playbooks.md", "log.md", "index.md", "dreams.md"):
                (brain / f).write_text((REPO_ROOT / "stubs" / f).read_text(encoding="utf-8"), encoding="utf-8")

            handler = functools.partial(KhudiUIHandler, brain_dir=brain, prof_cfg={})
            srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
            port = srv.server_address[1]
            thread = threading.Thread(target=srv.serve_forever, daemon=True)
            thread.start()
            try:
                # Root `/` is now the genuine Hub launcher; `/wisdoms/` hosts Two-Voice Wisdoms
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5) as resp:
                    self.assertEqual(resp.status, 200)
                    hub_html = resp.read().decode("utf-8")
                    self.assertIn("khudi hub", hub_html.lower())
                    self.assertIn("/wisdoms/", hub_html)

                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/hub.json", timeout=5) as resp:
                    hub_data = json.loads(resp.read().decode("utf-8"))
                    slugs = [a["slug"] for a in hub_data["apps"]]
                    self.assertEqual(slugs, ["wisdoms", "health"])  # people appears with its layer

                with urllib.request.urlopen(f"http://127.0.0.1:{port}/theme/themes.json", timeout=5) as resp:
                    themes = json.loads(resp.read().decode("utf-8"))
                    self.assertEqual(themes[0]["name"], "nocturnal")

                with urllib.request.urlopen(f"http://127.0.0.1:{port}/wisdoms/", timeout=5) as resp:
                    self.assertEqual(resp.status, 200)
                    html = resp.read().decode("utf-8")
                    self.assertIn("Your words", html)
                    self.assertIn("AI's reading", html)

                with urllib.request.urlopen(f"http://127.0.0.1:{port}/md/WISDOM.md", timeout=5) as resp:
                    self.assertEqual(resp.status, 200)
                    self.assertIn("Only you change it", resp.read().decode("utf-8"))

                with urllib.request.urlopen(f"http://127.0.0.1:{port}/lint.json", timeout=5) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    self.assertEqual(data["warnings"], 0)

                with self.assertRaises(urllib.error.HTTPError) as err:
                    urllib.request.urlopen(f"http://127.0.0.1:{port}/md/people.md", timeout=5)
                self.assertEqual(err.exception.code, 404)

                # People page before people.sqlite exists
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/people/", timeout=5) as resp:
                    self.assertEqual(resp.status, 200)
                    self.assertIn("people", resp.read().decode("utf-8").lower())
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/people.json", timeout=5) as resp:
                    cj = json.loads(resp.read().decode("utf-8"))
                    self.assertFalse(cj["present"])

                # Populate people.sqlite and verify read-only export (never exposes email)
                import sqlite3
                cdb = sqlite3.connect(brain / "people.sqlite")
                cdb.executescript((REPO_ROOT / "layers/people/skills/people/schema.sql").read_text(encoding="utf-8"))
                cdb.execute(
                    "INSERT INTO person (id, name, headline, location, warmth, verify_status, email) "
                    "VALUES ('p_test', 'Sam Example', 'Builder', 'Sydney', 3, 'VERIFIED', 'sam@example.com')"
                )
                cdb.commit()
                cdb.close()

                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/people.json", timeout=5) as resp:
                    raw = resp.read().decode("utf-8")
                    cj2 = json.loads(raw)
                    self.assertTrue(cj2["present"])
                    self.assertEqual(cj2["counts"]["people"], 1)
                    self.assertEqual(cj2["people"][0]["name"], "Sam Example")
                    self.assertNotIn("sam@example.com", raw)
            finally:
                srv.shutdown()
                srv.server_close()
                thread.join(timeout=2)

    def test_update_check_and_apply_against_remote(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-upd-") as tmp:
            t = Path(tmp)
            bare = t / "remote.git"
            seed = t / "seed"
            clone = t / "clone"
            subprocess.run(["git", "init", "--bare", "-b", "main", str(bare)], check=True, capture_output=True)
            subprocess.run(["git", "clone", str(bare), str(seed)], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(seed), "config", "user.email", "test@example.com"], check=True)
            subprocess.run(["git", "-C", str(seed), "config", "user.name", "Tester"], check=True)
            (seed / "file.txt").write_text("v1\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(seed), "add", "."], check=True)
            subprocess.run(["git", "-C", str(seed), "commit", "-m", "v1"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(seed), "push", "-u", "origin", "main"], check=True, capture_output=True)

            subprocess.run(["git", "clone", str(bare), str(clone)], check=True, capture_output=True)
            up0 = check_update(clone, fetch=True)
            self.assertEqual(up0["status"], "up-to-date")

            (seed / "file.txt").write_text("v2\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(seed), "add", "."], check=True)
            subprocess.run(["git", "-C", str(seed), "commit", "-m", "feat: smarter prompt"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(seed), "push"], check=True, capture_output=True)

            up1 = check_update(clone, fetch=True)
            self.assertEqual(up1["status"], "update-available")
            self.assertEqual(up1["behind"], 1)
            self.assertIn("smarter prompt", up1["commits"][0])

            rc, _ = apply_update(clone)
            self.assertEqual(rc, 0)
            self.assertEqual((clone / "file.txt").read_text(encoding="utf-8"), "v2\n")
            up2 = check_update(clone, fetch=False)
            self.assertEqual(up2["status"], "up-to-date")

    def test_init_guards_existing_brain_and_doctor_warns_when_shadowed(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-guard-") as tmp:
            home = Path(tmp)
            env = {
                **isolated_env(),
                "HOME": str(home),
                "KHUDI_HOME": str(home / ".khudi"),
                "XDG_DATA_HOME": str(home / ".local/share"),
                "KHUDI_NO_UPDATE_CHECK": "1",
            }
            cli = str(REPO_ROOT / "khudi")

            def run(*args: str, extra_env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
                return subprocess.run(
                    [cli, *args],
                    capture_output=True,
                    text=True,
                    env={**env, **(extra_env or {})},
                    timeout=20,
                )

            # Fresh KHUDI_HOME init succeeds normally.
            r_init = run("init", "--no-hooks")
            self.assertEqual(r_init.returncode, 0, msg=r_init.stdout + r_init.stderr)
            default_brain = (home / ".khudi/profiles/default/brain").resolve()
            cfg_path = home / ".khudi/khudi.toml"

            # Record a real entry in the default brain.
            r_rem = run("remember", "Keep lab briefs short.", "--call", "Maya Lin prefers concise Harbour Lab briefs.")
            self.assertEqual(r_rem.returncode, 0, msg=r_rem.stdout + r_rem.stderr)
            cfg_before = cfg_path.read_text(encoding="utf-8")
            log_before = (default_brain / "log.md").read_text(encoding="utf-8")

            # Passing --dir for default fails closed without modifying khudi.toml or creating the new directory.
            stray = home / "stray-brain"
            r_block = run("init", "--no-hooks", "--dir", str(stray))
            self.assertEqual(r_block.returncode, 2, msg=r_block.stdout + r_block.stderr)
            self.assertIn("already has a brain", r_block.stderr)
            self.assertIn(str(default_brain), r_block.stderr)
            self.assertIn("--profile <name>", r_block.stderr)
            self.assertIn("--replace-brain", r_block.stderr)
            self.assertFalse(stray.exists())
            self.assertEqual(cfg_path.read_text(encoding="utf-8"), cfg_before)
            self.assertEqual((default_brain / "log.md").read_text(encoding="utf-8"), log_before)

            # Stale KHUDI_DIR / WISDOMS_DIR env overrides also fail closed.
            for var in ("KHUDI_DIR", "WISDOMS_DIR"):
                r_env = run("init", "--no-hooks", extra_env={var: str(stray)})
                self.assertEqual(r_env.returncode, 2, msg=r_env.stdout + r_env.stderr)
                self.assertIn("KHUDI_DIR/WISDOMS_DIR", r_env.stderr)
                self.assertFalse(stray.exists())
                self.assertEqual(cfg_path.read_text(encoding="utf-8"), cfg_before)

            # Re-running init with --dir pointing at the same default brain remains idempotent.
            r_same = run("init", "--no-hooks", "--dir", str(default_brain))
            self.assertEqual(r_same.returncode, 0, msg=r_same.stdout + r_same.stderr)
            self.assertEqual((default_brain / "log.md").read_text(encoding="utf-8"), log_before)

            # Separate --profile succeeds cleanly without touching [profiles.default].
            def expand_fake_home(raw: str) -> Path:
                return (home / raw[2:]).resolve() if raw.startswith("~/") else Path(raw).resolve()

            lab_brain = home / "lab-brain"
            r_lab = run("init", "--no-hooks", "--profile", "lab", "--dir", str(lab_brain))
            self.assertEqual(r_lab.returncode, 0, msg=r_lab.stdout + r_lab.stderr)
            self.assertTrue((lab_brain / "log.md").is_file())
            from khudilib.config import _parse_simple_toml
            cfg_after_lab = _parse_simple_toml(cfg_path.read_text(encoding="utf-8"))
            self.assertEqual(cfg_after_lab["khudi"]["active_profile"], "lab")
            self.assertNotIn("brain_dir", cfg_after_lab.get("profiles", {}).get("default", {}))
            self.assertEqual(expand_fake_home(cfg_after_lab["profiles"]["lab"]["brain_dir"]), lab_brain.resolve())

            # A usual default brain with 0 entries (stub only) does not trigger a shadowing warning.
            lab_usual = home / ".khudi/profiles/lab/brain"
            lab_usual.mkdir(parents=True)
            (lab_usual / "log.md").write_text((REPO_ROOT / "stubs/log.md").read_text(encoding="utf-8"), encoding="utf-8")
            r_doc_stub = run("doctor", "--profile", "lab")
            self.assertEqual(r_doc_stub.returncode, 0, msg=r_doc_stub.stdout + r_doc_stub.stderr)
            self.assertNotIn("shadowing populated default brain", r_doc_stub.stdout)

            # Intentional move of default profile requires --replace-brain.
            moved_brain = home / "moved-default"
            r_move = run("init", "--no-hooks", "--profile", "default", "--dir", str(moved_brain), "--replace-brain")
            self.assertEqual(r_move.returncode, 0, msg=r_move.stdout + r_move.stderr)
            self.assertTrue((moved_brain / "log.md").is_file())
            cfg_after_move = _parse_simple_toml(cfg_path.read_text(encoding="utf-8"))
            self.assertEqual(expand_fake_home(cfg_after_move["profiles"]["default"]["brain_dir"]), moved_brain.resolve())

            # khudi doctor warns when a custom brain_dir shadows a populated default profile brain.
            r_doc = run("doctor", "--profile", "default")
            self.assertEqual(r_doc.returncode, 0, msg=r_doc.stdout + r_doc.stderr)
            self.assertIn("[WARN]", r_doc.stdout)
            self.assertIn(str(moved_brain.resolve()), r_doc.stdout)
            self.assertIn(str(default_brain), r_doc.stdout)
            self.assertIn("0 entries", r_doc.stdout)
            self.assertIn("1 entry", r_doc.stdout)
            self.assertIn("--replace-brain", r_doc.stdout)

            # Moving default back with --replace-brain clears the warning.
            r_back = run("init", "--no-hooks", "--profile", "default", "--dir", str(default_brain), "--replace-brain")
            self.assertEqual(r_back.returncode, 0, msg=r_back.stdout + r_back.stderr)
            r_doc_clean = run("doctor", "--profile", "default")
            self.assertEqual(r_doc_clean.returncode, 0, msg=r_doc_clean.stdout + r_doc_clean.stderr)
            self.assertNotIn("shadowing populated default brain", r_doc_clean.stdout)

            # A custom brain_dir also stays protected against a later accidental --dir change.
            r_move2 = run("init", "--no-hooks", "--profile", "default", "--dir", str(moved_brain), "--replace-brain")
            self.assertEqual(r_move2.returncode, 0, msg=r_move2.stdout + r_move2.stderr)
            r_block2 = run("init", "--no-hooks", "--profile", "default", "--dir", str(home / "another-brain"))
            self.assertEqual(r_block2.returncode, 2, msg=r_block2.stdout + r_block2.stderr)
            self.assertIn(str(moved_brain.resolve()), r_block2.stderr)

            # KHUDI_PROFILE targeting an already-populated profile also fails closed.
            r_env_prof = run("init", "--no-hooks", "--dir", str(home / "another-brain"), extra_env={"KHUDI_PROFILE": "default"})
            self.assertEqual(r_env_prof.returncode, 2, msg=r_env_prof.stdout + r_env_prof.stderr)
            self.assertIn(str(moved_brain.resolve()), r_env_prof.stderr)


if __name__ == "__main__":
    unittest.main()
