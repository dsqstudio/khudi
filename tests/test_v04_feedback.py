"""Tests for v0.4 user feedback: cross-harness transcript discovery, workspace scope, and multi-turn novelty."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from khudilib.importer import discover_local_histories, import_discovered_histories  # noqa: E402
from khudilib.session import build_turn_query, load_session, record_turn  # noqa: E402
from khudilib.store import BrainObject, SQLiteFTSStore, format_context  # noqa: E402


class TestV04Feedback(unittest.TestCase):
    def test_cross_harness_transcript_discovery_and_scrubbed_import(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-disc-") as tmp:
            home = Path(tmp)
            ag = home / ".gemini/antigravity/brain/conv-1/.system_generated/logs"
            ag.mkdir(parents=True)
            fake_secret = "sk-" + "testdummy000011112222"
            (ag / "transcript.jsonl").write_text(
                json.dumps({"role": "user", "content": f"Always keep responses concise and verify sources. Key {fake_secret}"}) + "\n"
                + json.dumps({"role": "model", "content": "Understood."}) + "\n",
                encoding="utf-8",
            )
            cl = home / ".claude/projects/demo-repo"
            cl.mkdir(parents=True)
            (cl / "session.jsonl").write_text(
                json.dumps({"type": "user", "message": {"role": "user", "content": "Never use em dashes in email copy. Email me at testuser@example.net or call +61 412 345 678"}}) + "\n",
                encoding="utf-8",
            )
            cx = home / ".codex/sessions/2026"
            cx.mkdir(parents=True)
            (cx / "rollout.jsonl").write_text(
                json.dumps({"payload": {"type": "message", "role": "user", "content": [{"type": "input_text", "text": "Prefer stdlib python over heavy packages."}]}}) + "\n",
                encoding="utf-8",
            )

            found = discover_local_histories(home)
            found_ids = {item["source"] for item in found}
            self.assertEqual(found_ids, {"antigravity", "claude", "codex"})

            staging = home / "import-staging.md"
            res = import_discovered_histories(staging, home=home)
            self.assertEqual(res["conversations"], 3)
            self.assertGreaterEqual(res["candidate_cues"], 3)
            txt = staging.read_text(encoding="utf-8")
            self.assertIn("Always keep responses concise", txt)
            self.assertIn("Never use em dashes", txt)
            self.assertNotIn(fake_secret, txt)
            self.assertIn("[REDACTED-SECRET]", txt)
            self.assertNotIn("testuser@example.net", txt)
            self.assertNotIn("412 345 678", txt)
            self.assertIn("[REDACTED-PHONE]", txt)

    def test_workspace_scope_prevents_poisoning_and_badges_cross_scope(self) -> None:
        store = SQLiteFTSStore(":memory:")
        try:
            store.upsert(
                BrainObject(
                    id="2026-08-01-alpha-rule",
                    kind="log",
                    title="Alpha repo rule",
                    body="Always deploy using Terraform workspaces.",
                    source="log.md",
                    date="2026-08-01",
                    entry_type="rule",
                    scope="repo/alpha",
                    tags=["deploy"],
                )
            )
            store.upsert(
                BrainObject(
                    id="2026-08-02-beta-rule",
                    kind="log",
                    title="Beta repo rule",
                    body="Always deploy using static Nix flakes.",
                    source="log.md",
                    date="2026-08-02",
                    entry_type="rule",
                    scope="repo/beta",
                    tags=["deploy"],
                )
            )
            hits = store.search("deploy pipeline", scope="repo/beta", limit=4)
            self.assertEqual(hits[0].obj.id, "2026-08-02-beta-rule")
            self.assertFalse(hits[0].cross_scope)

            alpha_hit = next(h for h in hits if h.obj.id == "2026-08-01-alpha-rule")
            self.assertTrue(alpha_hit.cross_scope)
            ctx = format_context(hits, query="deploy", scope="repo/beta")
            self.assertIn("other workspace: repo/alpha", ctx)
        finally:
            store.close()

    def test_multi_turn_query_expansion_and_novelty_rotation_keep_rules_pinned(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-sess-") as tmp:
            old_kh = os.environ.get("KHUDI_HOME")
            os.environ["KHUDI_HOME"] = tmp
            try:
                store = SQLiteFTSStore(":memory:")
                try:
                    store.upsert(
                        BrainObject(
                            id="2026-09-01-hard-rule",
                            kind="log",
                            title="Draft before send rule",
                            body="Email comms must stay drafts until explicit send approval.",
                            source="log.md",
                            date="2026-09-01",
                            entry_type="rule",
                            scope="global",
                            tags=["email", "comms"],
                        )
                    )
                    store.upsert(
                        BrainObject(
                            id="2026-09-02-taste-a",
                            kind="log",
                            title="Email clarity taste A",
                            body="Email comms should open with a short plain purpose line.",
                            source="log.md",
                            date="2026-09-02",
                            entry_type="taste",
                            scope="global",
                            tags=["email", "comms"],
                        )
                    )
                    store.upsert(
                        BrainObject(
                            id="2026-09-03-taste-b",
                            kind="log",
                            title="Email warmth taste B",
                            body="Email comms balance direct clarity with warm human footing.",
                            source="log.md",
                            date="2026-09-03",
                            entry_type="taste",
                            scope="global",
                            tags=["email", "comms"],
                        )
                    )

                    skey = "test-session-1"
                    s1 = load_session(skey)
                    q1 = build_turn_query("help draft an email comms reply to Sam", s1)
                    hits1 = store.search(q1, limit=2, scope="global", seen_ids=set(s1["seen_ids"]), recent_ids=set(s1["recent_ids"]))
                    ids1 = [h.obj.id for h in hits1]
                    self.assertIn("2026-09-01-hard-rule", ids1)
                    first_non_rule = [i for i in ids1 if i != "2026-09-01-hard-rule"][0]
                    record_turn(skey, "help draft an email comms reply to Sam", ids1)

                    # Sparse Turn 2 ("yes, do it"): query expands from Turn 1, hard rule stays pinned,
                    # and previously shown non-rule entry rotates for variety!
                    s2 = load_session(skey)
                    q2 = build_turn_query("yes, do it", s2)
                    self.assertIn("email", q2.lower())
                    hits2 = store.search(q2, limit=2, scope="global", seen_ids=set(s2["seen_ids"]), recent_ids=set(s2["recent_ids"]))
                    ids2 = [h.obj.id for h in hits2]
                    self.assertIn("2026-09-01-hard-rule", ids2)
                    second_non_rule = [i for i in ids2 if i != "2026-09-01-hard-rule"][0]
                    self.assertNotEqual(first_non_rule, second_non_rule)
                finally:
                    store.close()
            finally:
                if old_kh is None:
                    os.environ.pop("KHUDI_HOME", None)
                else:
                    os.environ["KHUDI_HOME"] = old_kh


if __name__ == "__main__":
    unittest.main()
