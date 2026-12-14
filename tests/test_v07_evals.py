"""`khudi layer eval`, with a stand-in for the AI app, so that nothing is asked and nothing is spent."""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path
from unittest import mock

from test_v07_setup_layers_migration import Isolated

from khudilib import evals as ev
from khudilib.layer_kit import check_layer, new_layer
from khudilib.layers import LayerError

# It answers well only when the layer's tool works, and it grades by looking for "good" in the answer.
FAKE = r'''#!{python}
import json, os, pathlib, subprocess, sys
ask = sys.stdin.read()
cwd = pathlib.Path.cwd()
if "You are grading" in ask:
    n = ask.count("\n1. ") + ask.count("\n2. ") + ask.count("\n3. ")
    answer = ask.split("BEGIN ANSWER")[1].split("END ANSWER")[0]
    said = json.dumps([{{"passed": "good" in answer, "evidence": "e"}}] * n)
else:
    rc = subprocess.run(["khudi", "run", "counts", "week.md"], capture_output=True, text=True)
    seen = sorted(str(p.relative_to(cwd.parent)) for p in cwd.parent.rglob("evals.json"))
    if "EDIT" in ask:
        (cwd / "week.md").write_text("changed")
    said = ("good" if rc.returncode == 0 else "bad") + " answer" + "".join(seen)
    skill = cwd / ".claude/skills/counts/SKILL.md"
    if skill.exists() and "MY OWN" in skill.read_text():
        said += " mine"
    if (cwd / "CLAUDE.md").exists():
        said += " " + (cwd / "CLAUDE.md").read_text()
print(json.dumps({{"result": said, "is_error": "FAIL" in ask, "total_cost_usd": 0.01, "usage": {{"output_tokens": 5}}, "modelUsage": {{"fake-1": {{"outputTokens": 5}}}}}}))
'''


