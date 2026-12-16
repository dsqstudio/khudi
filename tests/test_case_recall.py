"""Can a different AI recover the event without inheriting the first AI's assumption?"""
from __future__ import annotations

import json
import shutil

from test_v07_setup_layers_migration import Isolated

from khudilib.core import REALIGN, build_core, topic_text
from khudilib.mcp import SERVER_INSTRUCTIONS, handle_tool_call


class TestCaseRecall(Isolated):
    def setUp(self):
        super().setUp()
        (self.home / ".cursor").mkdir()
        self.khudi("init")

    def tool(self, name, **kwargs):
        return handle_tool_call(name, kwargs, brain_dir=self.brain, db_path=self.home / "db", prof_cfg={})

    def test_a_quote_after_a_call_is_never_standing_guidance(self):
        from khudilib.append import append_entry

        append_entry(self.brain, "### 2026-05-12-a-note · An observation\n"
                     "meta: decision · task: notes · lanes: all · tags: notes · status: active\n"
                     "by: agent · source: chat · supersedes: —\n"
                     '**Call:** Case only.\n> "Keep this in the case." — User\n**Did:** I moved the notes.')
        core, ids = build_core(self.brain)
        self.assertNotIn("Keep this in the case", core)
        self.assertNotIn("2026-05-12-a-note", ids)
        self.assertNotIn("Case only.", topic_text(self.brain, "notes"))

    def test_a_case_can_wait_for_a_better_reading(self):
        words = '“Everyone”  ·  Who did we leave out?'
        event = "The guest list went from twelve to eight."
        source = "chat 12 May, invitations"
        self.khudi("remember", words, "--did", event, "--source", source, "--topic", "invites", "--read", "Perhaps the venue was too small.")
        log = (self.brain / "log.md").read_text()
        self.assertIn(f'> "{words}" — User', log)
        self.assertIn(source, log)
        self.assertIn("Perhaps the venue", log)
        self.khudi("lint")
        self.assertFalse(build_core(self.brain)[1])
        self.assertNotIn("Case only", topic_text(self.brain, "invites"))
        text, err = self.tool("khudi_hydrate", task="invites", query="guest list")
        self.assertFalse(err, text)
        self.assertIn(event, text)
        self.assertIn(words, text)
        self.assertIn("Earlier AI interpretation (tentative): Perhaps the venue was too small.", text)
        self.assertLess(text.index(event), text.index("Perhaps the venue"))
        self.assertNotIn("Perhaps the venue", self.khudi("dream", "--cases").stdout)
        self.assertIn(REALIGN, text)
        self.assertIn(REALIGN, SERVER_INSTRUCTIONS)
        for args in [(), ("--did", event, "--kind", "rule"), ("--did", event, "--next", "Ban small venues.")]:
            self.khudi("remember", words, *args, ok=False)
        self.assertEqual((self.brain / "log.md").read_text(), log)

    def test_the_hook_shows_evidence_even_when_the_call_arrived_at_start(self):
        quote = "Where did the neighbours go? " + "A long message. " * 30
        text, err = self.tool("khudi_append", quote=quote, call="Keep the names.", topic="writing",
                              did="The newsletter lost the bylines.", source="chat, 12 May", read="Guessed a motive.")
        self.assertFalse(err, text)
        self.assertIn("source: chat, 12 May", (self.brain / "log.md").read_text())

        def hook(prompt):
            return self.khudi("hook", "--offline", stdin=json.dumps({
                "session_id": "same", "prompt": prompt, "hook_event_name": "UserPromptSubmit" if prompt else "SessionStart"
            })).stdout

        start = hook("")
        self.assertIn("Keep the names.", start)
        self.assertNotIn("bylines", start)
        out = hook("newsletter")
        self.assertIn("Where did the neighbours go?", out)
        self.assertIn("The newsletter lost the bylines.", out)
        self.assertIn("Earlier AI interpretation (tentative): Guessed a motive.", out)
        self.assertNotIn("bylines", hook("yes"))

    def test_mcp_can_defer_but_cannot_replace_a_rule_with_a_guess(self):
        old = self.khudi("remember", "keep it", "--call", "Keep the map.", "--kind", "rule").stdout.split()[-1]
        args = dict(quote="What happened to the scale?", did="I cropped the map.", source="chat about maps")
        self.assertFalse(self.tool("khudi_append", **args)[1])
        self.assertIn("source: chat about maps", (self.brain / "log.md").read_text())
        self.khudi("remember", args["quote"], "--did", args["did"], "--supersedes", old, ok=False)
        self.assertTrue(self.tool("khudi_append", **dict(args, did="password=blocked1234"))[1])
        self.assertEqual(build_core(self.brain)[1], {old})

    def test_cases_from_different_machines_survive_the_merge(self):
        for host in ("desk", "laptop"):
            self.khudi("remember", "Look again.", "--did", f"Edited the {host} setup.", "--inbox", host)
        self.khudi("merge-inbox")
        cases = json.loads(self.khudi("dream", "--cases", "--json").stdout)["cases"]
        self.assertEqual({c["agent_did"] for c in cases}, {"Edited the desk setup.", "Edited the laptop setup."})

    def test_linting_another_directory_cannot_change_the_live_rules(self):
        rule = self.home / ".cursor/rules/khudi.mdc"
        other = self.home / "other"
        shutil.copytree(self.brain, other)
        before = rule.read_text().replace("Read first.", "Earlier version.")
        rule.write_text(before)
        self.khudi("lint", "--dir", str(other))
        self.khudi("dream", "--cases")
        self.assertEqual(rule.read_text(), before)

    def test_a_dated_note_or_failed_check_cannot_hide_unfinished_work(self):
        self.khudi("remember", "Who was left out?", "--did", "I cut the list.")
        (self.brain / "dreams.md").write_text("## 2099-12-31 · Draft\n")
        (self.brain / "playbooks.md").write_text("## guests\n- Broken. (from: 2025-05-01-missing)\n")
        self.khudi("dream", "--mark-done", ok=False)
        self.assertTrue(self.tool("khudi_dream", action="mark_done")[1])
        status = json.loads(self.khudi("dream", "--status", "--json").stdout)
        self.assertIsNone(status["last_success"])
        self.assertEqual(status["new_entries"], 1)
        self.assertFalse(status["cutoffs"])

    def test_new_cases_count_after_an_empty_pass_and_out_of_date_order(self):
        self.khudi("dream", "--mark-done")
        self.khudi("remember", "Where did they go?", "--did", "I cut the list.")
        self.assertEqual(json.loads(self.khudi("dream", "--json").stdout)["new_entries"], 1)
        log = self.brain / "log.md"
        with log.open("a") as out:
            out.write('\n### 2020-04-01-guest · Guest\nmeta: taste · task: parties · lanes: all · tags: guest · status: active\n'
                      'by: agent · source: invitation · supersedes: —\n> "Two" — User\n**Call:** Invite two.\n')
        self.khudi("dream", "--index")
        text, err = self.tool("khudi_dream", action="mark_done", cutoffs={"log": "2020-04-01"})
        self.assertFalse(err, text)
        self.assertEqual(json.loads(self.khudi("dream", "--json").stdout)["new_entries"], 1)
