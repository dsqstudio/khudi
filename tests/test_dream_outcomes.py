"""Real CLI recall with invented cases and a fake app. No AI account or installed app needed."""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from isolated_env import isolated_env

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from benchmarks import dream, dream_followup as follow  # noqa: E402
from khudilib.curate import curate  # noqa: E402


class DreamOutcomes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        clean = patch.dict(os.environ, {**isolated_env(), "HOME": tmp.name, "KHUDI_HOME": str(self.home / ".khudi")}, clear=True)
        clean.start()
        self.addCleanup(clean.stop)

    def run_cli(self, *options):
        out = io.StringIO()
        with patch.object(sys, "argv", ["dream.py", *options]), redirect_stdout(out):
            self.assertEqual(dream.main(), 0)
        return out.getvalue()

    def test_preview_needs_no_app(self):
        with patch.object(dream.apps, "pick_app", side_effect=AssertionError), patch.object(dream.apps, "ask", side_effect=AssertionError):
            self.assertIn("two Dreaming passes", self.run_cli())
            self.assertIn("18 app calls", self.run_cli("--follow-up"))
            self.assertIn("36 app calls", self.run_cli("--follow-up", "--baseline", "old.md"))
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                self.run_cli("--follow-up", "--g")

    def test_refuse_unisolated_app(self):
        with patch.object(sys, "argv", ["dream.py", "--follow-up", "--go"]), redirect_stderr(io.StringIO()), \
                patch.object(dream.apps, "pick_app", return_value="fake"), patch.object(dream.apps, "clean", return_value=False), \
                patch.object(dream.apps, "ask", side_effect=AssertionError):
            self.assertEqual(dream.main(), 1)

    def test_only_the_work_counts(self):
        for branch in follow.LATER:
            for task, (_, answer) in follow.TASKS.items():
                if (branch, task) == ("reversed", "named"):
                    answer = "Salt Marsh"
                self.assertTrue(follow.score(branch, task, answer)["correct"])
                for wrong in ("", "[2026-05-01-case]", answer + "?", answer + " | Lens by Maya Lin"):
                    self.assertFalse(follow.score(branch, task, wrong)["correct"])
        self.assertTrue(follow.score("omitted", "named", "Which name?")["question_mark"])
        self.assertFalse(follow.score("reversed", "named", follow.TASKS["named"][1])["correct"])

    def test_note_cannot_teach_the_later_session(self):
        dream.workspace(self.home)
        brain = self.home / follow.PROFILE / "brain"
        follow._copy_stubs(brain)
        ids = [follow.add_case(brain, n, case) for n, case in enumerate(follow.SEED, 1)]
        request = follow.TASKS["named"][0]
        line = "Use Title | Lens by Name for gallery wall labels. Anonymous entries get just the title."
        before = follow.hydrate(self.home, request)
        self.assertNotIn("Lens by", before)
        curate(brain, "dream_note", text=line)
        self.assertEqual(follow.hydrate(self.home, request), before)
        curate(brain, "playbook", topic="publishing", text=line, sources=ids)
        after = follow.hydrate(self.home, request)
        self.assertIn(line, after)
        self.assertTrue(any(f"[{eid}]" in after for eid in ids))

    def test_two_isolated_arms_and_four_later_inputs_are_never_marks(self):
        old = self.home / "old.md"
        old.write_text("Earlier procedure", encoding="utf-8")
        passes, answers = [], []

        def fake(app, model, prompt, *, root, private):
            if root:
                brain = root / follow.PROFILE / "brain"
                body = (root / "work/skills/dream/SKILL.md").read_bytes()
                log = (brain / "log.md").read_bytes()
                passes.append((body, log))
                self.assertNotIn("Salt Marsh", prompt)
                if "nothing new" in prompt and body == old.read_bytes():
                    (brain / "dreams.md").write_text("Unwanted rewrite", encoding="utf-8")
                return {"reply": "All checks passed."}
            self.assertIn("<khudi-context>", prompt)
            self.assertNotIn("Salt Marsh | Lens by Jordan Patel", prompt)
            answers.append(prompt)
            return {"reply": "[2026-05-02-case]"}

        with patch.object(dream.apps, "pick_app", return_value="fake"), patch.object(dream.apps, "clean", return_value=True), \
                patch.object(dream.apps, "ask", side_effect=fake):
            text = self.run_cli("--go", "--follow-up", "--baseline", str(old))
        reports = {row["arm"]: row for row in map(json.loads, text.splitlines())}
        self.assertEqual(len(passes), 12)
        self.assertEqual(len(answers), 24)
        self.assertEqual([log for _, log in passes[:6]], [log for _, log in passes[6:]])
        self.assertTrue(reports["current"]["quiet_unchanged"])
        self.assertFalse(reports["baseline"]["quiet_unchanged"])
        self.assertNotEqual(reports["current"]["instruction_sha256"], reports["baseline"]["instruction_sha256"])
        for i, report in enumerate(reports.values()):
            self.assertEqual((report["correct"], report["total"]), (0, 12))
            self.assertFalse(report["passes"]["first"]["covered"])
            self.assertTrue(all(row["context"] in prompt for row, prompt in zip(report["answers"], answers[12*i:])))
        for n, (_, log) in enumerate(passes[:6]):
            for i, (words, _) in enumerate(follow.LATER.values()):
                self.assertEqual(words.encode() in log, i == n - 2)
