"""Dreaming can revisit what happened before taking another AI's word for it."""
from __future__ import annotations

import json

from test_v07_setup_layers_migration import Isolated

from khudilib.append import remember
from khudilib.mcp import TOOLS, handle_tool_call
from khudilib.people import dnc_add


class TestDreamCases(Isolated):
    def cases(self) -> dict:
        output, error = handle_tool_call(
            "khudi_dream", {"action": "cases"}, brain_dir=self.brain, db_path=self.home / "unused", prof_cfg={}
        )
        self.assertFalse(error, output)
        self.assertEqual(json.loads(output), json.loads(self.khudi("dream", "--cases", "--json").stdout))
        return json.loads(output)

    def test_first_read_hides_verdicts_and_keeps_the_two_voices_apart(self) -> None:
        schema = next(tool["inputSchema"] for tool in TOOLS if tool["name"] == "khudi_dream")
        self.assertIn("cases", schema["properties"]["action"]["enum"])
        self.khudi("init")
        self.khudi("dream", "--handback", "Still reading.")
        log = self.brain / "log.md"
        log.write_text(
            '# Log\n\n### 2026-05-01-verdict · Verdict\n'
            'meta: taste · task: verdict · scope: repo/lab · lanes: all · tags: verdict · status: active\n'
            'by: agent · source: verdict · supersedes: —\n'
            '> "where did the "old" words go?" — User\n'
            '**Context:** Editing the letter.\n**Call:** Verdict.\n'
            '**Read:** *Agent interpretation.* Verdict.\n**Did:** Removed the greeting.\n'
            '**Cause:** Verdict.\n**Next time:** Verdict.\n', encoding="utf-8",
        )
        state = self.brain.parent / "dream-state.json"
        before = log.read_bytes(), state.read_bytes()
        self.assertEqual(self.cases()["cases"], [{
            "at": "log.md:3", "date": "2026-05-01", "scope": "repo/lab",
            "user_quote": 'where did the "old" words go?', "context": "Editing the letter.",
            "agent_did": "Removed the greeting.",
        }])
        plain = self.khudi("dream", "--cases").stdout
        self.assertNotIn("verdict", plain.lower())
        self.assertIn("Agent reported: Removed the greeting.", plain)
        self.assertEqual(before, (log.read_bytes(), state.read_bytes()))

    def test_recent_active_cases_only_and_no_invented_quotes(self) -> None:
        self.khudi("init", "--starters")
        self.assertEqual(self.cases()["cases"], [])
        for i in range(21):
            remember(self.brain, f"sample {i}", f"Set {i}.")
        old, *_ = remember(self.brain, "withdrawn", "Old.")
        remember(self.brain, "replacement", "New.", supersedes=old)
        with (self.brain / "log.md").open("a", encoding="utf-8") as log:
            for i, text in enumerate(("house text", "none on file")):
                log.write(
                    f"\n### 2026-05-02-record-{i} · Record\n"
                    "meta: decision · task: work · lanes: all · tags: work · status: active\n"
                    "by: agent · source: document · supersedes: —\n"
                    f"quote: {text}\n**Memo text:** A policy.\n**Call:** Keep it.\n"
                )
        report = self.cases()
        self.assertIn("20 of 24", report["note"])
        self.assertEqual([c["user_quote"] for c in report["cases"]], [f"sample {i}" for i in range(4, 21)] + ["replacement", "", ""])
        self.assertNotIn("A policy", self.khudi("dream", "--cases").stdout)

    def test_old_cases_honour_later_privacy_choices(self) -> None:
        self.khudi("init", "--with", "people")
        remember(self.brain, "Write to Sam Ortiz.", "Write back.", did='Opened "https://example.org/sam".')
        dnc_add(self.brain, kind="name", value="Sam Ortiz")
        dnc_add(self.brain, kind="profile_url", value="https://example.org/sam")
        self.assertNotIn("Sam Ortiz", self.khudi("dream", "--cases").stdout)
        row = self.cases()["cases"][0]
        self.assertEqual(row["user_quote"], "Write to [REDACTED-DNC].")
        self.assertEqual(row["agent_did"], 'Opened "[REDACTED-DNC]".')
        self.assertNotIn("example.org/sam", self.khudi("hydrate", "--offline", "--json", "opened").stdout)
        (self.brain / "people.sqlite").write_bytes(b"damaged contacts" * 99)
        self.assertNotIn("Sam Ortiz", self.khudi("dream", "--cases", ok=False).stdout)
        self.assertTrue(handle_tool_call("khudi_dream", {"action": "cases"}, brain_dir=self.brain,
                                         db_path=self.home / "db", prof_cfg={})[1])
