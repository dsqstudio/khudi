"""One test for each problem a fresh AI agent met when it set Khudi up for someone new."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from unittest import mock

from test_v07_setup_layers_migration import Isolated

from khudilib.core import _active_log, build_core
from khudilib import config, harnesses, people
from khudilib.append import AppendError, remember
from khudilib.curate import curate
from khudilib.doctor import _check_claude_hook
from khudilib.layer_kit import check_layer, data_dir, files_to_share, new_layer
from khudilib.layers import LayerError, add_layer
from khudilib.nudges import collect_nudges, dreaming_status, mark_dream_done, waiting_suggestion
from khudilib.wisdoms import lint


class FirstDay(Isolated):
    def remember(self, words: str, call: str, **kw) -> str:
        return remember(self.brain, words, call=call, **{"kind": "taste", "topic": "writing", **kw})[0]

    # 1
    def test_the_hook_starts_this_khudi(self) -> None:
        (self.home / ".claude").mkdir()
        self.khudi("init")
        settings = self.home / ".claude/settings.json"
        self.assertEqual(_check_claude_hook(settings), (True, ""))
        command = harnesses.khudi_hooks(json.loads(settings.read_text(encoding="utf-8"))["hooks"]["SessionStart"])[0]["command"]
        self.assertNotIn("uvx", command)
        # An older or missing program is noticed, and sync repairs it without adding a second hook.
        settings.write_text(settings.read_text(encoding="utf-8").replace(json.dumps(command)[1:-1], "uvx-missing khudi hook"), encoding="utf-8")
        works, wrong = _check_claude_hook(settings)
        self.assertFalse(works)
        self.assertIn("cannot start", wrong)
        self.khudi("sync")
        self.assertEqual(_check_claude_hook(settings), (True, ""))
        self.assertEqual(len(harnesses.khudi_hooks(json.loads(settings.read_text(encoding="utf-8"))["hooks"]["SessionStart"])), 1)

    def test_what_the_user_added_to_the_hook_stays(self) -> None:
        settings = self.home / ".claude/settings.json"
        settings.parent.mkdir()
        mine = {"hooks": [{"type": "command", "command": "KHUDI_HOME=/work /old/khudi hook --profile work --offline"}]}
        settings.write_text(json.dumps({"hooks": {"SessionStart": [mine]}}), encoding="utf-8")
        harnesses.install_claude_hook(settings, "/new/khudi")
        command = json.loads(settings.read_text(encoding="utf-8"))["hooks"]["SessionStart"][0]["hooks"][0]["command"]
        self.assertEqual(command, "KHUDI_HOME=/work /new/khudi hook --profile work --offline")
        for old, new in (
            ('KHUDI_DIR="/my dir/brain" khudi hook', 'KHUDI_DIR="/my dir/brain" /new/khudi hook'),
            ("cd /x && timeout 5 khudi hook", "cd /x && timeout 5 /new/khudi hook"),
            ("uvx khudi@0.6.0 hook", "/new/khudi hook"),
            ("'/my dir/khudi' hook --offline", "/new/khudi hook --offline"),
            ("/usr/bin/python3 -m khudilib hook", "/new/khudi hook"),
        ):
            settings.write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": old}]}]}}), encoding="utf-8")
            harnesses.install_claude_hook(settings, "/new/khudi")
            self.assertEqual(json.loads(settings.read_text(encoding="utf-8"))["hooks"]["SessionStart"][0]["hooks"][0]["command"], new)

    def test_dreaming_never_takes_over_a_quick_question(self) -> None:
        self.khudi("init")
        for n in range(6):
            self.remember(f"words {n}", f"Do thing {n}.")

        def hook(event: str, env: str = "cli") -> str:
            self.env["CLAUDE_CODE_ENTRYPOINT"] = env
            return self.khudi("hook", "--offline", stdin=json.dumps({"hook_event_name": event, "session_id": env, "prompt": "what should I cook tonight then"})).stdout

        self.env["CLAUDECODE"] = "1"
        self.assertNotIn("[khudi]", self.khudi("hydrate", "dinner").stdout)  # looking something up is not a moment for notices
        del self.env["CLAUDECODE"]
        self.assertNotIn("Dreaming due", self.khudi("hydrate", "dinner").stdout)
        first = hook("SessionStart") + hook("UserPromptSubmit") + hook("UserPromptSubmit")
        self.assertIn("Do thing 5", first)
        self.assertNotIn("Dreaming due", first)
        self.assertNotIn("Backup reminder", first)
        self.assertIn("Dreaming due", hook("UserPromptSubmit"))  # the chat has gone on for a while
        self.assertNotIn("Dreaming due", hook("UserPromptSubmit"))  # and once is enough
        self.assertNotIn("[khudi]", "".join(hook(e, "sdk-cli") for e in ("SessionStart", *["UserPromptSubmit"] * 4)))

    def test_memory_is_there_when_a_chat_opens_in_every_app(self) -> None:
        for folder in (".claude", ".cursor", ".codex", ".gemini/antigravity", ".hermes"):
            (self.home / folder).mkdir(parents=True)
        self.khudi("init")
        rules = {spec.label: harnesses.resolve_harness_paths(spec)[2] for spec in harnesses.HARNESSES if harnesses.resolve_harness_paths(spec)[0]}
        self.khudi("remember", "no exclamation marks", "--call", "Never use exclamation marks.", "--kind", "rule", "--topic", "writing")
        for label, rule in rules.items():
            text = rule.read_text(encoding="utf-8")
            if label == "Claude Code":  # this one runs `khudi hook`, which brings the same memory
                self.assertNotIn("Never use exclamation marks.", text)
            else:
                self.assertIn("Never use exclamation marks.", text, msg=label)
                self.assertIn("Topics: writing", text)
        # A rule file in somebody's dotfiles repository never carries their memory.
        codex = self.home / ".codex"
        self.git(codex, "init", "-q")
        self.git(codex, "add", "AGENTS.md")
        self.khudi("remember", "tabs are fine", "--call", "Tabs are fine.", "--topic", "code")
        self.assertNotIn("<khudi-context>\n", (codex / "AGENTS.md").read_text(encoding="utf-8"))
        self.assertIn("should not be published", self.khudi("doctor").stdout)
        # Taken out by the user: it stays out.
        rules["Cursor"].write_text("mine", encoding="utf-8")
        self.khudi("remember", "x y", "--call", "Another thing.", "--topic", "code")
        self.assertEqual(rules["Cursor"].read_text(encoding="utf-8"), "mine")

    def test_a_correction_keeps_the_whole_episode(self) -> None:
        self.khudi("init")
        brain = self.home / ".khudi/profiles/default/brain"
        self.khudi("remember", "where did everyone go?", "--call", "Keep the names in the newsletter.", "--topic", "writing", "--did", "Cut 31 names to 4.", "--cause", "Took length for the problem.", "--next", "Show what would go before cutting.")
        log = (brain / "log.md").read_text(encoding="utf-8")
        at = [log.index(x) for x in ("> \"where did", "**Call:**", "**Read:** *Agent's read", "**Did:** Cut", "**Cause:** Took", "**Next time:** Show")]
        self.assertEqual(at, sorted(at))  # their side first, then the AI's
        self.assertIn("tags: writing, correction", log)
        self.assertIn("Next time: Show what would go before cutting.", self.khudi("hydrate", "--task", "writing", "a letter").stdout)
        self.assertEqual(self.khudi("lint").returncode, 0)
        again = self.khudi("remember", "you did it again", "--call", "Keep all the names in the newsletter.", "--topic", "writing")
        self.assertIn("says nearly the same", again.stderr)
        status = self.khudi("dream", "--status").stdout
        self.assertIn("about the same thing", status)
        self.assertIn("Took length for the problem.", status)

    def test_dreaming_makes_room(self) -> None:
        self.khudi("init")
        brain = self.home / ".khudi/profiles/default/brain"
        for n in range(90):
            self.khudi("remember", f"words {n}", "--call", f"Entry number{n} about subject{n} with a fairly long explanation of what{n} to do from here on, every single time.", "--kind", "rule", "--topic", f"t{n % 9}")
        ids = [o.id for o in _active_log(brain)]
        self.assertNotIn(ids[0], build_core(brain)[1])  # more than fits: the oldest waits
        book = brain / "playbooks.md"
        book.write_text("# Playbooks\n\n## t1\n- All of this. (from: " + ", ".join(ids[20:]) + ")\n", encoding="utf-8")
        block, shown = build_core(brain)
        self.assertIn(ids[0], shown)
        self.assertLess(len(block.encode()), 8100)

    def test_the_edge_of_a_principle_reaches_the_ai(self) -> None:
        self.khudi("init")
        a, b = self.remember("just tell me", "Answer first."), self.remember("verdict first", "Lead with the verdict.")
        curate(self.brain, "principle", text="**Answer first.** Lead with it.", sources=[a, b], user_confirmed=True, limits="Not for stories.", counterexample="A condolence letter.")
        self.assertIn("   - **Limits:** Not for stories.", (self.brain / "WISDOM.md").read_text(encoding="utf-8"))
        self.assertEqual(lint(self.brain, read_only=True)[0], [])
        core = build_core(self.brain)[0]
        self.assertIn("1. **Answer first.** Lead with it. Limits: Not for stories. Counterexample: A condolence letter.", core)
        self.khudi("starters", "add", "super-kiss")
        core = build_core(self.brain)[0]
        self.assertIn("data-loss guards are never cut", core)
        self.assertNotIn("none recorded", core)

    def test_index_files_topics_and_people_beside_tags(self) -> None:
        self.khudi("init")
        eid = self.remember("short please", "Keep it short.")  # its tag and its topic are both "writing"
        self.khudi("dream", "--index")
        index = (self.brain / "index.md").read_text(encoding="utf-8")
        for heading in ("By tag", "By topic"):
            self.assertIn(f"- **writing**: {eid}", index.split(f"## {heading}")[1].split("\n## ")[0])

    def test_a_brain_on_a_disk_that_is_away_is_never_swapped(self) -> None:
        self.khudi("init")
        away = self.home / "disk/brain"
        self.assertEqual(config.brain_at("default", str(away)), away.resolve())
        # An upgrade waits for the disk instead of leaving the contacts behind.
        config.config_path().write_text(f'[khudi]\nactive_profile = "default"\n[profiles.default]\nbrain_dir = "{away}"\n', encoding="utf-8")
        self.assertIn("Connect that disk", self.khudi("sync", ok=False).stderr)
        self.assertNotIn("schema", config.config_path().read_text(encoding="utf-8"))

    def test_other_peoples_hooks_are_not_ours(self) -> None:
        entries = [{"hooks": [{"command": "my-khudi-helper hooked"}, {"command": "echo hook"}]}, {"hooks": [{"command": "'/a b/khudi' hook"}, {"command": "uvx khudi@0.6.0 hook"}, {"command": f"{sys.executable} -m khudilib hook"}]}]
        self.assertEqual(len(harnesses.khudi_hooks(entries)), 3)

    # 3
    def test_check_says_what_others_will_get(self) -> None:
        self.khudi("init", "--with", "people")
        people.init_people(self.brain)
        people.add_person(self.brain, name="Maya Lin", source="user-said")
        d = new_layer("gardens", self.home)
        (d / "notes.txt").write_text("Maya Lin, 14 Harbour Street, side gate\n", encoding="utf-8")
        bad = " ".join(m for ok, m in check_layer(d, run_tests=False, known_names=people.contact_names(self.brain)) if not ok)
        for part in ("14 Harbour Street", "Maya Lin", "YOUR-GITHUB-NAME"):
            self.assertIn(part, bad)
        self.assertIn("notes.txt", files_to_share(d))

    # 4
    def test_results_stay_in_the_brain(self) -> None:
        self.khudi("init")
        d = new_layer("meal-plan", self.home)
        add_layer(str(d))
        before = files_to_share(d)
        (self.home / "week.md").write_text("# Monday\n", encoding="utf-8")
        self.khudi("run", "meal-plan", "week.md", "--go")
        self.assertTrue((data_dir("meal-plan", self.brain) / "week.json").is_file())
        self.assertEqual(files_to_share(d), before)

    # 5
    def test_the_setup_file_moves_between_computers(self) -> None:
        with mock.patch.object(Path, "home", return_value=self.home):
            self.khudi("init")
            add_layer(str(new_layer("meal-plan", self.home)))
            text = config.config_path().read_text(encoding="utf-8")
            self.assertNotIn(str(self.home), text)
            self.assertIn("~/meal-plan", text)
            # A file from 0.6 that names another computer's folder still finds this one's brain.
            config.config_path().write_text('[khudi]\nactive_profile = "default"\n[profiles.default]\nbrain_dir = "/another-computer/.khudi/profiles/default/brain"\n', encoding="utf-8")
            self.assertEqual(config.resolve_paths()[1].resolve(), self.brain.resolve())

    # 6, 7
    def test_newest_first_and_same_day_entries_count(self) -> None:
        self.khudi("init")
        for n in range(60):
            self.remember(f"say {n}", f"Call number {n}: " + "a long enough sentence to fill the space " * 5)
        core = build_core(self.brain)[0]
        self.assertIn("Call number 59:", core)
        self.assertNotIn("Call number 0:", core)
        mark_dream_done(brain_dir=self.brain)
        self.assertEqual(dreaming_status(self.brain)["new_entries"], 0)
        self.remember("one more", "Later the same day.")
        self.assertEqual(dreaming_status(self.brain)["new_entries"], 1)

    # 8
    def test_a_suggested_principle_comes_back_to_the_user(self) -> None:
        self.khudi("init")
        eid = self.remember("too much", "Keep it calm.")
        curate(self.brain, "suggest", text="**Calm with character.** Quiet, not empty.", sources=[eid])
        self.assertIn("Calm with character", waiting_suggestion(self.brain))
        first = " ".join(collect_nudges(self.brain, allow_network=False, sparing=True))
        self.assertIn("Is this you?", first)
        self.assertNotIn("Is this you?", " ".join(collect_nudges(self.brain, allow_network=False, sparing=True)))
        curate(self.brain, "principle", text="**Calm with character.** Quiet, not empty.", sources=[eid], user_confirmed=True)
        self.assertEqual(waiting_suggestion(self.brain), "")
        self.assertIn("Calm with character", build_core(self.brain)[0])

    def test_a_principle_nobody_would_read_is_reported(self) -> None:
        self.khudi("init")
        with (self.brain / "WISDOM.md").open("a", encoding="utf-8") as f:
            f.write("\n- **Calm with character.** Quiet, not empty.\n")
        self.assertIn("not read", " ".join(lint(self.brain, read_only=True)[0]))

    # 10
    def test_a_folder_without_skills_is_not_a_layer(self) -> None:
        self.khudi("init")
        bare = self.home / "bare.git"
        subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)
        with self.assertRaisesRegex(LayerError, "bare git repository"):
            add_layer(str(bare))

    # Smaller ones
    def test_secrets_said_in_words_and_amounts_with_a_reason(self) -> None:
        self.khudi("init")
        with self.assertRaises(AppendError):
            self.remember("the password is hunter2", "Use it.")
        self.remember("my password is too long to type", "Offer a password manager.")
        with self.assertRaises(AppendError):
            self.remember("never spend over $500", "Ask above $500.")
        self.assertTrue(self.remember("never spend over $500", "Ask above $500.", money="the limit is the rule"))

    def test_a_like_is_not_a_friendship(self) -> None:
        self.khudi("init", "--with", "people")
        people.init_people(self.brain)
        people.add_person(self.brain, name="Sam Reed", source="user-said")
        self.khudi("people", "touch", "Sam Reed", "--channel", "linkedin", "--summary", "Liked my post", "--source", "user-said")
        self.assertIn('"warmth": 0', self.khudi("people", "brief", "Sam Reed", "--json").stdout)
