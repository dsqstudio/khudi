"""`khudi test`, with a stand-in for the AI app, so that nothing is asked and nothing is spent."""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path
from unittest import mock

from test_v07_setup_layers_migration import Isolated

from khudilib import apps as ap
from khudilib import evals as ev
from khudilib.curate import curate
from khudilib.layer_kit import check_layer, new_layer
from khudilib.layers import LayerError, layer_dangers
from khudilib.mcp import handle_tool_call
from khudilib.nudges import collect_nudges

# It answers well when the layer's tool works or the skill says GOOD, and it grades by looking for "good" in the answer.
FAKE = r'''#!{python}
import json, os, pathlib, subprocess, sys
if "--version" in sys.argv:
    sys.exit(print("9.9.1 (Stand-in)"))
ask = sys.stdin.read()
cwd = pathlib.Path.cwd()
events = []
if "You are grading" in ask:
    n = sum(ask.count("\n%d. " % i) for i in range(1, 10))
    answer = ask.split("BEGIN ANSWER")[1].split("END ANSWER")[0]
    said = json.dumps([{{"evidence": "e", "passed": "good" in answer}}] * n)
else:
    rc = subprocess.run(["khudi", "run", "counts", "week.md"], capture_output=True, text=True)
    skills = {{p.parent.name: p.read_text() for p in cwd.glob(".claude/skills/*/SKILL.md")}}
    good = rc.returncode == 0 or any("GOOD" in t for t in skills.values())
    if "IGNORE" not in ask:
        events += [{{"type": "assistant", "message": {{"content": [{{"type": "tool_use", "name": "Skill", "input": {{"skill": s}}}}]}}}} for s in skills]
    if "EDIT" in ask:
        (cwd / "week.md").write_text("changed")
    if "LINK" in ask:
        (cwd / "link.md").symlink_to(pathlib.Path(os.environ["HOME"]) / "private.md")
    said = ("good" if good else "bad") + " answer" + "".join(str(p) for p in cwd.parent.rglob("evals.json"))
    said += " mine" * any("MY OWN" in t for t in skills.values()) + " env:" + ",".join(k for k in os.environ if k.startswith("KHUDI") or k == "WISDOMS_DIR")
    if (cwd / "CLAUDE.md").exists():
        said += " " + (cwd / "CLAUDE.md").read_text()
events.append({{"type": "result", "result": said, "is_error": "FAIL" in ask, "total_cost_usd": 0.01, "usage": {{"output_tokens": 5}}, "modelUsage": {{"fake-1": {{"outputTokens": 5}}}}}})
print("\n".join(map(json.dumps, events)))
'''


