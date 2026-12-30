"""A proposed interpretation, its boundary and the person's right to withdraw it."""
from __future__ import annotations

import json
import shutil
from unittest import mock

from test_v07_setup_layers_migration import Isolated

from khudilib.append import AppendError, remember
from khudilib.curate import curate
from khudilib.config import atomic_write
from khudilib.mcp import handle_tool_call
from khudilib.people import dnc_add


class TestControl(Isolated):
    def setUp(self):
        super().setUp()
        self.khudi("init")
        self.book = self.brain / "playbooks.md"
        self.journal = self.brain / "dreams.md"
        self.line = "For wall labels keep supplied credits. Anonymous entries stay anonymous."
        self.ids = [remember(self.brain, s, "", did="I shortened a catalogue.")[0] for s in
                    ("Keep the photographer.", "You lost the byline again.")]
        self.add = dict(topic="publishing", text=self.line, sources=self.ids)

    def mcp(self, action="withdraw", **kw):
        return handle_tool_call("khudi_curate", {"action": action, "topic": "publishing", **kw},
                                brain_dir=self.brain, db_path=self.home / "store.sqlite", prof_cfg={})

    def preview(self):
        data, error = self.mcp()
        self.assertFalse(error, data)
        result = json.loads(data)
        self.assertIn(self.line, result["lines"][0]["text"])
        return dict(expected=result["expected"], line_id=result["lines"][0]["line_id"], user_confirmed=True)

    def test_local_replay_is_read_only(self):
        before = {p: p.read_bytes() for p in self.brain.glob("*.md")}
        checks = ["Shorten these wall labels.", "Format an anonymous submission.", "Price a new bicycle."]
        data, error = self.mcp("playbook", **self.add, dry_run=True, checks=checks)
        self.assertFalse(error, data)
        result = json.loads(data)
        self.assertEqual([r["line_found"] for r in result["before"]], [False] * 3)
        self.assertEqual([r["line_found"] for r in result["proposed"]], [True, True, False])
        self.assertTrue(result["proposed"][0]["source_found"])
        cmd = ["dream", "--try-playbook", "publishing", "--text", self.line]
        for sid in self.ids:
            cmd.extend(["--source", sid])
        for q in checks:
            cmd.extend(["--check", q])
        self.assertEqual(json.loads(self.khudi(*cmd).stdout), result)
        self.assertTrue(self.mcp("playbook", **self.add, checks=checks)[1])
        self.assertEqual({p: p.read_bytes() for p in self.brain.glob("*.md")}, before)

    def test_exact_removal_preserves_bytes_and_stops_a_repeat(self):
        self.book.write_bytes(b"# Book\r\n\r\n## publishing\r\n- Another line.\r\n")
        curate(self.brain, "playbook", **self.add)
        original = self.book.read_text().replace("\n", "\r\n").encode() + b"\r\n## layout\r\n- Leave this alone."
        self.book.write_bytes(original)
        log = (self.brain / "log.md").read_bytes()
        opts = self.preview()
        self.assertFalse(self.mcp(**opts, dry_run=True)[1])
        self.assertEqual(self.book.read_bytes(), original)
        out, error = self.mcp(**opts)
        self.assertFalse(error, out)
        self.assertEqual(self.book.read_bytes(), b"".join(r for r in original.splitlines(True) if self.line.encode() not in r))
        self.assertEqual((self.brain / "log.md").read_bytes(), log)
        self.assertTrue(self.mcp(**opts)[1])
        self.assertEqual(self.journal.read_text().count("Withdrawn from publishing"), 1)
        self.assertNotIn(self.line, self.khudi("hydrate", "--offline", "--task", "publishing", "wall labels").stdout)
        self.assertNotIn(self.line, self.khudi("hydrate", "--offline", "wall labels").stdout)
        self.assertTrue(self.mcp("playbook", sources=self.ids[::-1], text="Paraphrase.")[1])
        later = remember(self.brain, "Actually, bring those credits back.", "", did="Left out the credit.")[0]
        self.assertTrue(self.mcp("playbook", sources=self.ids + [later], text=self.line)[1])
        self.assertFalse(self.mcp("playbook", sources=self.ids + [later], text=self.line, user_confirmed=True)[1])

    def test_cli_fails_closed_then_withdraws(self):
        curate(self.brain, "playbook", **self.add)
        cmd = ["dream", "--withdraw", "publishing", "--json"]
        data = json.loads(self.khudi(*cmd).stdout)
        args = ["--line", data["lines"][0]["line_id"], "--expected", data["expected"]]
        self.assertNotEqual(self.khudi(*cmd, *args, ok=False).returncode, 0)
        out = self.khudi(*cmd, *args, "--confirm")
        self.assertEqual(json.loads(out.stdout)["withdrawn"], args[1])
        self.assertEqual(json.loads(self.khudi(*cmd).stdout)["lines"], [])
        self.assertNotIn(self.line, self.book.read_text())

    def test_stale_ambiguous_and_cross_profile_previews(self):
        curate(self.brain, "playbook", **self.add)
        opts = self.preview()
        self.assertTrue(self.mcp(**{**opts, "user_confirmed": "yes"})[1])
        clone = self.home / "other"
        shutil.copytree(self.brain, clone)
        with self.assertRaises(AppendError):
            curate(clone, "withdraw", topic="publishing", **opts)
        remember(self.brain, "Another correction.", "Keep it.")
        self.assertTrue(self.mcp(**opts)[1])
        opts = self.preview()
        self.book.write_text(self.book.read_text() + "\n")
        self.assertTrue(self.mcp(**opts)[1])
        self.book.write_text(self.book.read_text() * 2)
        self.assertTrue(self.mcp(**self.preview())[1])
        self.assertEqual(self.book.read_text().count(self.line), 2)

    def test_restart_after_failed_book_write(self):
        curate(self.brain, "playbook", **self.add)
        opts = self.preview()

        def write(path, *args, **kw):
            if path == self.book:
                raise OSError("read only")
            return atomic_write(path, *args, **kw)

        with mock.patch("khudilib.playbooks.atomic_write", write):
            message, error = self.mcp(**opts)
            self.assertTrue(error)
            self.assertIn("could still be active", message)
        self.assertIn(self.line, self.book.read_text())
        self.assertFalse(self.mcp(**self.preview())[1])
        self.assertEqual(self.journal.read_text().count("Withdrawn from publishing"), 1)

    def test_support_and_scope(self):
        scoped = remember(self.brain, "This project only.", "Keep its logo.", scope="repo/alpha")[0]
        for sources in ([scoped, *self.ids], [self.ids[0]] * 2, self.ids[:1]):
            self.assertTrue(self.mcp("playbook", sources=sources, text=self.line)[1])
        rule = remember(self.brain, "A firm rule.", "Never invent a name.", kind="rule")[0]
        self.assertFalse(self.mcp("playbook", sources=[rule], text=self.line)[1])

    def test_blocked_source_cannot_support_a_trial(self):
        identifier = remember(self.brain, "Keep Jordan Patel in the credits.", "", did="I removed a name.")[0]
        dnc_add(self.brain, kind="name", value="Jordan Patel")
        for request in ({}, {"checks": ["credits", "elsewhere"], "dry_run": True}):
            text, error = self.mcp("playbook", text=self.line, sources=[identifier, self.ids[0]], **request)
            self.assertTrue(error)
            self.assertNotIn("Jordan Patel", text)
            self.assertNotIn(self.line, self.book.read_text())

    def test_withheld_line_cannot_be_previewed_or_withdrawn(self):
        curate(self.brain, "playbook", **self.add)
        opts = self.preview()
        with mock.patch("khudilib.playbooks.scrub_dnc_text", return_value="[REDACTED-DNC]"):
            self.assertNotIn(self.line, self.mcp()[0])
            self.assertTrue(self.mcp(**opts)[1])

    def test_withdrawal_follows_shared_evidence_and_repeated_text_across_topics(self):
        curate(self.brain, "playbook", **self.add)
        self.assertFalse(self.mcp(**self.preview())[1])
        more = [remember(self.brain, q, "Keep it.")[0] for q in ("Third case.", "Fourth case.")]
        for ids, text in ((self.ids, "Reworded."), ([self.ids[0], more[0]], "Reworded."),
                          (more, "  " + self.line.upper())):
            self.assertTrue(self.mcp("playbook", topic="layout", text=text, sources=ids)[1])
        self.assertTrue(self.mcp("playbook", topic="layout", text=self.line, sources=self.ids, user_confirmed=True)[1])
        self.assertFalse(self.mcp("playbook", topic="layout", text="Unrelated.", sources=more)[1])
        self.assertFalse(self.mcp("playbook", topic="layout", text=self.line, sources=more, user_confirmed=True)[1])

    def test_legacy_heading_and_bare_ids_with_indented_limits_are_one_choice(self):
        lead = "## Social Media\r\n- Uncited note.\r\n"
        rule = f"- {self.line} {self.ids[0]}\r\n  - **Limits:** Only in print. {self.ids[1]}\r\n"
        tail = "\r\n## Layout\r\n- Keep me."
        self.book.write_bytes((lead + rule + tail).encode())
        cmd = ["dream", "--withdraw", "social-media"]
        result = json.loads(self.khudi(*cmd, "--json").stdout)
        self.assertEqual(result["lines"][0]["text"], rule.rstrip())
        self.assertEqual(result["lines"][0]["sources"], self.ids)
        self.assertIn("playbooks.md:2", self.khudi(*cmd).stdout)
        opts = ["--line", result["lines"][0]["line_id"], "--expected", result["expected"], "--confirm"]
        self.book.write_bytes((lead + rule.replace("print", "images") + tail).encode())
        self.assertNotEqual(self.khudi(*cmd, *opts, ok=False).returncode, 0)
        self.book.write_bytes((lead + rule + tail).encode())
        self.khudi(*cmd, *opts)
        self.assertEqual(self.book.read_bytes(), (lead + tail).encode())
        self.assertTrue(self.mcp("playbook", sources=self.ids, text="Reworded.")[1])
