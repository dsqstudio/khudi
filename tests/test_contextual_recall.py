"""Exercise the text sent to the model, including cases missing from keyword search."""
from __future__ import annotations

import json
import sqlite3
from unittest.mock import patch

from test_v07_setup_layers_migration import Isolated

from khudilib.append import remember
from khudilib.mcp import handle_tool_call
from khudilib.people import dnc_add
from khudilib.session import conversation, load_session, record_turn
from khudilib.store import BrainObject, SearchHit, detect_workspace_scope, format_context


class TestContextualRecall(Isolated):
    def setUp(self):
        super().setUp()
        self.khudi("init")
        self.words = "Where did the neighbours go?"
        self.event = "I removed the bylines from the newsletter."
        self.case, *_ = remember(self.brain, self.words, "", did=self.event, read="Maybe she dislikes surprises.")
        self.book = self.brain / "playbooks.md"
        self.book.write_text(f"## publishing\n- Credit the photographer on exhibition posters. (from: {self.case})\n")

    def hook(self, prompt, sid="one", scope="repo/lab"):
        return self.khudi("hook", "--offline", "--scope", scope, stdin=json.dumps({
            "session_id": sid, "prompt": prompt, "hook_event_name": "UserPromptSubmit" if prompt else "SessionStart"
        })).stdout

    def mcp(self, query, **options):
        out, err = handle_tool_call("khudi_hydrate", {"query": query, **options}, brain_dir=self.brain,
                                    db_path=self.home / "db", prof_cfg={})
        self.assertFalse(err, out)
        return out

    def test_exact_personal_reference_order_scope_and_retirement(self):
        local, *_ = remember(self.brain, "Keep the credits.", "Use bylines.", scope=detect_workspace_scope(self.home))
        away, *_ = remember(self.brain, "Elsewhere.", "Restricted.", scope="repo/away")
        old, *_ = remember(self.brain, "Old.", "Retire this.")
        replacement, *_ = remember(self.brain, "New.", "Current.", supersedes=old)
        overruled, *_ = remember(self.brain, "Earlier.", "Overruled.")
        (self.brain / "WISDOM.md").write_text(
            f"1. Credit writers. (from: {local}, {away}, {self.case}, {old}, {local}; overrules: {overruled})\n"
            f"2. Other. (from: {replacement})\n")
        listing = self.khudi("hydrate", "--ref", "wisdom:1").stdout
        self.assertEqual(listing.splitlines()[1:], [local, self.case])
        case = self.khudi("hydrate", "--offline", "--ref", self.case).stdout
        self.assertIn(self.words, case)
        self.assertIn(self.event, case)
        self.assertNotIn("Keep the credits.", case)
        self.assertNotIn("Maybe she dislikes surprises.", case)
        for ref in (away, old, overruled, "wisdom:10", self.case[:-1], "../log.md"):
            result = self.khudi("hydrate", "--ref", ref, ok=False)
            self.assertEqual((result.returncode, result.stdout), (1, ""))
        self.assertEqual(self.khudi("hydrate", "--ref", away, "--scope", "repo/away", ok=False).returncode, 2)

    def test_exact_personal_reference_checks_blocked_contacts(self):
        eid, *_ = remember(self.brain, "Ask Jordan Patel.", "Check with Jordan Patel.")
        dnc_add(self.brain, kind="name", value="Jordan Patel")
        out = self.khudi("hydrate", "--ref", eid).stdout
        self.assertNotIn("Jordan Patel", out)
        self.assertIn("[REDACTED-DNC]", out)
        (self.brain / "people.sqlite").write_bytes(b"broken")
        result = self.khudi("hydrate", "--ref", self.case, ok=False)
        self.assertEqual((result.returncode, result.stdout), (1, ""))

    def test_references_omit_blocked_ids_and_withhold_on_unreadable_hashes(self):
        eid, *_ = remember(self.brain, "Ask Jordan Patel.", "Check with Jordan Patel.")
        self.assertIn("jordan-patel", eid)
        (self.brain / "WISDOM.md").write_text(f"1. Check names. (from: {eid}, {self.case})\n")
        dnc_add(self.brain, kind="name", value="Jordan Patel")
        listing = self.khudi("hydrate", "--ref", "wisdom:1").stdout
        self.assertEqual(listing.splitlines()[1:], [self.case])
        with sqlite3.connect(self.brain / "people.sqlite") as conn:
            conn.execute("ALTER TABLE dnc_hash RENAME COLUMN key_sha256 TO old_hash")
        self.assertEqual(self.khudi("hydrate", "--ref", eid, ok=False).stdout, "")

    def test_malformed_metadata_cannot_turn_a_scoped_case_global(self):
        away, *_ = remember(self.brain, "Private.", "Keep local.", scope="repo/away")
        log = self.brain / "log.md"
        log.write_text(log.read_text().replace("meta: ", "meta:"))
        self.assertEqual(self.khudi("hydrate", "--ref", away, ok=False).stdout, "")

    def test_reference_stops_before_a_legacy_case(self):
        log = self.brain / "log.md"
        with log.open("a") as out:
            out.write('\n## 2026-01-01-legacy · Other project\nmeta: decision · scope: repo/away · status: active\n'
                      '> "Hidden text" — User\n**Call:** Private decision.\n')
        case = self.khudi("hydrate", "--ref", self.case).stdout
        self.assertIn(self.words, case)
        self.assertNotIn("Hidden text", case)
        self.assertNotIn("Private decision", case)

    def test_topic_guidance_preserves_workspace_scope(self):
        for scope, shape in (("personal", "diamond"), ("studio", "square")):
            self.khudi("remember", f"Choose {shape} bullets.", "--topic", "design",
                       "--scope", "repo/" + scope, "--call", f"Use {shape} bullets.")
        for text in (self.mcp("bullets", task="design", scope="repo/studio"),
                     self.khudi("hydrate", "--offline", "--scope", "repo/studio", "--task", "design", "bullets").stdout):
            guidance = text.split("Khudi recall (")[0]
            self.assertIn("Use square bullets.", guidance)
            self.assertNotIn("diamond", guidance)

    def test_one_hop_in_both_directions_on_each_interface(self):
        for query in ("exhibition posters", "bylines"):
            for out in (self.hook(query, sid=query), self.mcp(query),
                        self.khudi("hydrate", "--offline", "--no-core", query).stdout):
                self.assertIn(self.words, out)
                self.assertIn(self.event, out)
                self.assertIn("Credit the photographer", out)
                self.assertIn("Earlier AI interpretation (tentative): Maybe she dislikes surprises.", out)
                self.assertNotIn("[skill:", out)
        self.assertNotIn("dislikes surprises", self.mcp("dislikes surprises"))
        self.assertIn(self.words, self.mcp("bylines", limit=1))
        self.assertNotIn("Credit the photographer", self.mcp("bylines", limit=1))

    def test_follows_only_the_matching_line_and_its_live_local_sources(self):
        other, *_ = remember(self.brain, "A different group.", "", did="I prepared a map.", scope="repo/elsewhere")
        old, *_ = remember(self.brain, "Replace this.", "Keep it.")
        remember(self.brain, "Gone.", "Retire it.", supersedes=old)
        self.book.write_text(
            f"## publishing\n- Check dimensions. (from: {other})\n"
            f"- Hidden photographers. (from: {old}, {other}, {self.case})\n"
            f"- Credit photographers. (from: {self.case})\n"
            f"- Add captions. (from: {other}; overrules: {self.case})\n"
        )
        out = self.hook("photographers")
        self.assertIn(self.words, out)
        for phrase in ("Replace this", "A different group", "Check dimensions", "Add captions", "Hidden photographers"):
            self.assertNotIn(phrase, out)
        self.assertNotIn(self.words, self.hook("captions", sid="two"))
        self.assertNotIn("Check dimensions", self.hook("Why did you do that?"))

    def test_a_named_topic_beats_a_passing_mention_in_the_project(self):
        remember(self.brain, "Check the spelling.", "", did="I published a recipe.", scope="repo/lab")
        self.hook("bylines")
        out = self.hook("What was my concern with publishing?")
        self.assertIn("Credit the photographer", out)
        self.assertIn(self.words, out)
        self.assertNotIn("recipe", out)

    def test_direct_skill_lookups_survive_conversational_filtering(self):
        for query, skill in (("improve", "improve"), ("khudi-improve", "improve"),
                             ("make-layer", "make-layer"), ("skill improve", "improve")):
            self.assertIn(f"[skill:{skill}/", self.mcp(query, limit=1), query)
        self.assertNotIn("[skill:", self.hook("improve"))
        self.assertNotIn("[skill:", self.mcp("Please improve that."))

    def test_distinctive_word_in_a_long_request_and_follow_up(self):
        self.assertIn(self.words, self.hook("Could you prepare the bylines for our summer issue?"))
        self.assertIn(self.event, self.hook("Should I cut them?"))
        self.assertNotIn(self.words, self.hook("Should I cut them?"))
        self.assertNotIn(self.words, self.hook("Could you prepare a summer meal?"))

    def test_core_and_topic_preserve_the_end_of_a_long_call(self):
        from khudilib.core import build_core, topic_text

        call = "On the receipt list " + "the item and its supplier, " * 9 + "except anonymous gifts."
        remember(self.brain, "Watch the exceptions.", call, topic="receipts")
        self.assertIn(call, build_core(self.brain)[0])
        self.assertIn(call, topic_text(self.brain, "receipts"))

    def test_hooks_and_text_lookups_retain_ids_without_prompt_text(self):
        prompt = "private phrase about exhibition posters"
        self.hook(prompt)
        self.mcp(prompt, session_id="tool")
        self.khudi("hydrate", "--offline", "--session", "cli", prompt)
        states = list((self.home / ".khudi/sessions").glob("*.json"))
        self.assertEqual(len(states), 3)
        for state in states:
            self.assertNotIn("private phrase", state.read_text())
            self.assertIn(self.case, state.read_text())

    def test_principle_keeps_its_limits_when_linked_from_a_quote(self):
        (self.brain / "WISDOM.md").write_text(
            f"1. **Preserve attribution.** (from: {self.case})\n   Limits: Honour anonymity.\n"
        )
        self.book.write_text("")
        self.hook("")
        out = self.hook("bylines")
        self.assertIn("Honour anonymity", out)
        self.assertIn(self.words, out)
        self.assertIn(self.event, self.mcp("attribution"))

    def test_a_follow_up_is_local_one_time_and_rechecked(self):
        self.assertIn(self.words, self.hook("exhibition posters"))
        question = "Is that really what I meant?"
        self.assertNotIn(self.words, self.hook(question, sid="two"))
        self.assertNotIn(self.words, self.hook(question, scope="repo/other"))
        self.assertIn(self.words, self.hook(question))
        self.assertNotIn(self.words, self.hook(question))
        self.assertIn(self.words, self.mcp("bylines", session_id="review"))
        self.assertIn(self.words, self.mcp(question, session_id="review"))
        self.hook("bylines", sid="three")
        remember(self.brain, "Use the new layout.", "Update the layout.", supersedes=self.case)
        self.assertNotIn(self.words, self.hook(question, sid="three"))

    def test_silence_new_topics_and_compaction(self):
        for n, q in enumerate(["Thanks for that", "Yes", "Will it rain tomorrow?", "Train times",
                               "Phone case", "dislikes surprises", "No results on this subject"]):
            sid = str(n)
            self.hook("bylines", sid)
            self.assertNotIn(self.words, self.hook(q, sid), q)
        self.hook("bylines", sid="")
        self.assertNotIn(self.words, self.hook("Why?", sid=""))
        self.hook("bylines")
        self.hook("")
        self.assertIn(self.event, self.hook("bylines"))

    def test_no_prompt_is_saved_for_an_automatic_thread(self):
        self.env["CODEX_THREAD_ID"] = "abc"
        self.khudi("hydrate", "--offline", "private phrase exhibition posters")
        self.assertIn(self.words, self.khudi("hydrate", "--offline", "Why?").stdout)
        for p in (self.home / ".khudi/sessions").glob("*.json"):
            self.assertNotIn("private phrase", p.read_text())
        k = conversation(self.brain, "global", "abc")
        record_turn(k, "", [self.case], now=0, focus=self.case)
        self.assertFalse(load_session(k, now=3600)["focus"])
        self.assertFalse(load_session(conversation(self.home, "global", "abc"), now=1)["focus"])
        with patch("khudilib.session._sessions_dir", return_value=self.book):
            self.assertIn(self.words, self.mcp("bylines", session_id="blocked"))

    def test_redact_a_linked_passage_before_clipping(self):
        dnc_add(self.brain, kind="email", value="sam.ortiz@example.org")
        self.book.write_text("## publishing\n- " + "spacing " * 25 + f"contact sam.ortiz@example.org later. (from: {self.case})\n")
        out = self.hook("bylines")
        self.assertIn("spacing", out)
        self.assertNotIn("sam.ortiz", out)

    def test_no_conclusion_can_displace_evidence_or_choose_between_readings(self):
        def case(n, reading):
            body = f'> "Words {n}" — User\n**Did:** Event {n}.\n{reading}'
            return SearchHit(BrainObject(str(n), "log", "Title", body, "log.md"), 1)

        label = "**Read:** *Agent interpretation.*"
        first = case(1, label + " A possible reason.")
        second = case(2, label + " Another reason.")
        out = format_context([first, second])
        self.assertIn("A possible reason.", out)
        self.assertNotIn("Another reason.", out)
        short = format_context([first, second], budget_bytes=len(out.encode()) - 1)
        self.assertIn("Event 2.", short)
        self.assertNotIn("possible reason", short)
        for reading in (label, label + " One.\n" + label + " Two.", label + " One." * 100):
            self.assertNotIn("One.", format_context([case(1, reading)]))
        self.assertNotIn("interpretation", format_context([case(1, label)]))
        continued = case(1, label + " All posters.\n\n    Except the unapproved drafts.")
        self.assertIn("in log.md", format_context([continued]))
        self.assertNotIn("All posters", format_context([continued]))
        first.cross_scope = True
        self.assertNotIn("possible reason", format_context([first]))

    def test_memos_and_older_quotes_do_not_leak_unlabelled_readings(self):
        for cross in (True, False):
            for quote in ('> "Maybe." — Customer', "quote: house text", "quote: none on file"):
                body = f"{quote}\n**Read:** *Agent interpretation.* Perhaps.\n    Or not.\n**Did:** Printed posters."
                hit = SearchHit(BrainObject("1", "log", "Note", body, "log.md"), 1, cross_scope=cross)
                out = format_context([hit])
                self.assertIn("Printed posters.", out)
                for phrase in ("User:", "Perhaps.", "Or not."):
                    self.assertNotIn(phrase, out)
        # Single-line reading on a personal memo must also never leak tentative AI interpretation.
        personal_memo = SearchHit(
            BrainObject("2", "log", "Note", "quote: house text\n**Memo text:** Copied memo.\n**Read:** *Agent interpretation.* Unverified guess.", "log.md"),
            1,
            cross_scope=False,
        )
        self.assertNotIn("Unverified guess", format_context([personal_memo]))

    def test_the_reading_respects_a_later_block(self):
        remember(self.brain, "Try again.", "", did="I made a timetable.", read="Maybe Sam Ortiz prefers mornings.")
        dnc_add(self.brain, kind="name", value="Sam Ortiz")
        out = self.mcp("timetable")
        self.assertIn("Maybe [REDACTED-DNC] prefers mornings.", out)
        self.assertNotIn("Sam Ortiz", out)

    def test_record_only_entries_that_fit(self):
        hits = [SearchHit(BrainObject(str(n), "brief", "📚" * 200, "📚" * 200, "notes"), 1) for n in range(3)]
        shown = []
        out = format_context(hits, query="📚" * 2000, shown=shown)
        self.assertLessEqual(len(out.encode()), 1536)
        self.assertEqual(shown, ["0"])
        self.assertNotIn("[1]", out)
