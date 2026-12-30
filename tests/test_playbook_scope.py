"""Personal playbook lines must be safe to apply in every workspace."""
import hashlib
import json
import os

from test_v07_setup_layers_migration import Isolated

from khudilib.append import remember
from khudilib.core import build_core, cited, topic_text
from khudilib.curate import curate
from khudilib.mcp import handle_tool_call
from khudilib.recall import personal_reference
from khudilib.store import SQLiteFTSStore, _parse_playbooks_text, playbook_sources, playbook_warnings, sync_from_brain


class TestPlaybookScope(Isolated):
    def setUp(self):
        super().setUp()
        self.khudi("init")
        self.log = self.brain / "log.md"
        self.book = self.brain / "playbooks.md"
        self.public = remember(self.brain, "Use the credit.", "Keep the supplied name.", topic="labels")[0]
        self.local = remember(self.brain, "For the studio.", "Choose red.", topic="palette", scope="repo/alpha")[0]
        self.book.write_text(
            f"## labels\n- Preserve signatures. (from: {self.public})\n"
            f"- Private vermilion. (from: {self.local})\n"
            f"- Mixed vermilion. (from: {self.public}, {self.local})\n"
            f"## pigments\n- Only vermilion. (from: {self.local})\n"
        )

    def test_mixed_topics_on_every_read_path(self):
        original = self.book.read_bytes()
        self.assertEqual(cited(self.book), {self.public})
        self.assertNotIn("pigments", build_core(self.brain, scope="repo/beta")[0])
        self.assertIn("Choose red.", topic_text(self.brain, "palette", scope="repo/alpha"))
        self.assertFalse(topic_text(self.brain, "palette", scope="repo/beta"))
        for scope in ("global", "repo/alpha", "repo/beta"):
            args = ("hydrate", "--offline", "--scope", scope)
            out, err = handle_tool_call("khudi_hydrate", {"query": "vermilion", "task": "labels", "scope": scope},
                                        brain_dir=self.brain, db_path=self.home / "db", prof_cfg={})
            self.assertFalse(err, out)
            for text in (out, topic_text(self.brain, "labels", scope=scope),
                         self.khudi(*args, "--task", "labels", "vermilion").stdout):
                self.assertNotIn("vermilion", text)
                self.assertIn("Preserve signatures.", text)
            self.assertNotIn("vermilion", self.khudi(*args, "--no-core", "vermilion").stdout)
            hits = self.khudi(*args, "--json", "--task", "labels", "vermilion").stdout
            self.assertNotIn("vermilion", hits)
            self.assertIn("playbook:labels", [hit["id"] for hit in json.loads(hits)])
        self.assertEqual(original, self.book.read_bytes())
        warnings = playbook_warnings(self.brain)
        self.assertEqual(len(warnings), 3)
        self.assertIn("playbooks.md:3", warnings[0])
        self.assertNotIn("vermilion", str(warnings))

    def test_old_index_and_unchanged_playbook_refresh(self):
        store = SQLiteFTSStore(":memory:")
        self.addCleanup(store.close)
        sync_from_brain(store, self.brain)
        # Pre-upgrade rows were keyed by the playbook alone.
        for obj in _parse_playbooks_text(self.book.read_text(), str(self.book)):
            store.upsert(obj)
        with store.conn:
            store.conn.execute("UPDATE sources_meta SET sha256=? WHERE source=?",
                               (hashlib.sha256(self.book.read_bytes()).hexdigest(), str(self.book)))
        self.assertTrue(store.active("playbook:pigments"))
        sync_from_brain(store, self.brain)
        self.assertIsNone(store.active("playbook:pigments"))
        self.assertIn("signatures", store.active("playbook:labels").body)
        self.assertEqual(sync_from_brain(store, self.brain)["files_updated"], 0)
        original, ns = self.log.read_text(), self.log.stat().st_mtime_ns
        self.log.write_text(original.replace("scope: global", "scope: repo/alpha"))
        os.utime(self.log, ns=(ns, ns))
        sync_from_brain(store, self.brain)
        self.assertFalse(store.citing(self.public))
        self.assertFalse(store.search("signatures", allow_fallback=False))
        self.assertEqual(store.active(self.public).scope, "repo/alpha")
        self.log.write_text(original)
        sync_from_brain(store, self.brain)
        self.assertTrue(store.citing(self.public))
        remember(self.brain, "No longer.", "Skip it.", supersedes=self.public)
        sync_from_brain(store, self.brain)
        self.assertFalse(store.citing(self.public))

    def test_invalid_or_ambiguous_support_does_not_hide_neighbours(self):
        self.book.write_text(f"## credits\n- Keep stamps. (from: {self.public})\n- Plain legacy note.\n")
        original = self.log.read_text()
        for log in (original + original, "", original.replace("scope: global", ""),
                    original.replace("scope: global", "scope: repo/private · scope: global"),
                    original.replace("meta: ", "meta:"), original.replace("status: active", "status: superseded")):
            self.log.write_text(log)
            self.assertEqual(topic_text(self.brain, "credits"), "Playbook: credits\n- Plain legacy note.")

    def test_invalid_overrule_cannot_hide_reference(self):
        self.book.write_text(f"## labels\n- Other. (from: {self.local}; overrules: {self.public})\n"
                             f"- Unsupported. (overrules: {self.public})\n")
        self.assertIn("Use the credit.", personal_reference(self.brain, self.public, "repo/beta", set()))
        replacement = remember(self.brain, "New credit.", "Use the full name.")[0]
        self.book.write_text(f"## labels\n- Other. (from: {replacement}) (overrules: {self.public})\n")
        self.assertFalse(personal_reference(self.brain, self.public, "repo/beta", set()))

    def test_legacy_case_survives_ordinary_writes_in_a_mixed_log(self):
        entry = self.log.read_text().split(f"### {self.local}")[0]
        self.log.write_text(entry.replace(" · scope: global", ""))
        self.assertIn("Preserve signatures.", topic_text(self.brain, "labels"))
        later = remember(self.brain, "Tuesday suits me.", "Offer Tuesday.")[0]
        remember(self.brain, "For this project only.", "Keep local.", scope="repo/alpha")
        self.assertIn(self.public, playbook_sources(self.brain))
        self.assertIn("Preserve signatures.", topic_text(self.brain, "labels"))
        curate(self.brain, "playbook", topic="writing", text="Keep it.", sources=[later, self.public])
        self.assertIn("Keep it.", topic_text(self.brain, "writing"))
        for broken in ("scope: ", "scope repo/alpha", "project: repo/alpha", "workspace: repo/alpha",
                       "Scope: repo/alpha", "scope: repo/alpha · scope: global", "scope: global · project: "):
            self.log.write_text(entry.replace("scope: global", broken))
            self.assertNotIn("Preserve signatures.", topic_text(self.brain, "labels"))

    def test_wrapped_bullets_stay_together_in_recall_and_overrules(self):
        self.book.write_text(
            f"## labels\n- Codename vermilion is\n  for the deal. (from: {self.local})\n"
            f"- Project only. (from: {self.local})\n  - Never mention vermilion.\n"
            f"- Keep signatures. (from: {self.public})\n  - Include the artist.\n"
            f"- Scoped. (from: {self.local})\n  (overrules: {self.public})\n"
        )
        for text in (topic_text(self.brain, "labels"), self.khudi("hydrate", "--offline", "vermilion").stdout):
            self.assertNotIn("vermilion", text)
        self.assertIn("Include the artist.", topic_text(self.brain, "labels"))
        self.assertEqual([w.split(":")[1] for w in playbook_warnings(self.brain)], ["2", "4", "8"])
