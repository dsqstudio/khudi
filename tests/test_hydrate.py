"""Unit tests for BrainStore, SQLiteFTSStore, khudi hydrate, and khudi mcp."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from khudilib import mcp  # noqa: E402
from khudilib.store import BrainObject, SQLiteFTSStore, format_context, sync_from_brain  # noqa: E402

SAMPLE_WISDOM = """# WISDOM

1. **Answer first in short lines.** (from: 2026-09-10-answer-first)
2. **Draft until confirm on external mail.** (from: 2026-09-11-draft-only)
"""

SAMPLE_PLAYBOOKS = """# Playbooks

## drafting-comms
- Keep operational emails in short ASD-STE100 sentences with one clear ask. (from: 2026-09-10-answer-first, 2026-09-11-draft-only)

## building-tools
- Prefer Python stdlib over external packages for small helpers. (from: 2026-09-12-stdlib-first)
"""

SAMPLE_LOG = """# Wisdoms Log

### 2026-09-01-old-email-style · Old verbose email rule
meta: taste · task: drafting-comms · lanes: all · tags: email, prose · people: — · status: superseded
by: writer · source: chat · supersedes: —
> "Write long warm paragraphs before the ask." — User
**Call:** Always open emails with long background paragraphs.
**Read:** *Writer's read — interpretation, not the user's words.* Early draft rule.

### 2026-09-10-answer-first · Answer first in short lines
meta: rule · task: drafting-comms, global · lanes: all · tags: email, brevity, clarity · people: — · status: active
by: writer · source: chat · supersedes: 2026-09-01-old-email-style
> "Answer first, short lines, one clear next step." — User
**Call:** Lead every reply and email with the answer, then details in tables.
**Read:** *Writer's read — interpretation, not the user's words.* Supersedes verbose opening.

### 2026-09-11-draft-only · Never send external email autonomously
meta: rule · task: drafting-comms, global · lanes: all · tags: email, safety, drafts · people: — · status: active
by: writer · source: chat · supersedes: —
> "Leave emails in drafts until I explicitly say send." — User
**Call:** Never send outbound mail without explicit confirmation on that exact text.
**Read:** *Writer's read — interpretation, not the user's words.* Hard safety boundary.