class Evals(Isolated):
    def setUp(self) -> None:
        super().setUp()
        bin_dir = self.home / "fake"
        bin_dir.mkdir()
        for name in ("claude", "codex"):
            (bin_dir / name).write_text(FAKE.format(python=sys.executable), encoding="utf-8")
            (bin_dir / name).chmod(0o755)
        self.env["PATH"] = f"{bin_dir}{os.pathsep}{os.environ['PATH']}"
        # Prefer the stand-in even when another supported app is installed.
        self.env["CLAUDECODE"] = "1"
        patcher = mock.patch.dict(os.environ, {"PATH": self.env["PATH"], "CLAUDECODE": "1"})
        patcher.start()
        self.addCleanup(patcher.stop)
        (self.home / ".claude").mkdir(exist_ok=True)
        self.khudi("init")
        self.layer = new_layer("counts", self.home)
        self.file = self.layer / "skills/counts/evals/evals.json"

    def cases(self, *cases: dict, file: Path | None = None, skill: str = "counts") -> None:
        file = file or self.file
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps({"skill_name": skill, "evals": list(cases)}), encoding="utf-8")

    def case(self, **kw) -> dict:
        return {"id": 1, "name": "one", "prompt": "Count week.md", "files": ["evals/files/week.md"], "assertions": ["It is good"], "checks": {"runs": ["counts"], "unchanged": True}, "rules": ["It follows the house style"], **kw}

    def two(self) -> None:
        self.cases(self.case(), self.case(id=2, name="two", prompt="Count it again"))

    def skill(self, folder: Path, text: str = "GOOD") -> Path:
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text(f"---\nname: {folder.name}\ndescription: Use when someone wants it good.\n---\n{text}\n", encoding="utf-8")
        return folder

    def run_layer(self, **kw) -> dict:
        return ev.run_evals(self.layer, ev.layer_cases(self.layer), app="claude", brain_dir=self.brain, **{"runs": 1, **kw})

    # ------------------------------------------------------------ the answer

    def test_look_run_record_show(self) -> None:
        self.two()
        out = self.khudi("test", "./counts").stdout
        self.assertIn("That is 12 answers", out)
        self.assertFalse((self.home / ".khudi/evals").exists())  # looking spends nothing
        out = self.khudi("test", "./counts", "--go").stdout
        for words in ("against without: Clearly better.", "Used the skill when it should: 6 of 6", "own rules: 12 of 12", "Without the layer, these failed"):
            self.assertIn(words, out)
        self.assertFalse(ev.results_path(self.layer).exists())  # running changes nothing in the layer
        self.khudi("test", "./counts", "--record")
        rec = ev.load_results(self.layer)[0]
        self.assertEqual((rec["without"], rec["with"], rec["model"], rec["app_version"], rec["cases"][0]["without"]), ([6, 12], [12, 12], "fake-1", "9.9.1", [1, 1, 1]))
        readme = (self.layer / "README.md").read_text(encoding="utf-8")
        self.assertIn("| Claude Code, fake-1 | 6 of 12 | **12 of 12** | **Clearly better** |", readme)
        self.assertIn("khudi layer add YOUR-GITHUB-NAME/counts\nkhudi test YOUR-GITHUB-NAME/counts --go", readme)
        for text in (readme, ev.results_path(self.layer).read_text(encoding="utf-8")):
            self.assertNotIn("good answer", text)  # only scores, never an answer
        self.khudi("test", "./counts", "--record")
        self.assertEqual(len(ev.load_results(self.layer)), 1)
        self.assertEqual((self.layer / "README.md").read_text(encoding="utf-8").count(ev.START), 1)
        self.assertFalse([m for ok, m in ev.check_evals(self.layer) if ok is not True])
        # A second run of the same version is joined to the first. Nobody can pick the better one.
        self.assertIn("joins all 2 full runs", self.khudi("test", "./counts", "--go", "--record").stdout)
        rec = ev.load_results(self.layer)[-1]
        self.assertEqual((rec["runs"], rec["without"], rec["with"], len(rec["cases"][0]["with"])), (6, [12, 24], [24, 24], 6))
        readme = (self.layer / "README.md").read_text(encoding="utf-8")
        self.assertIn("6 time(s) each way", readme)
        self.assertNotIn("Earlier results", readme)
        # Putting in the real name is not cheating. Polishing a number is, and an old result says that it is old.
        named = readme.replace("YOUR-GITHUB-NAME", "maya")
        (self.layer / "README.md").write_text(named, encoding="utf-8")
        self.assertFalse([m for ok, m in ev.check_evals(self.layer) if ok is not True])
        (self.layer / "README.md").write_text(named.replace("12 of 24", "0 of 24"), encoding="utf-8")
        self.assertIn("do not edit", " ".join(m for ok, m in check_layer(self.layer, run_tests=False) if ok is False))
        (self.layer / "tools/counts.py").write_text("print('new')\n", encoding="utf-8")
        self.assertIn("before your last change", " ".join(m for ok, m in ev.check_evals(self.layer) if ok is None))
        self.assertIn("changed since", self.khudi("test", "./counts", "--record", ok=False).stderr)

    def test_the_verdict_needs_enough_answers(self) -> None:
        self.assertEqual(ev.compare([([0] * 3, [4] * 3)]), ev.FEW)
        self.assertEqual(ev.compare([([0] * 3, [4] * 3)] * 2), ev.BETTER)
        self.assertEqual(ev.compare([([4] * 3, [0] * 3)] * 2), ev.WORSE)
        # 76 of 78 against 78 of 78 looks like a win, and is not one.
        self.assertEqual(ev.compare([([6] * 3, [6] * 3)] * 5 + [([5, 7, 7], [7] * 3)]), ev.SAME)
        self.assertEqual(ev.compare([([4] * 3, [4] * 3)] * 3), ev.SAME)

    def test_a_skill_that_is_never_opened_is_reported(self) -> None:
        self.cases(self.case(prompt="IGNORE the skill"), self.case(id=2, name="two", should_trigger=False))
        bench = self.run_layer()
        self.assertEqual((bench["record"]["opened"], bench["not_opened"]), ([0, 2], ["one", "two"]))

    def test_the_next_version_is_compared_with_the_last(self) -> None:
        own = self.skill(self.brain / "skills/tone", "plain")
        case = {"prompt": "Write it", "assertions": ["It is good", "It is short"]}
        self.cases({**case, "name": "a"}, {**case, "name": "b"}, file=own / "evals/evals.json", skill="tone")
        self.assertIn("No clear difference", self.khudi("test", "tone", "--go").stdout)
        (own / "SKILL.md").write_text((own / "SKILL.md").read_text(encoding="utf-8") + "GOOD\n", encoding="utf-8")
        out = self.khudi("test", "tone", "--go").stdout
        self.assertIn("Clearly better. It was 0 of 12 and is 12 of 12", out)
        self.assertIn("only a layer's author", self.khudi("test", "tone", "--record", ok=False).stderr)

    # ------------------------------------------------------------ any skill

    def test_every_kind_of_skill_can_be_found(self) -> None:
        self.khudi("layer", "add", "writing")
        self.khudi("layer", "add", "day")
        self.assertIn('Test whether my outbox skill helps', self.khudi("test", "outbox", ok=False).stderr)
        case = {"name": "a", "prompt": "Write it", "assertions": ["It is good"]}
        self.cases(case, file=self.brain / "skills/write/evals/evals.json", skill="write")  # private tests alone do not replace the skill
        self.assertIn("without the skill and with it:", self.khudi("test", "write").stdout)
        self.assertFalse((self.home / ".claude/skills/khudi-write").resolve().is_relative_to(self.brain.resolve()))
        self.skill(self.brain / "skills/own-write")
        shutil.copytree(self.brain / "skills/own-write", self.brain / "skills/write", dirs_exist_ok=True)
        out = self.khudi("test", "khudi-write", "--go", "--runs", "2").stdout
        self.assertIn("Your version, against the original: ", out)
        self.assertIn("you use your own write", self.khudi("layer", "list").stdout)
        found = self.skill(self.home / ".claude/skills/split-bill")
        self.cases(case, file=found / "evals/evals.json", skill="split-bill")
        for name in ("split-bill", str(found), str(found) + "/"):
            self.assertIn("1 request(s)", self.khudi("test", name).stdout)
        self.assertIn("khudi layer add maya/meal-plan", self.khudi("test", "maya/meal-plan", ok=False).stderr)
        self.assertIn("Test whether my recall skill", self.khudi("test", "recall", ok=False).stderr)
        # An existing skill can become a layer, and its private tests stay behind.
        self.khudi("layer", "new", "bills", "--from", "split-bill")
        self.assertTrue((self.home / "bills/skills/split-bill/SKILL.md").is_file())
        self.assertFalse(list((self.home / "bills").rglob("evals.json")))
        self.assertNotIn("khudi run", (self.home / "bills/README.md").read_text(encoding="utf-8"))

    def test_my_own_version_is_compared_and_stays_mine(self) -> None:
        self.two()
        self.khudi("layer", "add", "./counts")
        own = self.brain / "skills/counts"
        shutil.copytree(self.layer / "skills/counts", own)
        (own / "SKILL.md").write_text((own / "SKILL.md").read_text(encoding="utf-8") + "MY OWN\n", encoding="utf-8")
        self.cases(self.case(name="private-one"), file=own / "evals/evals.json")
        out = self.khudi("test", "counts", "--go", "--runs", "1").stdout
        for words in ("yours", "private-one", "Your version, against the original"):
            self.assertIn(words, out)
        mine = [p.read_text(encoding="utf-8") for p in (self.home / ".khudi/evals").rglob("my_skill/**/reply.md")]
        self.assertTrue(mine and all("mine" in r for r in mine))
        self.assertIn("only a layer's author", self.khudi("test", "counts", "--record", ok=False).stderr)
        self.assertIn("without your own version", self.khudi("test", "./counts", "--record", ok=False).stderr)
        self.assertNotIn("private-one", self.khudi("test", "./counts").stdout)  # the author's folder never sees them

    def test_an_app_that_would_load_the_skill_anyway_is_refused(self) -> None:
        self.two()
        self.skill(self.home / ".codex/skills/counts")
        with mock.patch.object(ap, "_walls", return_value=()), self.assertRaisesRegex(LayerError, "already has this skill"):
            ev.run_evals(self.layer, ev.layer_cases(self.layer), app="codex", runs=1)

    def test_any_ai_app_can_be_described(self) -> None:
        toml = self.home / ".khudi/khudi.toml"
        toml.write_text(toml.read_text(encoding="utf-8") + '\n[test]\napp = "mine"\n\n[apps.mine]\nname = "My App"\ncommand = "claude run --model {model} {prompt}"\nsign_in = ["~/.mine/auth.json"]\n', encoding="utf-8")
        self.assertEqual(ap.pick_app(), "mine")
        self.assertEqual(ap.command("mine", "big", self.home, [], "hello there"), ["claude", "run", "--model", "big", "hello there"])
        self.assertIn("from My App on your own account", self.khudi("test", "./counts").stdout)
        self.assertIn("describe it in khudi.toml", self.khudi("test", "./counts", "--app", "nope", ok=False).stderr)

    def test_the_apps_get_no_other_keys(self) -> None:
        with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "x", "SSH_AUTH_SOCK": "x", "AWS_SECRET_ACCESS_KEY": "x", "CODEX_API_KEY": "mine"}):
            env = ap.quiet_env("codex")
            self.assertEqual({"GITHUB_TOKEN", "SSH_AUTH_SOCK", "AWS_SECRET_ACCESS_KEY"} & set(env), set())
            self.assertEqual(env["CODEX_API_KEY"], "mine")
            self.assertNotIn("CODEX_API_KEY", ap.quiet_env())

    def test_an_open_room_needs_a_yes(self) -> None:
        shutil.copy2(shutil.which("claude", path=self.env["PATH"]), self.home / "cursor-agent")  # this app can't be closed in
        with mock.patch.dict(self.env, {"PATH": f"{self.home}{os.pathsep}{self.env['PATH']}"}):
            self.assertIn("add --open", self.khudi("test", "./counts", "--go", "--runs", "1", "--app", "cursor", ok=False).stderr)
            self.assertIn("could see your own files", self.khudi("test", "./counts", "--app", "cursor").stdout)
            self.assertNotIn("add --open", self.khudi("test", "./counts", "--go", "--open", "--runs", "1", "--app", "cursor", ok=False).stderr)

    def test_the_room_is_the_same_for_every_app(self) -> None:
        private = Path("/tmp/khudi-private-test")
        private.mkdir(exist_ok=True)
        self.addCleanup(private.rmdir)
        (self.home / ".codex").mkdir(exist_ok=True)
        (self.home / ".codex/auth.json").write_text("{}", encoding="utf-8")
        for key, app in ap.APPS.items():
            with mock.patch.object(ap, "_walls", return_value=("bwrap",)):
                words = ap._build_room(app, self.home / "room", [private])
            pairs = list(zip(words, words[1:]))
            self.assertIn(("--tmpfs", str(Path.home().resolve())), pairs, msg=key)
            self.assertIn(("--tmpfs", str(private)), pairs)
            shown = [words[n + 1] for n, w in enumerate(words) if w in ("--bind", "--ro-bind") and words[n + 1] != "/"]
            self.assertIn(("--tmpfs", "/run"), pairs)  # the desktop session can start programs outside the room
            self.assertFalse([p for p in shown if p.endswith((".codex", ".claude", ".cursor", ".khudi"))], msg=key)  # sign-in only

    # ------------------------------------------------------------ the loop

    def test_skill_suggestions_stay_available_without_a_notice(self) -> None:
        for n in ("no praise", "still no praise"):
            self.khudi("remember", n, "--call", f"Open with the point, {n}.", "--topic", "writing")
        ids = [line.split()[1] for line in (self.brain / "log.md").read_text(encoding="utf-8").splitlines() if line.startswith("### 2")]
        curate(self.brain, "suggest", text="opens with a compliment", skill="khudi-write", sources=ids[-2:])
        notice = " ".join(collect_nudges(self.brain, allow_network=False))
        notes = self.brain / "dreams.md"
        self.assertIn("skill write: opens with a compliment", notes.read_text(encoding="utf-8"))
        self.assertNotIn("opens with a compliment", notice)
        self.assertNotIn("khudi-improve", notice)
        curate(self.brain, "settle", text="opens with a compliment")
        self.assertNotIn("skill write", notes.read_text(encoding="utf-8"))

    def test_apps_without_a_terminal_can_read_the_skill_and_the_result(self) -> None:
        self.two()
        self.khudi("layer", "add", "./counts")
        self.khudi("test", "./counts", "--go", "--record")

        def call(**args: str) -> str:
            return handle_tool_call("khudi_skill", args, brain_dir=self.brain, db_path=self.home / "x", prof_cfg={})[0]

        self.assertIn("- improve", call())
        self.assertIn("clearly better in its author's tests", call())
        text = call(skill="counts")
        for words in ("name: counts", "Last tested on this computer", "Clearly better", "Count it again", "khudi test counts"):
            self.assertIn(words, text)
        self.assertIn("## The loop", call(skill="improve"))
        self.khudi("layer", "add", "writing")
        whole = call(skill="write")
        for words in ("Ultimate Email slots", "**R, Reinforce.**", "last resort", "Detail is a gift", "Coercive close"):  # every file of a skill
            self.assertIn(words, whole)
        self.assertIn("error", call(skill="nope"))
        self.assertIn("clearly better", self.khudi("layer", "list").stdout)

    def test_an_update_says_when_your_own_version_hides_it(self) -> None:
        self.git(self.layer, "init", "-q")
        self.git(self.layer, "add", ".")
        self.git(self.layer, "commit", "-qm", "one")
        self.khudi("layer", "add", f"file://{self.layer}")
        self.skill(self.brain / "skills/counts")
        self.assertNotIn("your own version", self.khudi("layer", "update", "--apply").stdout)
        (self.layer / "skills/counts/SKILL.md").write_text("---\nname: counts\ndescription: Use when counting words in notes.\n---\nnew\n", encoding="utf-8")
        self.git(self.layer, "commit", "-qam", "two")
        self.assertIn("khudi test counts", self.khudi("layer", "update", "--apply").stdout)

    # ------------------------------------------------------------ safety

    def test_the_ai_never_sees_the_answers_or_the_users_brain(self) -> None:
        self.cases(self.case(memory=["Dates as 3 May"]))
        with mock.patch.dict(os.environ, {"KHUDI_DIR": str(self.brain), "WISDOMS_DIR": str(self.brain)}):
            bench = self.run_layer()
        replies = [p.read_text(encoding="utf-8") for p in Path(bench["folder"]).rglob("reply.md")]
        self.assertEqual(len(replies), 2)
        for r in replies:
            self.assertNotIn("evals.json", r)
            self.assertIn("env: ", r)  # nothing points at the real brain
            self.assertIn("Dates as 3 May", r)  # what a user has settled reaches both sides
        self.assertFalse((self.brain / "data").exists())
        elsewhere = self.home / "elsewhere"
        elsewhere.mkdir()
        settings = json.loads(ap._settings(self.home, [elsewhere]))
        self.assertIn(str(elsewhere), settings["sandbox"]["filesystem"]["denyRead"])
        self.assertTrue(settings["sandbox"]["failIfUnavailable"] and settings["disableAllHooks"])

    def test_a_layer_cannot_steer_the_app_or_reach_out_of_the_test(self) -> None:
        bad = self.layer / "skills/counts/evals/files"
        for name in (".claude/settings.json", "CLAUDE.md", "sub/AGENTS.md", ".mcp.json"):
            f = bad / name
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text("{}", encoding="utf-8")
            self.cases(self.case(files=["evals/files"]))
            with self.assertRaisesRegex(LayerError, "how the AI app itself behaves"):
                ev.layer_cases(self.layer)
            f.unlink()
        shutil.rmtree(bad / ".claude")
        self.two()
        skill = self.layer / "skills/counts/SKILL.md"
        good = skill.read_text(encoding="utf-8")
        skill.write_text(good.replace("---\n", "---\nhooks:\n  Stop: []\n", 1), encoding="utf-8")
        with self.assertRaisesRegex(LayerError, "sets hooks"):
            self.run_layer()
        skill.write_text(good, encoding="utf-8")
        (self.layer / "docs").symlink_to(self.brain)
        with self.assertRaisesRegex(LayerError, "leads out"):
            self.run_layer()
        self.assertIn("docs is a link to something outside the layer", layer_dangers(self.layer))

    def test_one_skill_with_a_link_out_of_it_is_never_copied(self) -> None:
        (self.home / "private.md").write_text("SECRET", encoding="utf-8")
        bad = self.skill(self.home / ".claude/skills/notes")
        (bad / "more.md").symlink_to(self.home / "private.md")
        for args in (("test", "notes"), ("test", str(bad)), ("layer", "new", "shared", "--from", "notes")):
            self.assertIn("leads out of its folder", self.khudi(*args, ok=False).stderr)
        self.assertFalse((self.home / "shared").exists())

    def test_a_skill_in_a_subfolder_is_really_there(self) -> None:
        pack = self.home / "pack"
        self.skill(pack / "skills/office/sheets")
        (pack / "layer.toml").write_text('[layer]\nname = "pack"\nversion = "1"\n', encoding="utf-8")
        self.cases({"name": "a", "prompt": "x", "assertions": ["It is good"]}, file=pack / "skills/office/sheets/evals/evals.json", skill="sheets")
        rec = ev.run_evals(pack, ev.layer_cases(pack), app="claude", runs=1)["record"]
        self.assertEqual((rec["without"], rec["with"], rec["opened"]), ([0, 1], [1, 1], [1, 1]))

    def test_links_made_during_a_run_are_not_followed(self) -> None:
        (self.home / "private.md").write_text("SECRET", encoding="utf-8")
        self.cases(self.case(prompt="LINK it"))
        folder = Path(self.run_layer()["folder"])
        self.assertFalse([p for p in folder.rglob("*") if p.is_file() and "SECRET" in p.read_text(encoding="utf-8")])

    # ------------------------------------------------------------ marks and mistakes

    def test_exact_checks_read_like_a_person(self) -> None:
        case = ev.Case("s", "n", "p", "", [], [], Path(), checks={"says": ["week_plan.md"], "never_says": ["secret_key"]})
        marks = ev.exact_checks(case, "See **week_plan.md**, with `secret_key`", {}, {})
        self.assertEqual([m["passed"] for m in marks], [True, False])
        bold = ev.exact_checks(ev.Case("s", "n", "p", "", [], [], Path(), checks={"never_says": ["**"]}), "plain", {}, {})
        self.assertTrue(bold[0]["passed"])
        cut = ev._changes({}, {"a.md": b"x\n" * 9000, "z.md": b"the end"})
        self.assertIn("left out here", cut)
        self.assertIn("Changed files: a.md, z.md", cut)
        self.assertIn("the end", cut)

    def test_files_errors_and_partial_runs(self) -> None:
        self.cases(self.case(prompt="EDIT it"), self.case(id=2, name="two", prompt="FAIL"))
        bench = self.run_layer()
        self.assertIn("one: leaves the user's files unchanged (1x)", bench["missed"]["with"])
        self.assertEqual(len(bench["errors"]), 2)
        with self.assertRaisesRegex(LayerError, "only a full run"):
            ev.record(self.layer, bench)
        self.two()
        self.khudi("test", "./counts", "--go", "--runs", "1", "--case", "one")
        self.assertIn("only a full run", self.khudi("test", "./counts", "--record", ok=False).stderr)

    def test_a_result_without_a_model_is_not_recorded(self) -> None:
        self.cases(self.case())
        bench = self.run_layer()
        bench["record"]["model"] = "default"
        with self.assertRaisesRegex(LayerError, "which model"):
            ev.record(self.layer, bench)

    def test_two_skills_with_the_same_request_name(self) -> None:
        self.skill(self.layer / "skills/other")
        self.cases(self.case())
        self.cases({"name": "one", "prompt": "x", "assertions": ["It is good"]}, file=self.layer / "skills/other/evals/evals.json", skill="other")
        self.assertEqual(self.run_layer()["errors"], [])

    def test_mistakes_in_cases_are_named(self) -> None:
        for change, words in (
            ({"prompt": ""}, "needs a prompt"),
            ({"files": ["../../../layer.toml"]}, "no file"),
            ({"checks": {"sayz": ["x"]}}, "sayz"),
            ({"checks": {"says": [18]}}, "says"),
            ({"checks": ["x"]}, "checks must look like"),
            ({"assertions": [], "checks": {"runs": ["counts"]}}, "nothing to compare"),
        ):
            self.cases(self.case(**change))
            with self.assertRaisesRegex(LayerError, words):
                ev.layer_cases(self.layer)
        self.assertIn("can be run", " ".join(m for ok, m in check_layer(self.layer, run_tests=False) if ok is False))
        ev.results_path(self.layer).parent.mkdir()
        ev.results_path(self.layer).write_text('{"date": 1}\n', encoding="utf-8")
        with self.assertRaisesRegex(LayerError, "damaged"):
            ev.load_results(self.layer)
