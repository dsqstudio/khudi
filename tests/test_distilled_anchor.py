"""Independent evidence counts for a one-word link in a longer request."""
import json

from test_v07_setup_layers_migration import Isolated
from khudilib.append import remember


class TestDistilledAnchor(Isolated):
    query = "Could you prepare the bylines for our summer issue?"

    def setUp(self):
        super().setUp()
        self.khudi("init")
        self.words = "Where did the names go?"
        self.entry = remember(self.brain, self.words, "", did="I removed the bylines from the newsletter.")[0]
        self.book = self.brain / "playbooks.md"

    def add_line(self, ref, extra=""):
        self.book.write_text(f"## publishing\n- Keep the bylines intact. (from: {ref})\n{extra}")

    def hook(self, query=None, session="one"):
        def event(kind):
            return self.khudi("hook", "--offline", "--scope", "repo/lab", stdin=json.dumps({
                "session_id": session, "hook_event_name": kind,
                "prompt": (query or self.query) if kind == "UserPromptSubmit" else ""
            })).stdout
        event("SessionStart")
        return event("UserPromptSubmit")

    def test_learning_preserves_recall(self):
        self.assertIn(self.words, self.hook())
        self.add_line(self.entry)
        seen = self.hook(session="two")
        self.assertIn(self.words, seen)
        self.assertIn("Keep the bylines intact", seen)

    def test_cli(self):
        self.add_line(self.entry)
        seen = self.khudi("hydrate", "--offline", "--no-core", self.query).stdout
        self.assertIn(self.words, seen)
        self.assertIn("Keep the bylines intact", seen)

    def test_independent_evidence(self):
        self.add_line(self.entry)
        remember(self.brain, "Different publication.", "", did="I printed the bylines upside down.")
        self.assertFalse(self.hook())

    def test_unrelated(self):
        self.add_line(self.entry)
        self.assertFalse(self.hook("Could you prepare a summer meal for our guests?"))

    def test_ambiguous(self):
        self.add_line(self.entry, f"- List the bylines alphabetically. (from: {self.entry})")
        self.assertFalse(self.hook())

    def test_other_source(self):
        other = remember(self.brain, "Show credits.", "", did="I cut the names.")[0]
        self.add_line(other)
        self.assertFalse(self.hook())

    def test_overrules(self):
        other = remember(self.brain, "Show credits.", "", did="I cut the names.")[0]
        self.add_line(f"{other}; overrules: {self.entry}")
        self.assertFalse(self.hook())

    def test_later_overrule_does_not_restore_old_evidence(self):
        other = remember(self.brain, "Protect identities.", "", did="I removed the initials.")[0]
        self.add_line(self.entry, f"- Protect identities. (from: {other}; overrules: {self.entry})")
        self.assertFalse(self.hook())

    def test_workspace(self):
        other = remember(self.brain, "Check spelling.", "", did="I cut the endnotes.", scope="repo/another")[0]
        self.book.write_text(f"## publishing\n- Keep the endnotes intact. (from: {other})\n")
        self.assertFalse(self.hook(self.query.replace("bylines", "endnotes")))

    def test_two_terms_control(self):
        self.add_line(self.entry)
        self.assertIn(self.words, self.hook("Could you prepare the bylines for our summer newsletter?"))
