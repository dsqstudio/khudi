"""One test for each problem a fresh AI agent met when it set Khudi up for someone new."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from unittest import mock

from test_v07_setup_layers_migration import Isolated

from khudilib import config, harnesses, people
from khudilib.append import AppendError, remember
from khudilib.core import build_core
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
