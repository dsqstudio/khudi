"""What the AI sees when a previous decision has an exception."""
from test_v07_setup_layers_migration import Isolated

from khudilib.append import remember
from khudilib.people import dnc_add
from khudilib.store import BrainObject, SearchHit, SQLiteFTSStore, format_context


class TestRecallEdges(Isolated):
    def test_a_clipped_title_is_never_the_decision(self):
        self.khudi("init")
        call = "Keep senders’ names and return addresses on every invoice we mail except anonymous donations."
        remember(self.brain, "Do keep the names.", call, did="I removed every name.", scope="repo/letters")
        for scope in ("repo/letters", "repo/accounts"):
            text = self.khudi("hydrate", "--offline", "--no-core", "--scope", scope, "anonymous donations").stdout
            self.assertIn(call, text)
            self.assertEqual(text.count("Keep senders"), 1)
            self.assertIn("Do keep the names.", text)
            self.assertIn("I removed every name.", text)
            if scope == "repo/accounts":
                self.assertIn("other workspace: repo/letters", text)

    def test_an_earlier_action_and_cause_can_find_the_case_without_becoming_rules(self):
        self.khudi("init")
        remember(self.brain, "Keep their names.", "Credit the writers.", did="I cut the bylines.",
                 cause="I followed the template.", next_time="Check the masthead with Sam Ortiz.",
                 read="Perhaps the reader prefers detail.")
        dnc_add(self.brain, kind="name", value="Sam Ortiz")
        for query in ("masthead", "template"):
            out = self.khudi("hydrate", "--offline", "--no-core", query).stdout
            self.assertIn("Earlier AI (next time): Check the masthead with [REDACTED-DNC].", out)
            self.assertIn("Earlier AI (cause): I followed the template.", out)
            self.assertIn("Earlier AI interpretation (tentative): Perhaps", out)
            self.assertNotIn("Sam Ortiz", out)
        self.assertNotIn("Credit the writers.", self.khudi("hydrate", "--offline", "--no-core", "prefers detail").stdout)

    def test_even_on_a_tight_budget_guidance_keeps_its_qualifications(self):
        rule = "Show the names of all the contributors.\n    Except anonymous donors."
        edges = "**Limits:** Printed programmes only.\n**Counterexample:** The online credits."
        body = f'> "Keep their names." — User\n**Call:** {rule}\n{edges}\n**Did:** I removed the names.'
        hit = SearchHit(BrainObject("entry", "log", "Show the names...", body, "log.md"), 1)
        store = SQLiteFTSStore(":memory:")
        self.addCleanup(store.close)
        store.upsert(hit.obj)
        self.assertTrue(store.search("anonymous donors", for_context=True))
        self.assertFalse(store.search("counterexample", for_context=True))
        for budget in range(350):
            out = format_context([hit], budget_bytes=budget)
            self.assertLessEqual(len(out.encode()), budget)
            if "Show the names" in out:
                for part in ("Except anonymous donors.", "Printed programmes only.", "The online credits."):
                    self.assertIn(part, out)
        self.assertIn("Show the names", out)
        hit.obj.body = body.replace(rule, "Very long. " * 300)
        out = format_context([hit])
        self.assertIn("Keep their names.", out)
        self.assertIn("log.md", out)
        self.assertNotIn("Very long.", out)
        self.assertNotIn("Show the names", out)

    def test_a_principle_is_kept_with_its_limits(self):
        body = "**Give credit.** " + "A reason. " * 25 + "\n   - **Limits:** Respect anonymity."
        hit = SearchHit(BrainObject("wisdom:1", "wisdom", "Give credit", body, "WISDOM.md"), 1)
        self.assertIn("Respect anonymity.", format_context([hit]))
        self.assertNotIn("Give credit", format_context([hit], budget_bytes=200))
