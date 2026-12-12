"""Integration tests for `khudi codex` CLI, Dijkstra intro paths, DNC/forget, and 6-tab Codex + Social Loop Web UI."""
from __future__ import annotations

import functools
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from khudilib.codex import CodexError, add_org, add_person, dnc_add, enrich_entity, import_people_file, list_merge_queue, log_touch, merge_people, person_brief  # noqa: E402
from khudilib.server import KhudiUIHandler  # noqa: E402


class TestCodexAndHub(unittest.TestCase):
    def _cli(self, env: dict[str, str], *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [str(REPO_ROOT / "khudi"), *args],
            capture_output=True,
            text=True,
            env=env,
            check=check,
            timeout=20,
        )

    def test_codex_cli_intro_stage_dnc_and_hub_routes(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-cx-") as tmp:
            home = Path(tmp)
            env = {
                **os.environ,
                "HOME": str(home),
                "KHUDI_HOME": str(home / ".khudi"),
                "XDG_DATA_HOME": str(home / ".local/share"),
                "KHUDI_NO_UPDATE_CHECK": "1",
            }
            self._cli(env, "init", "--profile", "p1")
            brain = home / ".khudi/profiles/p1/brain"

            # Initialise codex DB and enforce mandatory --source
            self._cli(env, "codex", "init", "--profile", "p1")
            r_nosrc = self._cli(env, "codex", "org-add", "--profile", "p1", "--name", "BadOrg", "--source", "", check=False)
            self.assertNotEqual(r_nosrc.returncode, 0)

            self._cli(env, "codex", "org-add", "--profile", "p1", "--name", "Harbour Lab", "--sector", "Research", "--source", "https://example.org/lab")
            self._cli(
                env,
                "codex",
                "person-add",
                "--profile",
                "p1",
                "--name",
                "Sam Example",
                "--org",
                "Harbour Lab",
                "--title",
                "Director",
                "--warmth",
                "2",
                "--email",
                "sam@example.com",
                "--source",
                "user-said",
            )
            self._cli(
                env,
                "codex",
                "person-add",
                "--profile",
                "p1",
                "--name",
                "Jordan Example",
                "--org",
                "Harbour Lab",
                "--title",
                "Lead",
                "--source",
                "https://example.org/team",
            )
            self._cli(
                env,
                "codex",
                "person-add",
                "--profile",
                "p1",
                "--name",
                "Isolate Example",
                "--source",
                "https://example.org/speaker",
            )
            self._cli(
                env,
                "codex",
                "room-add",
                "--profile",
                "p1",
                "--name",
                "Systems Salon",
                "--starts-at",
                "2026-06-10",
                "--location",
                "Civic Hall",
                "--source",
                "https://example.org/salon",
            )

            # Bridge Self -> Sam -> Harbour Lab -> Jordan
            self._cli(env, "codex", "edge-add", "--profile", "p1", "--src", "self", "--dst", "Sam Example", "--type", "knows", "--source", "user-said")
            self._cli(env, "codex", "touch", "--profile", "p1", "Sam Example", "--channel", "coffee", "--summary", "Great catchup", "--source", "user-said")

            r_intro = self._cli(env, "codex", "intro", "--profile", "p1", "Jordan Example", "--json")
            paths = json.loads(r_intro.stdout)
            self.assertGreaterEqual(len(paths), 1)
            self.assertEqual(paths[0]["hops"][0]["from_id"], "e_self")
            self.assertEqual(paths[0]["hops"][-1]["to_name"], "Jordan Example")

            r_gaps = self._cli(env, "codex", "gaps", "--profile", "p1", "--json")
            gap_names = {g["name"] for g in json.loads(r_gaps.stdout)}
            self.assertIn("Isolate Example", gap_names)
            self.assertNotIn("Jordan Example", gap_names)

            # Stage `met` lands as candidate until stage-confirm
            st_cand = json.loads(self._cli(env, "codex", "stage-set", "--profile", "p1", "Sam Example", "--stage", "met", "--source", "user-said").stdout)
            self.assertEqual(st_cand["status"], "candidate")
            st_conf = json.loads(self._cli(env, "codex", "stage-confirm", "--profile", "p1", str(st_cand["hist_id"]), "--source", "user-said").stdout)
            self.assertEqual(st_conf["status"], "confirmed")

            # Live Web UI serves 6-tab Codex + Social Capital Loop without leaking email
            handler = functools.partial(KhudiUIHandler, brain_dir=brain, prof_cfg={})
            srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
            port = srv.server_address[1]
            thread = threading.Thread(target=srv.serve_forever, daemon=True)
            thread.start()
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/codex/", timeout=5) as resp:
                    html = resp.read().decode("utf-8")
                    self.assertIn('data-tab="intro"', html)
                    self.assertIn('data-tab="checks"', html)

                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/codex.json", timeout=5) as resp:
                    raw = resp.read().decode("utf-8")
                    self.assertNotIn("sam@example.com", raw)
                    cx = json.loads(raw)
                    self.assertTrue(cx["present"])
                    self.assertEqual(cx["counts"]["rooms"], 1)
                    self.assertEqual(cx["counts"]["gaps"], 1)

                with urllib.request.urlopen(f"http://127.0.0.1:{port}/social/", timeout=5) as resp:
                    self.assertIn("Warmth", resp.read().decode("utf-8"))

                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/social.json", timeout=5) as resp:
                    soc = json.loads(resp.read().decode("utf-8"))
                    self.assertTrue(soc["present"])
                    self.assertGreaterEqual(soc["stages"]["warmth"], 1)
                    self.assertGreaterEqual(soc["stages"]["bridge"], 1)
            finally:
                srv.shutdown()
                srv.server_close()
                thread.join(timeout=2)

            # Forget hard-deletes Sam and blocks future re-add via dnc_hash
            r_fgt = self._cli(env, "codex", "forget", "--profile", "p1", "Sam Example", "--reason", "request")
            fgt = json.loads(r_fgt.stdout)
            self.assertEqual(fgt["forgotten"], "Sam Example")
            self.assertGreaterEqual(fgt["dnc_hashes"], 2)

            r_dchk = self._cli(env, "codex", "dnc-check", "--profile", "p1", "--email", "sam@example.com", check=False)
            self.assertEqual(r_dchk.returncode, 1)

            r_readd = self._cli(env, "codex", "person-add", "--profile", "p1", "--name", "Sam Example", "--source", "user-said", check=False)
            self.assertEqual(r_readd.returncode, 2)

    def test_codex_import_merge_queue_and_enrich(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-osint-") as tmp:
            t = Path(tmp)
            brain = t / "brain"
            brain.mkdir()
            dnc_add(brain, kind="name", value="Blocked Person", reason="opt-out")
            add_person(brain, name="Taylor Smith", org="Harbour Lab", source="user-said")

            # Bulk CSV with 1 valid fuzzy match ("Taylor Smyth"), 1 unsourced reject, 1 DNC reject
            csv_path = t / "contacts.csv"
            csv_path.write_text(
                "name,org,title,source_url,email\n"
                "Taylor Smyth,Harbour Lab,Researcher,https://example.org/taylor,\n"
                "No Source,,,\n"
                "Blocked Person,Org,Role,https://example.org/b,\n",
                encoding="utf-8",
            )
            res = import_people_file(brain, csv_path)
            self.assertEqual(res["imported"], 1)
            self.assertEqual(res["rejected"], 2)
            self.assertEqual(res["merge_queued"], 1)
            rej_txt = Path(res["rejects_file"]).read_text(encoding="utf-8")
            self.assertIn("missing source_url", rej_txt)
            self.assertIn("dnc_hash suppressed", rej_txt)

            mq = list_merge_queue(brain)
            self.assertEqual(len(mq), 1)
            log_touch(brain, person="Taylor Smyth", channel="coffee", summary="Workshop chat", source="user-said")

            mres = merge_people(brain, "Taylor Smith", "Taylor Smyth", source="user-said")
            self.assertEqual(mres["kept"], "Taylor Smith")
            self.assertEqual(list_merge_queue(brain), [])
            brief = person_brief(brain, "Taylor Smith")
            self.assertEqual(len(brief["touches"]), 1)

            # Polite offline mock enrichment (webfetch, wayback, dry_run, and blocked host)
            oid = add_org(brain, name="River Lab", website="https://example.org/river", source="user-said")
            self.assertTrue(oid.startswith("o_"))

            def fake_fetch(url: str) -> tuple[int, str]:
                if "archive.org/wayback" in url:
                    return 200, json.dumps(
                        {"archived_snapshots": {"closest": {"available": True, "url": "https://web.archive.org/web/2026/example", "timestamp": "20260501"}}}
                    )
                return 200, "<html><head><title>River Lab Research</title><meta name='description' content='Independent tooling.'></head></html>"

            dry = enrich_entity(brain, "River Lab", adapter="webfetch", dry_run=True, fetcher=fake_fetch)
            self.assertTrue(dry["dry_run"])
            self.assertEqual(len(dry["facts"]), 2)

            live = enrich_entity(brain, "River Lab", adapter="webfetch", fetcher=fake_fetch)
            self.assertEqual(live["facts"][0]["value"], "River Lab Research")

            wb = enrich_entity(brain, "River Lab", adapter="wayback", fetcher=fake_fetch)
            self.assertEqual(wb["facts"][0]["field"], "wayback.closest")

            with self.assertRaises(CodexError):
                enrich_entity(brain, "River Lab", adapter="webfetch", url="https://www.linkedin.com/in/example", fetcher=fake_fetch)


if __name__ == "__main__":
    unittest.main()