### 2026-09-12-stdlib-first · Build local tools with Python stdlib
meta: decision · task: building-tools · lanes: builder · tags: tools, python, kiss · people: — · status: active
by: builder · source: chat · supersedes: —
> "Use standard library Python so there is nothing to break." — User
**Call:** Default to Python 3 stdlib with zero pip dependencies.
**Read:** *Builder's read — interpretation, not the user's words.* Portability preference.
"""


class TestHydrateAndMCP(unittest.TestCase):
    def test_brainstore_upsert_search_list_and_superseded_filter(self) -> None:
        store = SQLiteFTSStore(":memory:")
        try:
            store.upsert(
                BrainObject(
                    id="2026-01-01-old",
                    kind="log",
                    title="Old rule",
                    body="Always use verbose email preambles.",
                    source="log.md",
                    date="2026-01-01",
                    status="superseded",
                    tags=["email"],
                )
            )
            store.upsert(
                BrainObject(
                    id="2026-02-01-new",
                    kind="log",
                    title="Concise email rule",
                    body="Lead emails with the single action.",
                    source="log.md",
                    date="2026-02-01",
                    status="active",
                    entry_type="rule",
                    tasks=["drafting-comms"],
                    tags=["email", "brevity"],
                )
            )
            all_objs = store.list_objects()
            self.assertEqual(len(all_objs), 2)
            active_objs = store.list_objects(status="active")
            self.assertEqual([o.id for o in active_objs], ["2026-02-01-new"])

            hits = store.search("how should I write an email?", task="drafting-comms", limit=5)
            hit_ids = [h.obj.id for h in hits]
            self.assertIn("2026-02-01-new", hit_ids)
            self.assertNotIn("2026-01-01-old", hit_ids)

            # Old active rule + correction must outrank newer taste (recency decay off by default)
            store.upsert(
                BrainObject(
                    id="2025-01-01-old-rule",
                    kind="log",
                    title="Verify source rule",
                    body="Open primary source before claiming.",
                    source="log.md",
                    date="2025-01-01",
                    status="active",
                    entry_type="rule",
                    tags=["verify", "correction"],
                )
            )
            store.upsert(
                BrainObject(
                    id="2026-12-01-new-taste",
                    kind="log",
                    title="Verify source taste",
                    body="Open primary source before claiming.",
                    source="log.md",
                    date="2026-12-01",
                    status="active",
                    entry_type="taste",
                    tags=["verify"],
                )
            )
            ranked = [h.obj.id for h in store.search("verify source primary", limit=5)]
            self.assertLess(ranked.index("2025-01-01-old-rule"), ranked.index("2026-12-01-new-taste"))
        finally:
            store.close()

    def test_sync_from_brain_indexes_all_sources_and_caps_budget(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-hyd-") as tmp:
            brain = Path(tmp) / "brain"
            brain.mkdir()
            (brain / "WISDOM.md").write_text(SAMPLE_WISDOM, encoding="utf-8")
            (brain / "playbooks.md").write_text(SAMPLE_PLAYBOOKS, encoding="utf-8")
            (brain / "log.md").write_text(SAMPLE_LOG, encoding="utf-8")
            (brain / "index.md").write_text("# Index\n", encoding="utf-8")
            (brain / "dreams.md").write_text("# Dreams\n", encoding="utf-8")
            tools = brain / "tools"
            tools.mkdir()
            (tools / "check_mail.py").write_text("#!/usr/bin/env python3\n\"\"\"Check email queue.\"\"\"\n", encoding="utf-8")

            store = SQLiteFTSStore(Path(tmp) / "khudi.sqlite")
            try:
                stats = sync_from_brain(
                    store,
                    brain,
                    skill_dirs=[REPO_ROOT / "agent", REPO_ROOT / "packs"],
                )
                self.assertGreater(stats["objects_indexed"], 5)

                # Incremental sync should be a no-op on second run
                stats2 = sync_from_brain(store, brain, skill_dirs=[REPO_ROOT / "agent", REPO_ROOT / "packs"])
                self.assertEqual(stats2["files_updated"], 0)

                hits = store.search("how should I write an email?", task="drafting-comms", limit=8)
                ids = [h.obj.id for h in hits]
                self.assertNotIn("2026-09-01-old-email-style", ids)
                self.assertIn("2026-09-10-answer-first", ids)
                self.assertIn("playbook:drafting-comms", ids)

                ctx = format_context(hits, query="how should I write an email?")
                self.assertLessEqual(len(ctx.encode("utf-8")), 1600)
                self.assertIn("2026-09-10-answer-first", ctx)
                self.assertIn("cites:", ctx)

                tool_hits = store.search("check_mail email queue", limit=5)
                self.assertTrue(any(h.obj.id == "tool:check_mail.py" for h in tool_hits))
            finally:
                store.close()

    def test_mcp_jsonrpc_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-mcp-") as tmp:
            brain = Path(tmp) / "brain"
            brain.mkdir()
            (brain / "WISDOM.md").write_text(SAMPLE_WISDOM, encoding="utf-8")
            (brain / "playbooks.md").write_text(SAMPLE_PLAYBOOKS, encoding="utf-8")
            (brain / "log.md").write_text(SAMPLE_LOG, encoding="utf-8")
            (brain / "index.md").write_text(
                "# Index\n\n- **email**: 2026-09-10-answer-first, 2026-09-11-draft-only\n- **tools**: 2026-09-12-stdlib-first\n",
                encoding="utf-8",
            )
            (brain / "dreams.md").write_text("# Dreams\n", encoding="utf-8")
            db = Path(tmp) / "khudi.sqlite"

            init_resp = mcp.handle_request(
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                brain_dir=brain,
                db_path=db,
                prof_cfg={},
            )
            self.assertEqual(init_resp["result"]["serverInfo"]["name"], "khudi")

            list_resp = mcp.handle_request(
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                brain_dir=brain,
                db_path=db,
                prof_cfg={},
            )
            names = [t["name"] for t in list_resp["result"]["tools"]]
            self.assertEqual(names, ["khudi_init", "khudi_hydrate", "khudi_append", "khudi_supersede", "khudi_lint", "khudi_status"])

            hyd_resp = mcp.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {"name": "khudi_hydrate", "arguments": {"query": "email draft", "task": "drafting-comms"}},
                },
                brain_dir=brain,
                db_path=db,
                prof_cfg={},
            )
            self.assertFalse(hyd_resp["result"]["isError"])
            self.assertIn("2026-09-11-draft-only", hyd_resp["result"]["content"][0]["text"])

            lint_resp = mcp.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "tools/call",
                    "params": {"name": "khudi_lint", "arguments": {}},
                },
                brain_dir=brain,
                db_path=db,
                prof_cfg={},
            )
            self.assertIn("content", lint_resp["result"])


if __name__ == "__main__":
    unittest.main()
