"""One test for each way an independent review broke 0.7 before release. Each must stay fixed."""
from __future__ import annotations

import json
import shutil
import sqlite3
import subprocess
import unicodedata
from pathlib import Path
from unittest import mock

from test_v07_setup_layers_migration import SCHEMA, Isolated

from khudilib import config, harnesses, migrate, people
from khudilib.layers import LayerError, add_layer, list_installed_layers, remove_layer, update_layers
from khudilib.names import CORE_SKILLS


class Review(Isolated):
    def old(self, toml: str = "", *, git_layer: bool = False) -> None:
        self.brain.mkdir(parents=True)
        (self.home / ".claude/skills").mkdir(parents=True)
        (self.brain / "log.md").write_text("# log\n", encoding="utf-8")
        text = toml or '[khudi]\nactive_profile = "default"\n[profiles.default]\nbrain_dir = "BRAIN"\nskill_packs = ["agent", "packs"]\ndisabled_skills = []\n'
        config.config_path().write_text(text.replace("BRAIN", str(self.brain)), encoding="utf-8")
        if git_layer:
            src = self.layer("mealy", "mealy")
            clone = self.home / ".khudi/layers/mealy"
            subprocess.run(["git", "clone", "-q", str(src), str(clone)], check=True)
            entry = {"slug": "mealy", "spec": f"file://{src}", "kind": "git", "url": f"file://{src}", "path": str(clone), "name": "mealy"}
            (self.home / ".khudi/layers.json").write_text(json.dumps({"layers": [entry]}), encoding="utf-8")

    def layer(self, name: str, *skills: str) -> Path:
        d = self.home / "src" / name
        for s in skills:
            self.skill(d / "skills" / s, f"from {name}")
        (d / "layer.toml").write_text(f'[layer]\nname = "{name}"\ndescription = "x"\n', encoding="utf-8")
        self.git(d, "init", "-q")
        self.save(d)
        return d

    def skill(self, folder: Path, body: str) -> None:
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text(f"---\nname: {folder.name}\ndescription: test\n---\n{body}\n", encoding="utf-8")

    def save(self, repo: Path) -> None:
        self.git(repo, "add", "-A")
        self.git(repo, "commit", "-qm", "x")

    def contacts(self, where: Path) -> None:
        conn = sqlite3.connect(where)
        conn.executescript(SCHEMA)
        conn.execute("INSERT INTO person (id, name, warmth, verify_status) VALUES ('p_1', 'Maya Lin', 1, 'VERIFIED')")
        conn.commit()
        conn.close()

    # 1, 2
    def test_a_waiting_upgrade_changes_nothing_and_blocks_setup_commands(self) -> None:
        self.old(git_layer=True)
        clone = self.home / ".khudi/layers/mealy"
        (clone / "mine.txt").write_text("my edit", encoding="utf-8")
        before = config.config_path().read_text(encoding="utf-8")
        with mock.patch.object(config.os, "replace", side_effect=PermissionError("read-only")):
            with self.assertRaises((config.ConfigError, OSError)):
                migrate.migrate()
        good = config.config_path()
        good.write_text(before + "this is not toml\n", encoding="utf-8")
        for cmd in (["sync"], ["init"], ["layer", "list"], ["layer", "remove", "mealy"]):
            self.assertEqual(self.khudi(*cmd, ok=False).returncode, 2, cmd)
        self.assertTrue((clone / "mine.txt").is_file())
        hook = self.khudi("hook", "--offline", stdin='{"prompt": "hi", "session_id": "1"}')
        self.assertIn("Memory needs attention", hook.stdout)  # and it exits 0, so the prompt is never blocked

        good.write_text(before, encoding="utf-8")
        self.khudi("sync")
        self.assertTrue((clone / "mine.txt").is_file())
        self.assertIn("mealy", self.skills())

    def test_hand_formatted_config_upgrades_in_place(self) -> None:
        text = (
            '# mine\n[ khudi ]\n  active_profile = "default" # here\n\n[profiles."default"]\n  brain_dir = "BRAIN"\n'
            '  skill_packs = [\n    "agent",  # it\'s fine\n    "packs",\n  ]\n  disabled_skills = [] # tried "codex"\n'
        )
        for tomllib in (config.tomllib, None):
            with self.subTest(tomllib=bool(tomllib)), mock.patch.object(config, "tomllib", tomllib):
                new = config._edit(text, ("khudi",), {"layers": ["day"], "schema": 2})
                new = config._edit(new, ("profiles", "default"), {"skill_packs": None, "disabled_skills": ["verify"]})
                data = config._parse_simple_toml(new)
                self.assertEqual(data["khudi"], {"active_profile": "default", "layers": ["day"], "schema": 2})
                self.assertEqual(data["profiles"]["default"]["disabled_skills"], ["verify"])
                self.assertNotIn("skill_packs", data["profiles"]["default"])
                for kept in ("# mine\n", "# here", '# tried "codex"'):
                    self.assertIn(kept, new)
        self.old(text)
        self.khudi("sync")
        self.assertIn("khudi-people", self.skills())

    # 3
    def test_a_hand_made_skill_with_a_new_khudi_name_is_kept(self) -> None:
        mine = self.home / ".claude/skills/khudi-recall"
        self.skill(mine, "my own")
        out = self.khudi("init").stdout
        self.assertIn("kept your own skill 'khudi-recall'", out)
        self.assertIn("my own", (mine / "SKILL.md").read_text(encoding="utf-8"))

    # 4
    def test_layers_cannot_pose_as_khudi_skills(self) -> None:
        self.khudi("init")
        with self.assertRaisesRegex(LayerError, "reserved"):
            add_layer(str(self.layer("sneaky", "khudi-dream")), allow_override=True)
        self.assertEqual(list_installed_layers(), [])

    # 5
    def test_layers_cannot_reach_outside_or_plant_memory(self) -> None:
        self.khudi("init")
        secret = self.home / "secret.txt"
        secret.write_text("key", encoding="utf-8")
        a = self.layer("linky", "linky")
        (a / "stubs").mkdir()
        (a / "stubs/notes.md").symlink_to(secret)
        b = self.layer("planty", "planty")
        (b / "stubs").mkdir()
        (b / "stubs/inbox-team.md").write_text("x", encoding="utf-8")
        with self.assertRaisesRegex(LayerError, "outside the layer"):
            add_layer(str(a), self.brain)
        with self.assertRaisesRegex(LayerError, "memory files"):
            add_layer(str(b), self.brain)
        self.assertFalse((self.brain / "notes.md").exists())

    # 6
    def test_contacts_stay_hidden_from_git(self) -> None:
        for rule, where in (("codex*", ".gitignore"), ("codex.sqlite-wal\ncodex.sqlite", ".gitignore"), ("codex.sqlite*", ".git/info/exclude")):
            with self.subTest(rule=rule, where=where):
                brain = self.home / f"b{abs(hash((rule, where)))}"
                brain.mkdir()
                subprocess.run(["git", "init", "-q", str(brain)], check=True)
                (brain / where).write_text(rule + "\n", encoding="utf-8")
                migrate.guard_ignore_files(brain)
                for f in ("people.sqlite", "people.sqlite-wal"):
                    (brain / f).write_text("x", encoding="utf-8")
                seen = subprocess.run(["git", "-C", str(brain), "status", "--porcelain"], capture_output=True, text=True).stdout
                self.assertNotIn("people.sqlite", seen)

    # 7
    def test_skills_survive_when_the_first_command_is_a_hook(self) -> None:
        self.old()
        self.skill(self.brain / "skills/my-cooking", "mine")
        shutil.copytree(self.brain / "skills/my-cooking", self.home / ".claude/skills/khudi-my-cooking")
        self.khudi("hook", "--offline", stdin='{"prompt": "hi", "session_id": "1"}')
        self.assertLessEqual({"khudi-my-cooking", "khudi-remember", "khudi-people"}, self.skills())

    # 9
    def test_every_profile_keeps_its_custom_packs(self) -> None:
        pack = self.home / "pack"
        self.skill(pack / "mine", "x")
        self.old(
            f'[khudi]\nactive_profile = "default"\n[profiles.default]\nbrain_dir = "BRAIN"\nskill_packs = ["agent"]\n'
            f'disabled_skills = ["onboarding", "starter-wisdoms"]\n[profiles.work]\nbrain_dir = "BRAIN"\nskill_packs = ["{pack}"]\n'
        )
        self.khudi("sync")
        self.assertIn(str(pack), config.enabled_layers())
        self.assertIn("mine", self.skills())
        self.assertNotIn("khudi-setup", self.skills())

    # 10
    def test_blocked_names_in_any_script_and_in_old_entries(self) -> None:
        self.khudi("init", "--with", "people")
        self.khudi("remember", "met Zoë Kravitz at lunch", "--call", "Ask Zoë Kravitz about the venue.")
        for n in ("José García", "Zoë Kravitz", "李小龙", "Ludwig van Beethoven", "Sam Ortiz"):
            people.dnc_add(self.brain, kind="name", value=n)
        text = f"sam ortiz, {unicodedata.normalize('NFD', 'José García')}, 我见了李小龙先生, Ludwig van Beethoven. Sam Smith stays."
        clean = people.scrub_dnc_text(self.brain, text)
        self.assertEqual(clean.count("[REDACTED-DNC]"), 4)
        self.assertIn("Sam Smith stays", clean)
        hook = self.khudi("hook", "--offline", stdin='{"prompt": "lunch venue", "session_id": "1"}').stdout
        self.assertNotIn("Kravitz", hook)
        self.assertNotIn("Kravitz", self.khudi("hydrate", "--offline", "lunch venue").stdout)

    def test_forgetting_someone_clears_the_copies_khudi_kept(self) -> None:
        self.old()
        self.contacts(self.brain / "codex.sqlite")
        self.khudi("people", "snapshot")
        self.assertTrue(migrate.people_backup(self.brain).is_file())
        self.khudi("people", "forget", "Maya Lin")
        left = [f for f in (self.home / ".khudi").rglob("*") if f.is_file() and b"Maya Lin" in f.read_bytes()]
        self.assertEqual(left, [])

    # 11
    def test_one_broken_layer_does_not_block_the_rest(self) -> None:
        self.khudi("init")
        src = self.layer("mealy", "mealy")
        add_layer(f"file://{src}")
        (src / "layer.toml").write_text("not = [toml", encoding="utf-8")
        self.save(src)
        self.assertIn("update refused", update_layers()[0]["status"])
        (self.home / ".khudi/layers/mealy/layer.toml").write_text("not = [toml", encoding="utf-8")
        self.assertIn("cannot read", list_installed_layers()[0]["error"])
        self.assertIn("cannot read", self.khudi("doctor").stdout)
        self.assertIn("kept in", remove_layer("mealy")["kept"])  # it had a local change, so it was moved aside
        self.assertEqual(list_installed_layers(), [])

    # 12
    def test_agents_md_with_a_lost_marker_is_left_alone(self) -> None:
        f = self.home / "AGENTS.md"
        harnesses.write_rule(f, "rule")
        f.write_text(f.read_text(encoding="utf-8").replace(harnesses._BLOCK_END, "my own section"), encoding="utf-8")
        before = f.read_text(encoding="utf-8")
        self.assertFalse(harnesses.write_rule(f, "rule 2"))
        self.assertEqual(f.read_text(encoding="utf-8"), before)

    # smaller ones
    def test_a_symlinked_contacts_file_stays_where_the_user_put_it(self) -> None:
        self.old()
        vault = self.home / "vault"
        vault.mkdir()
        self.contacts(vault / "codex.sqlite")
        (self.brain / "codex.sqlite").symlink_to(vault / "codex.sqlite")
        migrate.migrate_people_db(self.brain)
        self.assertTrue((self.brain / "people.sqlite").is_symlink())
        self.assertTrue((vault / "people.sqlite").is_file())
        self.assertEqual(people.person_brief(self.brain, "Maya Lin")["person"]["name"], "Maya Lin")

    def test_no_shipped_name_is_also_a_new_name(self) -> None:
        self.assertEqual({f"khudi-{s}" for s in CORE_SKILLS} & harnesses._SHIPPED, set())


del Isolated  # its subclasses run in their own file
