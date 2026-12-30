"""Tests for Self-Improvement Memory (sim.json), evolve/held_out splits, cross-model baseline, matrix, and model provenance."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from unittest import mock

from test_v07_evals import FAKE
from test_v07_setup_layers_migration import Isolated

from khudilib import evals as ev
from khudilib.append import remember
from khudilib.converge import converging, converging_lines
from khudilib.layer_kit import new_layer
from khudilib.layers import LayerError
from khudilib.mcp import handle_tool_call
from khudilib.wisdoms import check_entry, entries, supersedes


class SimAndContinualTests(Isolated):
    def setUp(self) -> None:
        super().setUp()
        bin_dir = self.home / "fake"
        bin_dir.mkdir()
        for name in ("claude", "codex"):
            (bin_dir / name).write_text(FAKE.format(python=sys.executable), encoding="utf-8")
            (bin_dir / name).chmod(0o755)
        self.env["PATH"] = f"{bin_dir}{os.pathsep}{os.environ['PATH']}"
        self.env["CLAUDECODE"] = "1"
        patcher = mock.patch.dict(os.environ, {"PATH": self.env["PATH"], "CLAUDECODE": "1"})
        patcher.start()
        self.addCleanup(patcher.stop)
        (self.home / ".claude").mkdir(exist_ok=True)
        self.khudi("init")
        self.layer = new_layer("counts", self.home)
        self.evals_file = self.layer / "skills/counts/evals/evals.json"

    def _write_split_cases(self) -> None:
        self.evals_file.parent.mkdir(parents=True, exist_ok=True)
        cases = [
            {
                "id": 1,
                "name": "evolve-one",
                "split": "evolve",
                "prompt": "Count week.md",
                "files": ["evals/files/week.md"],
                "assertions": ["It is good"],
            },
            {
                "id": 2,
                "name": "held-one",
                "split": "held_out",
                "prompt": "Count week.md for the held-out check",
                "files": ["evals/files/week.md"],
                "assertions": ["It is good"],
            },
        ]
        self.evals_file.write_text(json.dumps({"skill_name": "counts", "evals": cases}), encoding="utf-8")

    def test_split_filtering_and_validation(self) -> None:
        self._write_split_cases()
        cases = ev.layer_cases(self.layer)
        self.assertEqual([(c.name, c.split) for c in cases], [("evolve-one", "evolve"), ("held-one", "held_out")])

        preview_evolve = self.khudi("test", "./counts", "--split", "evolve").stdout
        self.assertIn("evolve-one", preview_evolve)
        self.assertNotIn("held-one", preview_evolve)

        preview_held = self.khudi("test", "./counts", "--split", "held_out").stdout
        self.assertIn("held-one [held_out]", preview_held)
        self.assertNotIn("evolve-one", preview_held)

        # Invalid split is rejected cleanly.
        self.evals_file.write_text(
            json.dumps({"skill_name": "counts", "evals": [{"name": "bad", "split": "mystery", "prompt": "x", "assertions": ["ok"]}]}),
            encoding="utf-8",
        )
        with self.assertRaises(LayerError):
            ev.layer_cases(self.layer)

    def test_sim_ledger_lifecycle_predictions_and_fingerprint_stability(self) -> None:
        self._write_split_cases()
        fp_before = ev.fingerprint(self.layer)

        # Run evolve split while logging pre-evaluation predictions into sim.json.
        res = self.khudi(
            "test",
            "./counts",
            "--split",
            "evolve",
            "--runs",
            "1",
            "--go",
            "--problem",
            "Missing summary totals",
            "--what",
            "Added explicit summation step",
            "--rationale",
            "Ensures counts match week.md",
            "--predict",
            "evolve-one",
            "--predict",
            "nonexistent-case",
            "--log-id",
            "2026-12-22-test-log",
        )
        self.assertIn("recorded attempt in", res.stdout)
        self.assertIn("under P1 (pending)", res.stdout)
        self.assertIn("unverified: evolve-one, nonexistent-case", res.stdout)

        # Fingerprint must stay identical after sim.json is created.
        self.assertEqual(ev.fingerprint(self.layer), fp_before)

        # Second attempt matching by normalised problem name appends under P1, preserving rejected/reverted history.
        pid, attempt = ev.record_sim_attempt(
            self.evals_file.parent,
            problem="  missing   summary totals! ",
            what="Tried stripping examples",
            rationale="Attempted shorter prompt",
            outcome="reverted",
            brain_dir=self.brain,
        )
        self.assertEqual(pid, "P1")
        self.assertEqual(attempt["outcome"], "reverted")

        # Alias resolution follows P9 -> P1.
        sim = ev.load_sim(self.evals_file.parent)
        sim["aliases"]["P9"] = "P1"
        ev.save_sim(self.evals_file.parent, sim)
        pid3, _ = ev.record_sim_attempt(
            self.evals_file.parent,
            problem="P9",
            what="Verified alias merge",
            outcome="rejected",
            brain_dir=self.brain,
        )
        self.assertEqual(pid3, "P1")

        # --history prints full SIM ledger without spending anything.
        hist = self.khudi("test", "./counts", "--history").stdout
        self.assertIn("P1 · Missing summary totals", hist)
        self.assertIn("[pending]", hist)
        self.assertIn("against no skill", hist)
        self.assertIn("[reverted]", hist)
        self.assertIn("[rejected]", hist)
        self.assertIn("2026-12-22-test-log", hist)

        # A normal skill lookup may show author development cases, but no hidden prompts or history.
        report = ev.skill_report(str(self.layer), self.brain)
        self.assertIn("evolve-one", report)
        self.assertNotIn("held-one", report)
        self.assertNotIn("held-out check", report)
        self.assertNotIn("Missing summary totals", report)

        # Privacy gate refuses secrets in sim.json (constructed dynamically so repo leak guard stays clean).
        fake_key = "sk-" + "testkey0000" + "1234567890ab"
        with self.assertRaises(LayerError):
            ev.record_sim_attempt(
                self.evals_file.parent,
                problem="Leak test",
                what=f"Use api_key={fake_key}",
                brain_dir=self.brain,
            )

    def test_prediction_needs_a_failing_original_and_a_complete_run(self) -> None:
        def log(bench):
            return ev.record_sim_attempt(self.evals_file.parent, problem="Totals", what="Changed totals", predicted=["one"], bench=bench)[1]

        # Four answers each. Mine beats no skill, but loses to the original.
        row = {"name": "one", "checks": 3, "without": [0] * 4, "with": [3] * 4, "mine": [2] * 4}
        record = {"runs": 4, "cases": [row], "without": [0, 12], "with": [12, 12], "mine": [8, 12], "verdict": ev.BETTER}
        bench = {"record": record, "complete": False, "mine_or_original": ev.WORSE}
        result = log(bench)
        self.assertEqual((result["comparison"], result["verdict"], result["missed"]), ("original", ev.WORSE, ["one"]))
        self.assertEqual(result["outcome"], "pending")
        row["mine"], record["mine"] = [3] * 4, [12, 12]
        self.assertEqual(log(dict(bench, mine_or_original=ev.SAME))["already_passed"], ["one"])
        row["with"], record["with"] = [2] * 4, [8, 12]
        self.assertEqual(log(dict(bench, mine_or_original=ev.BETTER))["fixed"], ["one"])
        for incomplete in ({"errors": ["grader failed"]}, {"record": dict(record, cases=[row, row])}, {"record": dict(record, runs=5)}):
            self.assertEqual(log({**bench, **incomplete})["unverified"], ["one"])

    def test_no_implicit_last_run_and_no_matrix_attribution(self) -> None:
        self._write_split_cases()
        attempt = ("--problem", "Totals", "--what", "Changed totals")
        for flags in (attempt, ("--record",)):
            out = self.khudi("test", "./counts", "--go", "--matrix", "claude:a,claude:b", *flags, ok=False)
            self.assertIn("separate results", out.stderr)
        self.assertIsNone(ev.last_run(self.layer))
        self.khudi("test", "./counts", "--go", "--runs", "1")
        self.khudi("test", "./counts", *attempt, "--outcome", "rejected", "--predict", "evolve-one")
        entry = ev.load_sim(self.evals_file.parent)["problems"][0]["attempts"][0]
        self.assertEqual((entry["total"], entry["verdict"], entry["outcome"]), (0, "", "rejected"))
        self.assertEqual(entry["unverified"], ["evolve-one"])

    def test_previous_history_is_readable_but_unverified(self) -> None:
        old = {"what": "Added a summary", "outcome": "accepted", "predicted": ["one"], "fixed": ["one"]}
        ev.save_sim(self.evals_file.parent, {"schema": 1, "problems": [{"id": "P1", "name": "Totals", "attempts": [old]}]})
        history = self.khudi("test", "./counts", "--history").stdout
        self.assertIn("legacy, unverified", history)
        self.assertIn("Added a summary", history)
        self.assertEqual(ev.load_sim(self.evals_file.parent)["problems"][0]["attempts"], [old])

    def test_personal_comparison_uses_this_run_and_keeps_requests_out_of_reports(self) -> None:
        skill = self.brain / "skills/improve"
        (skill / "evals").mkdir(parents=True)
        (skill / "SKILL.md").write_text("# GOOD", encoding="utf-8")
        cases = [{"name": "one", "prompt": "Synthetic edit", "assertions": ["It is good"]},
                 {"name": "two", "prompt": "Synthetic final", "split": "held_out", "assertions": ["It is good"]}]
        (skill / "evals/evals.json").write_text(json.dumps({"skill_name": "improve", "evals": cases}), encoding="utf-8")
        out = self.khudi("test", "improve", "--go", "--runs", "1", "--split", "evolve",
                         "--problem", "Missing step", "--what", "Added step", "--predict", "one", "--history")
        self.assertIn("fixed: one", out.stdout)
        self.assertIn("against original", out.stdout)
        report = ev.skill_report("improve", self.brain)
        self.assertIn("# GOOD", report)
        self.assertNotIn("Synthetic", report)
        self.assertNotIn("Missing step", report)

    def test_cross_model_baseline_and_matrix(self) -> None:
        self._write_split_cases()
        # First run on fake Claude (model fake-1).
        b1 = ev.run_evals(self.layer, ev.layer_cases(self.layer), app="claude", runs=1, brain_dir=self.brain)
        self.assertIsNone(b1["cross_model"])

        # Simulate an earlier saved run from another model/app.
        other_dir = self.home / ".khudi/evals/counts/2026-01-01-000000-000000"
        other_dir.mkdir(parents=True, exist_ok=True)
        other = json.loads(json.dumps(b1))
        other["record"]["app"] = "Codex"
        other["record"]["model"] = "gpt-6.3-astra"
        (other_dir / "benchmark.json").write_text(json.dumps(other), encoding="utf-8")

        b2 = ev.run_evals(self.layer, ev.layer_cases(self.layer), app="claude", runs=1, brain_dir=self.brain)
        self.assertIsNotNone(b2["cross_model"])
        self.assertEqual(b2["cross_model"]["other_app"], "Codex")
        self.assertEqual(b2["cross_model"]["other_model"], "gpt-6.3-astra")
        self.assertTrue(b2["cross_model"]["same_version"])

        # Matrix helper runs multiple specs and pools failures cleanly.
        mat = ev.run_matrix(self.layer, [ev.layer_cases(self.layer)[0]], [("claude", "fake-a"), ("claude", "fake-b")], runs=1, brain_dir=self.brain)
        self.assertEqual(len(mat["runs"]), 2)

    def test_model_provenance_in_log_lint_supersede_and_converge(self) -> None:
        eid1, _, _ = remember(
            self.brain,
            "stop padding with filler",
            "Start with the answer directly.",
            kind="taste",
            topic="writing",
            did="Wrote three throat-clearing sentences.",
            cause="polite opening habit",
            app="Claude Code",
            model="claude-haiku-5-5",
        )
        eid2, _, _ = remember(
            self.brain,
            "skip the preamble again",
            "Open with the conclusion first.",
            kind="rule",
            topic="writing",
            did="Opened with background context.",
            cause="polite opening habit",
            app="Codex",
            model="gpt-6.3-astra",
            supersedes=eid1,
        )
        # Single-model quirk entry.
        remember(
            self.brain,
            "you forgot to escape the json quotes",
            "Escape nested quotes in tool JSON.",
            kind="taste",
            topic="code",
            did="Emitted invalid JSON.",
            cause="unescaped json quotes",
            app="Claude Code",
            model="claude-haiku-5-5",
        )
        # Verify khudi lint passes cleanly and supersedes still parses with app:/model: before supersedes:.
        lint = self.khudi("lint")
        self.assertEqual(lint.returncode, 0, lint.stdout + lint.stderr)
        log_text = (self.brain / "log.md").read_text(encoding="utf-8")
        parsed = entries(log_text)
        by_id = {eid: lines for eid, _, lines in parsed}
        self.assertEqual(supersedes(by_id[eid2]), [eid1])
        self.assertEqual(check_entry(eid2, 1, by_id[eid2], require_read_label=True), [])

        # Verify converging() surfaces model provenance beside recurring causes.
        conv = converging(self.brain)
        lines = "\n".join(converging_lines(conv))
        self.assertIn("[only on: claude-haiku-5-5]", lines)
        self.assertIn("[only on: gpt-6.3-astra]", lines)

        # Add second model with same cause to verify multi-model annotation.
        remember(
            self.brain,
            "still opening with preamble",
            "Never open with filler.",
            kind="rule",
            topic="writing",
            did="Wrote filler.",
            cause="polite opening habit",
            app="Claude Code",
            model="claude-sonnet-5-5",
        )
        lines2 = "\n".join(converging_lines(converging(self.brain)))
        self.assertIn("[across 2 models: gpt-6.3-astra, claude-sonnet-5-5]", lines2)

        # Verify MCP khudi_append accepts app & model cleanly.
        out, is_err = handle_tool_call(
            "khudi_append",
            {
                "quote": "keep tables tight",
                "call": "Keep markdown tables compact.",
                "topic": "writing",
                "app": "Antigravity",
                "model": "gemini-3-8-flash",
            },
            brain_dir=self.brain,
            db_path=self.brain.parent / "khudi.sqlite",
            prof_cfg={},
        )
        self.assertFalse(is_err, out)
        self.assertIn("appended:", out)
        self.assertIn("app: Antigravity · model: gemini-3-8-flash", (self.brain / "log.md").read_text(encoding="utf-8"))