class Evals(Isolated):
    def setUp(self) -> None:
        super().setUp()
        bin_dir = self.home / "fake"
        bin_dir.mkdir()
        (bin_dir / "claude").write_text(FAKE.format(python=sys.executable), encoding="utf-8")
        (bin_dir / "claude").chmod(0o755)
        self.env["PATH"] = f"{bin_dir}{os.pathsep}{os.environ['PATH']}"
        patcher = mock.patch.dict(os.environ, {"PATH": self.env["PATH"]})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.khudi("init")
        self.layer = new_layer("counts", self.home)
        self.file = self.layer / "skills/counts/evals/evals.json"

    def cases(self, *cases: dict) -> None:
        self.file.write_text(json.dumps({"skill_name": "counts", "evals": list(cases)}), encoding="utf-8")

    def case(self, **kw) -> dict:
        return {"id": 1, "name": "one", "prompt": "Count week.md", "files": ["evals/files/week.md"], "assertions": ["It is good"], "checks": {"runs": ["counts"], "unchanged": True}, "rules": ["It follows the house style"], **kw}

    def test_look_run_record_show(self) -> None:
        self.cases(self.case())
        out = self.khudi("layer", "eval", "counts").stdout
        self.assertIn("That is 6 answers", out)
        self.assertFalse((self.home / ".khudi/evals").exists())  # looking spends nothing
        out = self.khudi("layer", "eval", "counts", "--go").stdout
        self.assertIn("keeps to its own rules: 6 of 6", out)
        self.assertFalse(ev.results_path(self.layer).exists())  # running changes nothing in the layer
        self.khudi("layer", "eval", "counts", "--record")
        rec = ev.load_results(self.layer)[0]
        self.assertEqual((rec["without"], rec["with"], rec["model"], rec["clean"]), ([3, 6], [6, 6], "fake-1", True))
        readme = (self.layer / "README.md").read_text(encoding="utf-8")
        self.assertIn("| Claude Code, fake-1 | 3 of 6 | **6 of 6** | 6 of 6 |", readme)
        for text in (readme, ev.results_path(self.layer).read_text(encoding="utf-8")):
            self.assertNotIn("good answer", text)  # only scores, never an answer
        self.khudi("layer", "eval", "counts", "--record")
        self.assertEqual(len(ev.load_results(self.layer)), 1)
        self.assertEqual((self.layer / "README.md").read_text(encoding="utf-8").count(ev.START), 1)
        self.assertTrue(all(ok for ok, _ in ev.check_evals(self.layer)))
        # Nobody can polish the numbers by hand without `check` noticing, and an old result says that it is old.
        (self.layer / "README.md").write_text(readme.replace("3 of 6", "0 of 6"), encoding="utf-8")
        self.assertIn("do not edit", " ".join(m for ok, m in check_layer(self.layer, run_tests=False) if not ok))
        (self.layer / "tools/counts.py").write_text("print('new')\n", encoding="utf-8")
        self.assertIn("before your last change", " ".join(m for _, m in ev.check_evals(self.layer)))
        self.assertIn("changed since", self.khudi("layer", "eval", "counts", "--record", ok=False).stderr)

    def test_the_ai_never_sees_the_answers_or_the_users_brain(self) -> None:
        (self.brain / "log.md").write_text("SECRET", encoding="utf-8")
        self.cases(self.case(memory=["Dates as 3 May"]))
        bench = ev.run_evals(self.layer, ev.layer_cases(self.layer), app="claude", runs=1)
        replies = [p.read_text(encoding="utf-8") for p in Path(bench["folder"]).rglob("reply.md")]
        self.assertEqual(len(replies), 2)
        for r in replies:
            self.assertNotIn("evals.json", r)
            self.assertNotIn("SECRET", r)
            self.assertIn("Dates as 3 May", r)  # what a user has settled reaches both sides
        self.assertFalse(list((self.brain / "data").glob("*")) if (self.brain / "data").exists() else [])

    def test_files_errors_and_partial_runs(self) -> None:
        self.cases(self.case(prompt="EDIT it"), self.case(id=2, name="two", prompt="FAIL"))
        bench = ev.run_evals(self.layer, ev.layer_cases(self.layer), app="claude", runs=1)
        self.assertIn("one: leaves the user's files unchanged (1x)", bench["missed"]["with"])
        self.assertEqual(len(bench["errors"]), 2)
        with self.assertRaisesRegex(LayerError, "only a full run"):
            ev.record(self.layer, bench, ".")
        self.cases(self.case(), self.case(id=2, name="two"))
        self.khudi("layer", "eval", "counts", "--go", "--runs", "1", "--case", "one")
        self.assertIn("only a full run", self.khudi("layer", "eval", "counts", "--record", ok=False).stderr)

    def test_a_result_without_a_model_is_not_recorded(self) -> None:
        self.cases(self.case())
        bench = ev.run_evals(self.layer, ev.layer_cases(self.layer), app="claude", runs=1)
        bench["record"]["model"] = "default"
        with self.assertRaisesRegex(LayerError, "which model"):
            ev.record(self.layer, bench, ".")

    def test_my_own_version_is_compared_and_stays_mine(self) -> None:
        self.cases(self.case())
        self.assertIn("cp -r", self.khudi("layer", "eval", "counts", "--mine", ok=False).stderr)
        own = self.brain / "skills/counts"
        shutil.copytree(self.layer / "skills/counts", own)
        (own / "SKILL.md").write_text((own / "SKILL.md").read_text(encoding="utf-8") + "MY OWN\n", encoding="utf-8")
        (own / "evals/evals.json").write_text(json.dumps({"skill_name": "counts", "evals": [self.case(name="private-one")]}), encoding="utf-8")
        out = self.khudi("layer", "eval", "counts", "--mine", "--go", "--runs", "1").stdout
        self.assertIn("yours", out)
        self.assertIn("private-one", out)
        mine = [p.read_text(encoding="utf-8") for p in (self.home / ".khudi/evals").rglob("my_skill/**/reply.md")]
        self.assertTrue(mine and all("mine" in r for r in mine))
        self.assertIn("only a full run", self.khudi("layer", "eval", "counts", "--record", ok=False).stderr)

    def test_mistakes_in_cases_are_named(self) -> None:
        for change, words in (
            ({"prompt": ""}, "needs a prompt"),
            ({"files": ["../../../layer.toml"]}, "no file"),
            ({"checks": {"sayz": ["x"]}}, "sayz"),
            ({"assertions": [], "checks": {}}, "nothing to check"),
        ):
            self.cases(self.case(**change))
            with self.assertRaisesRegex(LayerError, words):
                ev.layer_cases(self.layer)
        self.assertIn("evals can be run", " ".join(m for ok, m in check_layer(self.layer, run_tests=False) if not ok))
