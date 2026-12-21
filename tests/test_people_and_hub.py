"""Integration tests for `khudi people` CLI, Dijkstra intro paths, DNC/forget, and 6-tab People + Social Loop Web UI."""
from __future__ import annotations

import functools
import json
import os
from isolated_env import isolated_env
import sqlite3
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

from khudilib.people import (  # noqa: E402
    PeopleError,
    add_edge,
    add_org,
    add_person,
    add_proof,
    add_room,
    confirm_stage,
    dnc_add,
    dnc_check,
    enrich_entity,
    export_people,
    export_social_loop,
    forget_person,
    import_people_file,
    list_merge_queue,
    log_touch,
    merge_people,
    person_brief,
    set_stage,
    shortest_paths,
    verify_proof,
)
from khudilib.server import KhudiUIHandler  # noqa: E402


class TestPeopleAndHub(unittest.TestCase):
    def _cli(self, env: dict[str, str], *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [str(REPO_ROOT / "khudi"), *args],
            capture_output=True,
            text=True,
            env=env,
            check=check,
            timeout=20,
        )

    def test_people_cli_intro_stage_dnc_and_hub_routes(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-cx-") as tmp:
            home = Path(tmp)
            env = {
                **isolated_env(),
                "HOME": str(home),
                "KHUDI_HOME": str(home / ".khudi"),
                "XDG_DATA_HOME": str(home / ".local/share"),
                "KHUDI_NO_UPDATE_CHECK": "1",
            }
            self._cli(env, "init", "--profile", "p1")
            brain = home / ".khudi/profiles/p1/brain"

            # Initialise codex DB and enforce mandatory --source
            self._cli(env, "init", "--profile", "p1", "--with", "people")
            self._cli(env, "people", "init", "--profile", "p1")
            r_nosrc = self._cli(env, "people", "org-add", "--profile", "p1", "--name", "BadOrg", "--source", "", check=False)
            self.assertNotEqual(r_nosrc.returncode, 0)

            self._cli(env, "people", "org-add", "--profile", "p1", "--name", "Harbour Lab", "--sector", "Research", "--source", "https://example.org/lab")
            self._cli(
                env,
                "people",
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
                "people",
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
                "people",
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
                "people",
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
            self._cli(env, "people", "edge-add", "--profile", "p1", "--src", "self", "--dst", "Sam Example", "--type", "knows", "--source", "user-said")
            self._cli(env, "people", "touch", "--profile", "p1", "Sam Example", "--channel", "coffee", "--summary", "Great catchup", "--source", "user-said")

            r_intro = self._cli(env, "people", "intro", "--profile", "p1", "Jordan Example", "--json")
            paths = json.loads(r_intro.stdout)
            self.assertGreaterEqual(len(paths), 1)
            self.assertEqual(paths[0]["hops"][0]["from_id"], "e_self")
            self.assertEqual(paths[0]["hops"][-1]["to_name"], "Jordan Example")

            r_gaps = self._cli(env, "people", "gaps", "--profile", "p1", "--json")
            gap_names = {g["name"] for g in json.loads(r_gaps.stdout)}
            self.assertIn("Isolate Example", gap_names)
            self.assertNotIn("Jordan Example", gap_names)

            # Stage `met` lands as candidate until stage-confirm
            st_cand = json.loads(self._cli(env, "people", "stage-set", "--profile", "p1", "Sam Example", "--stage", "met", "--source", "user-said").stdout)
            self.assertEqual(st_cand["status"], "candidate")
            st_conf = json.loads(self._cli(env, "people", "stage-confirm", "--profile", "p1", str(st_cand["hist_id"]), "--source", "user-said").stdout)
            self.assertEqual(st_conf["status"], "confirmed")

            # Live Web UI serves 6-tab People + Social Capital Loop without leaking email
            handler = functools.partial(KhudiUIHandler, brain_dir=brain, prof_cfg={})
            srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
            port = srv.server_address[1]
            thread = threading.Thread(target=srv.serve_forever, daemon=True)
            thread.start()
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/people/", timeout=5) as resp:
                    html = resp.read().decode("utf-8")
                    self.assertIn('data-tab="intro"', html)
                    self.assertIn('data-tab="checks"', html)

                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/people.json", timeout=5) as resp:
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
            r_fgt = self._cli(env, "people", "forget", "--profile", "p1", "Sam Example", "--reason", "request")
            fgt = json.loads(r_fgt.stdout)
            self.assertEqual(fgt["forgotten"], "Sam Example")
            self.assertGreaterEqual(fgt["dnc_hashes"], 2)

            r_dchk = self._cli(env, "people", "dnc-check", "--profile", "p1", "--email", "sam@example.com", check=False)
            self.assertEqual(r_dchk.returncode, 1)

            r_readd = self._cli(env, "people", "person-add", "--profile", "p1", "--name", "Sam Example", "--source", "user-said", check=False)
            self.assertEqual(r_readd.returncode, 2)

    def test_people_import_merge_queue_and_enrich(self) -> None:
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

            with self.assertRaises(PeopleError):
                enrich_entity(brain, "River Lab", adapter="webfetch", url="https://www.linkedin.com/in/example", fetcher=fake_fetch)

    def test_social_loop_fidelity_dijkstra_non_clobber_and_forget_purge(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-fid-") as tmp:
            t = Path(tmp)
            brain = t / "brain"
            brain.mkdir()

            # 1. Non-clobbering add_person (VERIFIED stays VERIFIED) & add_room (no NULLing omitted fields)
            add_person(brain, name="Maya Lin", verify_status="VERIFIED", headline="Systems Lead", source="user-said")
            add_person(brain, name="Maya Lin", location="Melbourne", source="https://example.org/maya")
            brief = person_brief(brain, "Maya Lin")
            self.assertEqual(brief["person"]["verify_status"], "VERIFIED")
            self.assertEqual(brief["person"]["headline"], "Systems Lead")
            self.assertEqual(brief["person"]["location"], "Melbourne")

            add_room(brain, name="Builder Dinner", starts_at="2026-11-20", location="Town Hall", url="https://example.org/dinner", notes="Private table", source="user-said")
            add_room(brain, name="Builder Dinner", starts_at="2026-11-20", source="https://example.org/dinner-2")
            snap_r = export_people(brain)
            self.assertEqual(snap_r["rooms"][0]["location"], "Town Hall")
            self.assertEqual(snap_r["rooms"][0]["url"], "https://example.org/dinner")

            # 2. Dijkstra weights: knows degree-1 = 1.0, degree-2 = 3.0, member_of excluded
            add_person(brain, name="Alex Depth1", source="user-said")
            add_person(brain, name="Blair Depth2", source="user-said")
            add_person(brain, name="Target List Only", source="user-said")
            add_edge(brain, src="self", dst="Alex Depth1", edge_type="knows", degree=1, source="user-said")
            add_edge(brain, src="self", dst="Blair Depth2", edge_type="knows", degree=2, source="user-said")
            add_edge(brain, src="self", dst="Target List Only", edge_type="member_of", degree=1, source="user-said")
            self.assertEqual(shortest_paths(brain, "Alex Depth1")[0]["cost"], 1.0)
            self.assertEqual(shortest_paths(brain, "Blair Depth2")[0]["cost"], 3.0)
            self.assertEqual(shortest_paths(brain, "Target List Only"), [])

            # 3. Social Capital Loop 5-stage fidelity & honesty
            # One-way engagement does NOT elevate warmth; raw spotted rooms are NOT Options; active pipeline is NOT Win
            add_person(brain, name="One Way Contact", source="user-said")
            log_touch(brain, person="One Way Contact", channel="email", direction="one_way", summary="Sent cold note", source="user-said")
            add_person(brain, name="Room Only Contact", source="user-said")
            add_edge(brain, src="self", dst="Builder Dinner", edge_type="attended", source="user-said")
            add_edge(brain, src="Room Only Contact", dst="Builder Dinner", edge_type="attended", source="user-said")
            set_stage(brain, person="Maya Lin", stage="active", confirm=True, source="user-said")

            soc0 = export_social_loop(brain)
            self.assertIsNone(soc0["stages"]["warmth"])
            self.assertIsNone(soc0["stages"]["proof"])
            self.assertIsNone(soc0["stages"]["option"])
            self.assertIsNone(soc0["stages"]["win"])
            self.assertEqual(len(soc0["engaged"]), 1)
            self.assertEqual(len(soc0["raw_rooms"]), 1)
            self.assertEqual(len(soc0["active_pipeline"]), 1)
            exposure_names = {e["name"] for e in soc0["bridge_breakdown"]["exposure"]}
            warm_route_names = {b["name"] for b in soc0["bridge_breakdown"]["potential_warm_routes"]}
            self.assertIn("Room Only Contact", exposure_names)
            self.assertNotIn("Room Only Contact", warm_route_names)

            # Adding verified Proof, qualified Option (invited/booked), confirmed Win, and sourced Warmth populates all 5 stages
            add_person(brain, name="Maya Lin", warmth=2, warmth_evidence="https://example.org/coffee-notes", source="user-said")
            pr_id = add_proof(brain, title="Published benchmark", proof_kind="link", evidence_ref="https://example.org/bench", entity="Maya Lin", source="user-said")
            self.assertIsNone(export_social_loop(brain)["stages"]["proof"])  # unverified proof stays gated
            verify_proof(brain, pr_id, verified_by="tester", source="user-said")
            add_room(brain, name="Builder Dinner", starts_at="2026-11-20", door_status="booked", source="user-said")
            add_edge(brain, src="self", dst="Maya Lin", edge_type="intro_path", source="user-said")
            st_out = set_stage(brain, person="Maya Lin", stage="outcome", source="user-said")
            confirm_stage(brain, st_out["hist_id"], source="user-said")

            soc1 = export_social_loop(brain)
            self.assertEqual(soc1["stages"]["warmth"], 1)
            self.assertEqual(soc1["stages"]["proof"], 1)
            self.assertGreaterEqual(soc1["stages"]["bridge"], 1)
            self.assertEqual(soc1["stages"]["option"], 1)
            self.assertEqual(soc1["stages"]["win"], 1)

            # 4. forget_person scrubs merged duplicates, history JSON, raw sqlite bytes, and uses per-DB salt
            add_person(brain, name="Secret Person", email="secret@example.com", profile_url="https://example.org/secret", source="user-said")
            add_person(brain, name="Secret Alias", email="alias@example.com", profile_url="https://example.org/alias", source="user-said")
            merge_people(brain, "Secret Person", "Secret Alias", source="user-said")
            log_touch(brain, person="Secret Person", channel="call", summary="Confidential note", source="user-said")
            forget_person(brain, "Secret Person", reason="gdpr")

            self.assertTrue(dnc_check(brain, email="secret@example.com"))
            self.assertTrue(dnc_check(brain, email="alias@example.com"))
            raw_bytes = (brain / "people.sqlite").read_bytes()
            for needle in (b"Secret Person", b"Secret Alias", b"secret@example.com", b"alias@example.com", b"https://example.org/secret"):
                self.assertNotIn(needle, raw_bytes)
            conn = sqlite3.connect(brain / "people.sqlite")
            salt_row = conn.execute("SELECT value FROM codex_meta WHERE key = 'dnc_salt'").fetchone()
            self.assertIsNotNone(salt_row)
            self.assertGreaterEqual(len(salt_row[0]), 32)
            hist_leaks = conn.execute(
                "SELECT COUNT(*) FROM history WHERE COALESCE(before_json, '') || COALESCE(after_json, '') LIKE '%Secret%'"
            ).fetchone()[0]
            self.assertEqual(hist_leaks, 0)
            conn.close()

            # 5. Atomic snapshot via CLI + exact COUNT(*) beyond 250 limit
            for i in range(255):
                add_person(brain, name=f"Batch Contact {i:03d}", source="https://example.org/batch")
            snap_big = export_people(brain)
            self.assertGreaterEqual(snap_big["counts"]["people"], 258)

            env = {**isolated_env(), "KHUDI_NO_UPDATE_CHECK": "1"}
            r_snap = self._cli(env, "people", "snapshot", "--dir", str(brain), "--json")
            sdata = json.loads(r_snap.stdout)
            self.assertEqual(sdata["quick_check"], "ok")
            snap_file = brain / "snapshots" / "people-latest.sqlite"
            self.assertTrue(snap_file.is_file())
            self.assertFalse((brain / "snapshots" / "people-latest.sqlite.tmp").exists())
            sconn = sqlite3.connect(snap_file)
            self.assertEqual(sconn.execute("PRAGMA quick_check").fetchone()[0], "ok")
            sconn.close()

    def test_people_dnc_helpers_role_dedup_and_merge_repoints(self) -> None:
        from khudilib.people import find_dnc_hits, scrub_dnc_text

        with tempfile.TemporaryDirectory(prefix="khudi-cxdnc-") as tmp:
            brain = Path(tmp) / "brain"
            brain.mkdir()
            # Safe no-op when people.sqlite is absent
            self.assertEqual(find_dnc_hits(brain, "Hello Maya Lin"), [])
            self.assertEqual(scrub_dnc_text(brain, "Hello Maya Lin"), "Hello Maya Lin")

            # Role deduplication on repeated add_person
            pid = add_person(brain, name="Jordan Lee", org="North Lab", title="Director", source="user-said")
            add_person(brain, name="Jordan Lee", org="North Lab", title="Director", source="user-said")
            brief = person_brief(brain, "Jordan Lee")
            self.assertEqual(len(brief["roles"]), 1)

            # merge_people repoints proof, pipeline (if keep lacks one), and pipeline_history
            drop_id = add_person(brain, name="J. Lee", org="North Lab", title="Lead", source="user-said")
            add_proof(brain, title="Talk video", evidence_ref="https://example.org/talk", entity=drop_id, source="user-said")
            set_stage(brain, person=drop_id, stage="warm", next_step="Send follow-up", source="user-said")
            merge_people(brain, pid, drop_id, source="user-said")
            conn = sqlite3.connect(brain / "people.sqlite")
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM proof WHERE entity_id = ?", (pid,)).fetchone()[0], 1)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM pipeline WHERE entity_id = ?", (pid,)).fetchone()[0], 1)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM pipeline WHERE entity_id = ?", (drop_id,)).fetchone()[0], 0)
            self.assertGreaterEqual(conn.execute("SELECT COUNT(*) FROM pipeline_history WHERE entity_id = ?", (pid,)).fetchone()[0], 1)
            conn.close()

            # Salted DNC detection + scrubbing for email, URL, and capitalised name
            dnc_add(brain, kind="name", value="Casey Morgan", reason="opt-out")
            dnc_add(brain, kind="email", value="casey@example.org", reason="opt-out")
            dnc_add(brain, kind="profile_url", value="https://example.org/casey", reason="opt-out")
            sample = "Met Casey Morgan (casey@example.org) via https://example.org/casey yesterday."
            hits = find_dnc_hits(brain, sample)
            self.assertGreaterEqual(len(hits), 3)
            scrubbed = scrub_dnc_text(brain, sample)
            self.assertNotIn("Casey Morgan", scrubbed)
            self.assertNotIn("casey@example.org", scrubbed)
            self.assertNotIn("https://example.org/casey", scrubbed)
            self.assertIn("[REDACTED-DNC]", scrubbed)


if __name__ == "__main__":
    unittest.main()
