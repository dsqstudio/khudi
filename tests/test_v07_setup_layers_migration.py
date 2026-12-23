"""0.7: memory first, optional layers, one setup file, and a safe upgrade from earlier versions."""
from __future__ import annotations

import hashlib
import json
import os
from isolated_env import isolated_env
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from khudilib import config, people  # noqa: E402
from khudilib.append import AppendError, remember  # noqa: E402
from khudilib.layer_kit import check_layer, new_layer, run_command  # noqa: E402
from khudilib.layers import LayerError, _expand_source, add_layer, parse_layer_toml  # noqa: E402
from khudilib.mcp import PROMPTS, TOOLS, _offered, handle_tool_call  # noqa: E402
from khudilib.migrate import MigrationError, migrate, migrate_people_db  # noqa: E402
from khudilib.names import BUNDLED_LAYERS, CORE_SKILLS, RENAMED_SKILLS  # noqa: E402

SCHEMA = (REPO_ROOT / "layers/people/skills/people/schema.sql").read_text(encoding="utf-8")


class Isolated(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(prefix="khudi-v07-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.env = {
            **isolated_env(),
            "HOME": str(self.home),
            "KHUDI_HOME": str(self.home / ".khudi"),
            "XDG_DATA_HOME": str(self.home / ".local/share"),
            "KHUDI_NO_UPDATE_CHECK": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
        }
        patcher = mock.patch.dict(os.environ, self.env, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.brain = self.home / ".khudi/profiles/default/brain"
        (self.home / ".gitignore").write_text("*\n", encoding="utf-8")  # the folder for temporary files may be inside a repository

    def khudi(self, *args: str, ok: bool = True, stdin: str = "") -> subprocess.CompletedProcess:
        r = subprocess.run(
            [str(REPO_ROOT / "khudi"), *args], input=stdin, capture_output=True, text=True, env=self.env, cwd=self.home, timeout=60
        )
        if ok:
            self.assertEqual(r.returncode, 0, msg=r.stdout + r.stderr)
        return r

    def skills(self) -> set[str]:
        return {p.name for p in (self.home / ".claude/skills").iterdir()}

    def use_mcp(self, name, ok=True):
        code = self.khudi("mcp", "use", name).stdout.split()[-1]
        return self.khudi("mcp", "use", name, "--apply", code, ok=ok)

    def git(self, repo: Path, *args: str) -> None:
        subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com", *args], check=True, capture_output=True)


class TestSetup(Isolated):
    def test_help_before_and_after_setup(self):
        self.assertIn("khudi init", self.khudi("help").stdout)
        self.assertFalse((self.home / ".khudi").exists())
        self.khudi("init")
        result = self.khudi("help").stdout
        self.assertIn("No optional layers", result)
        self.assertIn("$setup", result)
        self.assertNotIn("$write", result)

    def test_sync_does_not_publish_an_inactive_profiles_skills(self) -> None:
        (self.home / ".claude").mkdir()
        self.khudi("init")
        private = self.brain / "skills/private"
        private.mkdir()
        (private / "SKILL.md").write_text("# Private", encoding="utf-8")
        self.khudi("init", "--profile", "work")
        blocked = self.khudi("sync", "--profile", "default", ok=False)
        self.assertEqual(blocked.returncode, 2)
        self.assertIn("init --profile default", blocked.stderr)
        for action in (("layer", "update"), ("layer", "add", "writing"), ("layer", "remove", "writing")):
            blocked = self.khudi(*action, "--profile", "default", ok=False)
            self.assertIn("init --profile default", blocked.stderr)
        blocked = self.khudi("sync", "--dir", str(self.brain), ok=False)
        self.assertIn("not the active brain", blocked.stderr)
        for key, value in (("KHUDI_PROFILE", "default"), ("KHUDI_DIR", str(self.brain)), ("WISDOMS_DIR", str(self.brain))):
            with mock.patch.dict(self.env, {key: value}):
                self.assertEqual(self.khudi("sync", ok=False).returncode, 2)
        self.assertNotIn("khudi-private", self.skills())
        self.khudi("init", "--profile", "default")
        self.assertIn("khudi-private", self.skills())

    def test_repeating_init_keeps_the_active_profile(self) -> None:
        (self.home / ".cursor").mkdir()
        self.khudi("init", "--profile", "work")
        self.khudi("remember", "our work week", "--call", "Leave Fridays free.")
        self.assertIn("profile: work", self.khudi("init").stdout)
        rule = self.home / ".cursor/rules/khudi.mdc"
        self.assertIn("Leave Fridays free.", rule.read_text(encoding="utf-8"))
        self.khudi("init", "--profile", "default")
        self.assertNotIn("Leave Fridays free.", rule.read_text(encoding="utf-8"))

    def test_memory_only_by_default_and_layers_by_choice(self) -> None:
        (self.home / ".claude").mkdir()
        out = self.khudi("init").stdout
        self.assertIn("memory only", out)
        self.assertEqual(self.skills(), {f"khudi-{s}" for s in CORE_SKILLS})
        self.assertNotIn("\n1. ", (self.brain / "WISDOM.md").read_text(encoding="utf-8"))
        self.assertFalse((self.brain / "people.md").exists())
        self.assertFalse([t["name"] for t in _offered(TOOLS) if "people" in t["name"] or "loops" in t["name"]])
        self.assertEqual([p["name"] for p in _offered(PROMPTS)], ["khudi_onboarding", "khudi_dreaming_pass", "khudi_improve_skill"])
        self.assertIn("people layer is off", self.khudi("people", "gaps", ok=False).stderr)

        self.khudi("layer", "add", "people")
        self.assertIn("khudi-people", self.skills())
        self.assertTrue((self.brain / "people.md").is_file())
        self.assertEqual(sum("people" in t["name"] for t in _offered(TOOLS)), 4)
        self.khudi("codex", "person-add", "--name", "Maya Lin", "--source", "user-said")  # old name still works

        self.khudi("layer", "remove", "people")
        self.assertNotIn("khudi-people", self.skills())
        self.assertTrue((self.brain / "people.sqlite").is_file())  # turning a layer off keeps what it stored
        self.assertIn("is off", handle_tool_call("khudi_codex_query", {}, brain_dir=self.brain, db_path=self.home / "x", prof_cfg={})[0])

    def test_starters_are_chosen_and_lint_clean(self) -> None:
        self.khudi("init")
        self.khudi("starters", "add", "answer-first", "super-kiss")
        self.khudi("starters", "add", "answer-first")
        text = (self.brain / "WISDOM.md").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"^(\d+)\. ", text, re.M), ["1", "2"])
        self.khudi("lint")

    def test_config_edits_keep_the_users_own_lines(self) -> None:
        self.khudi("init")
        cfg = config.config_path()
        cfg.write_text(
            "# mine\n" + cfg.read_text(encoding="utf-8").replace("layers = []", 'layers = [  # my layers\n  "day",\n]  # end') + "\n[other]\nx = 1\n",
            encoding="utf-8",
        )
        self.khudi("layer", "add", "writing")
        text = cfg.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# mine\n"))
        self.assertIn("[other]\nx = 1", text)
        self.assertEqual(config.enabled_layers(), ["day", "writing"])
        with mock.patch.object(config, "tomllib", None):  # Python 3.9 and 3.10
            self.assertEqual(config.enabled_layers(), ["day", "writing"])

    def test_remember(self) -> None:
        self.khudi("init")
        self.khudi("remember", "no, shorter!", "--call", "Keep replies under five lines.", "--kind", "rule", "--topic", "Email Replies", "--read", "Brevity.")
        log = (self.brain / "log.md").read_text(encoding="utf-8")
        self.assertIn('> "no, shorter!" — User', log)
        self.assertIn("**Read:** *Agent's read", log)
        self.assertIn("task: email-replies", log)
        self.khudi("lint")
        eid = re.search(r"^### (\S+)", log, re.M).group(1)
        remember(self.brain, "ten is fine", "Keep replies under ten lines.", supersedes=eid)
        hook = self.khudi("hook", "--offline", stdin=json.dumps({"prompt": "hi", "session_id": "s"})).stdout
        self.assertIn("under ten lines", hook)
        self.assertNotIn("under five lines", hook)
        with self.assertRaises(AppendError):
            remember(self.brain, "", "x")
        text, err = handle_tool_call(
            "khudi_append", {"quote": "use metric", "call": "Use metric units."}, brain_dir=self.brain, db_path=self.home / "x", prof_cfg={}
        )
        self.assertFalse(err, text)

    def test_an_app_without_files_can_finish_a_dreaming_pass(self) -> None:
        self.khudi("init")
        ids = [remember(self.brain, w, c, topic="design")[0] for w, c in (("childish", "Keep pages calm."), ("shouting", "No emoji in emails."))]

        def call(**args: object) -> tuple[str, bool]:
            return handle_tool_call("khudi_curate", args, brain_dir=self.brain, db_path=self.home / "x", prof_cfg={})

        self.assertFalse(call(action="index")[1])
        self.assertFalse(call(action="playbook", topic="design", text="Calm, with character.", sources=ids)[1])
        self.assertIn("Not found", call(action="playbook", topic="design", text="Made up.", sources=["2020-01-01-nope"])[0])
        message, failed = call(action="principle", text="Calm that still has character.", sources=ids)
        self.assertTrue(failed)
        self.assertIn("user_confirmed=true", message)
        self.assertNotIn("1. Calm", (self.brain / "WISDOM.md").read_text(encoding="utf-8"))
        self.assertFalse(call(action="principle", text="Calm that still has character.", sources=ids, user_confirmed=True)[1])
        self.assertFalse(call(action="dream_note", text="Read 2 entries.")[1])
        self.assertIn("1. Calm that still has character.", (self.brain / "WISDOM.md").read_text(encoding="utf-8"))
        self.khudi("lint")

    def test_what_a_layer_makes_stays_private(self) -> None:
        self.khudi("init")
        d = new_layer("meal-plan", self.home)
        add_layer(str(d))
        (d / "tools/meal_plan.py").write_text("import os; print(os.environ['KHUDI_LAYER_DATA'])", encoding="utf-8")
        where = self.khudi("run", "meal-plan").stdout.strip()
        self.assertEqual(where, str(self.brain / "data/meal-plan"))
        self.assertEqual(where, self.khudi("layer", "data", "meal-plan").stdout.strip())
        self.assertTrue(Path(where).is_dir())
        (d / "output").mkdir()
        (d / "output/week.md").write_text("my week", encoding="utf-8")
        self.assertTrue(any("not your results" in m for ok, m in check_layer(d, run_tests=False) if not ok))

    def test_rebuild_from_two_files_and_the_brain(self) -> None:
        repo = new_layer("meal-plan", self.home / "remote")
        self.git(repo, "init", "-q")
        self.git(repo, "add", ".")
        self.git(repo, "commit", "-qm", "one")
        (self.home / ".claude").mkdir()
        self.khudi("init", "--with", f"day,file://{repo}")
        self.khudi("remember", "x", "--call", "Use metric units.")
        before = self.skills()
        (repo / "README.md").write_text("changed later", encoding="utf-8")
        self.git(repo, "commit", "-qam", "two")

        old = self.home / ".khudi"
        new = self.home / "elsewhere"
        new.mkdir()
        for keep in ("khudi.toml", "khudi.lock"):
            shutil.copy2(old / keep, new / keep)
        shutil.copytree(self.brain, new / "profiles/default/brain")
        shutil.rmtree(old)
        new.rename(old)
        shutil.rmtree(self.home / ".claude/skills")
        self.khudi("sync")
        self.assertEqual(self.skills(), before)
        self.assertNotIn("changed later", (old / "layers/meal-plan/README.md").read_text(encoding="utf-8"))  # the locked commit

    def test_dropping_a_layer_from_the_file_removes_it(self) -> None:
        (self.home / ".claude").mkdir()
        mine = new_layer("meal-plan", self.home)
        self.khudi("init", "--with", f"craft,{mine}")
        self.assertIn("meal-plan", self.skills())
        config.update_config("khudi", layers=["craft", "~/meal-plan"])  # the same folder, written by hand
        self.assertNotIn("installed layer", self.khudi("sync").stdout)
        self.assertIn("meal-plan", self.skills())
        self.khudi("layer", "add", "day")
        self.assertIn('"~/meal-plan"', config.config_path().read_text(encoding="utf-8"))
        config.update_config("khudi", layers=[])
        self.khudi("sync")
        self.assertEqual(self.skills(), {f"khudi-{s}" for s in CORE_SKILLS})
        self.assertTrue(mine.is_dir())  # the user's own folder is never deleted

    def test_never_replaces_the_users_own_skill(self) -> None:
        own = self.home / ".claude/skills/meal-plan"
        own.mkdir(parents=True)
        (own / "SKILL.md").write_text("mine", encoding="utf-8")
        out = self.khudi("init", "--with", str(new_layer("meal-plan", self.home))).stdout
        self.assertIn("kept your own skill 'meal-plan'", out)
        self.assertEqual((own / "SKILL.md").read_text(encoding="utf-8"), "mine")


class TestLayerKit(Isolated):
    def test_what_you_can_type_after_layer_add(self) -> None:
        good = {
            "writing": ("bundled", "writing"),
            "anthropics/skills": ("git", "anthropics/skills"),
            "anthropics/skills@pdf,docx": ("git", "anthropics/skills@docx,pdf"),
            "anthropics/skills/skills/pdf": ("git", "anthropics/skills@pdf"),
            "github.com/anthropics/skills": ("git", "anthropics/skills"),
            "https://github.com/anthropics/skills/": ("git", "anthropics/skills"),
            "https://github.com/anthropics/skills/tree/main/skills/pdf": ("git", "anthropics/skills@pdf"),
            "ssh://example.com/a/b.git": ("git", "ssh://example.com/a/b.git"),
        }
        for typed, want in good.items():
            self.assertEqual(_expand_source(typed)[:2], want, msg=typed)
        for typed, why in {"http://x/y": "not a safe address", "a/b#main": "main branch", "./nope": "there is no folder", "meal plan": "no layer called", "ext::sh -c x": "no layer called", "a/b; rm -rf ~": "no layer called"}.items():
            with self.assertRaisesRegex(LayerError, why):
                _expand_source(typed)

    def test_new_check_run(self) -> None:
        self.khudi("init")
        d = new_layer("meal-plan", self.home)
        results = check_layer(d)
        self.assertEqual([m for ok, m in results if ok is False and not any(w in m for w in ("TODO", "describes", "YOUR-GITHUB-NAME"))], [])
        self.assertTrue(any("TODO" in m for ok, m in results if not ok))
        add_layer(str(d))
        (self.home / "notes.md").write_text("# One\ntwo words\n", encoding="utf-8")
        self.assertIn('"headings": 1', self.khudi("run", "meal-plan", "notes.md").stdout)
        self.assertIn('"headings": 1', self.khudi("run", "meal-plan", "meal_plan", "notes.md").stdout)
        self.khudi("run", "meal-plan", "notes.md", "--go", "--output", "out.json")
        self.assertTrue((self.home / "out.json").is_file())
        with self.assertRaises(LayerError):
            new_layer("Meal Plan", self.home)

        (d / "README.md").write_text("see /" + "home/someone/x", encoding="utf-8")
        self.assertTrue(any("one machine" in m for ok, m in check_layer(d, run_tests=False) if not ok))

    def test_layer_check_never_reads_the_callers_input(self) -> None:
        d = new_layer("meal-plan", self.home)
        (d / "tests/test_prompt.py").write_text('input("Milk?")\n', encoding="utf-8")
        result = self.khudi("layer", "check", str(d), ok=False, stdin="yes\n")
        self.assertIn("[fix] layer tests failed", result.stdout)
        self.assertIn("EOFError", result.stdout)

    def test_layer_check_reports_a_stalled_test(self) -> None:
        d = new_layer("meal-plan", self.home)
        (d / "tests/test_slow.py").write_text("import time\ntime.sleep(2)\n", encoding="utf-8")
        with mock.patch("khudilib.layer_kit.LAYER_TEST_TIMEOUT", 0.2):
            self.assertIn((False, "layer tests timed out after 0.2 seconds"), check_layer(d))

    def test_missing_program_uses_nix_or_explains(self) -> None:
        self.khudi("init")
        d = new_layer("meal-plan", self.home)
        (d / "layer.toml").write_text('[layer]\nname = "meal-plan"\n[requires.bins]\nno-such-program = "ripgrep"\n', encoding="utf-8")
        add_layer(str(d))
        real = shutil.which
        with mock.patch("khudilib.layer_kit.shutil.which", lambda x: "/bin/nix" if x == "nix" else real(x)):
            cmd = run_command("meal-plan", ["a.md"])
        self.assertIn("nixpkgs#ripgrep", cmd)
        self.assertEqual(cmd[-1], "a.md")
        with mock.patch("khudilib.layer_kit.shutil.which", lambda x: None):
            with self.assertRaisesRegex(LayerError, "no-such-program"):
                run_command("meal-plan", [])

    def test_older_pack_toml_still_loads(self) -> None:
        (self.home / "pack.toml").write_text('[layer]\nname = "old"\n[requires]\nbins = ["jq", "rg"]\nnix_pkgs = ["jq", "ripgrep"]\n', encoding="utf-8")
        self.assertEqual(parse_layer_toml(self.home)["bins"], {"jq": "jq", "rg": "ripgrep"})


class TestMigration(Isolated):
    def old_install(self, *, packs: str = '["agent", "packs"]', disabled: str = "[]") -> None:
        (self.home / ".claude/skills/khudi-codex").mkdir(parents=True)
        (self.home / ".claude/skills/khudi-calm-attention").mkdir()
        (self.home / ".claude/skills/khudi-house").mkdir()
        (self.home / ".claude/skills/khudi-house/SKILL.md").write_text("---\nname: house\n---\n", encoding="utf-8")
        self.brain.mkdir(parents=True)
        for f in (REPO_ROOT / "stubs").glob("*.md"):
            shutil.copy2(f, self.brain / f.name)
        (self.home / ".khudi/khudi.toml").write_text(
            f'# my note\n[khudi]\nactive_profile = "default"\n\n[profiles.default]\nbrain_dir = "{self.brain}"\n'
            f'db_path = "{self.brain.parent}/khudi.sqlite"\nskill_packs = {packs}\ndisabled_skills = {disabled}\n',
            encoding="utf-8",
        )
        layer = self.home / "lay/skills/house"
        layer.mkdir(parents=True)
        (layer / "SKILL.md").write_text("---\nname: house\n---\n", encoding="utf-8")
        (self.home / ".khudi/layers.json").write_text(
            json.dumps({"layers": [{"slug": "lay", "spec": str(self.home / "lay"), "kind": "local", "url": "", "path": str(self.home / "lay"), "name": "lay"}]}),
            encoding="utf-8",
        )

    def old_contacts(self) -> Path:
        """A 0.6.0 database: no salt table, and do-not-contact hashes with the fixed prefix."""
        db = self.brain / "codex.sqlite"
        conn = sqlite3.connect(db)
        conn.execute("PRAGMA journal_mode = WAL")
        conn.executescript(SCHEMA)
        conn.execute("DROP TABLE IF EXISTS codex_meta")
        conn.execute("INSERT INTO person (id, name, warmth, verify_status, email) VALUES ('p_1', 'Maya Lin', 1, 'VERIFIED', 'maya@example.com')")
        blocked = hashlib.sha256(b"codex-dnc:name:blocked person").hexdigest()
        conn.execute("INSERT INTO dnc_hash (key_sha256, reason_code) VALUES (?, 'request')", (blocked,))
        conn.commit()
        self.addCleanup(conn.close)  # left open, so recent writes are still only in the -wal file
        return db

    def test_everything_survives(self) -> None:
        self.old_install(disabled='["bench-collaboration", "onboarding"]')
        self.old_contacts()
        for s in ("clear-writing", "my-cooking", "dreaming"):
            (self.brain / "skills" / s).mkdir(parents=True)
            (self.brain / "skills" / s / "SKILL.md").write_text(f"---\nname: {s}\n---\nMINE {s}\n", encoding="utf-8")
        (self.brain / ".gitignore").write_text("codex.sqlite*\n", encoding="utf-8")
        log = (self.brain / "log.md").read_bytes()

        r = self.khudi("sync")
        self.assertIn("upgraded", r.stderr)
        self.assertEqual((self.brain / "log.md").read_bytes(), log)
        self.assertEqual(people.person_brief(self.brain, "Maya Lin")["person"]["name"], "Maya Lin")
        self.assertTrue(people.dnc_check(self.brain, name="Blocked Person"))
        self.assertEqual(people.find_dnc_hits(self.brain, "Met Blocked Person today"), ["Blocked Person"])
        self.assertFalse((self.brain / "codex.sqlite").exists())
        self.assertEqual(len(list((self.home / ".khudi/backups/pre-0.7").rglob("codex.sqlite"))), 1)
        self.assertIn("people.sqlite*", (self.brain / ".gitignore").read_text(encoding="utf-8"))

        have = self.skills()
        self.assertLessEqual({"khudi-write", "khudi-dream", "khudi-my-cooking", "khudi-setup", "khudi-people", "house"}, have)
        self.assertFalse(have & {"khudi-codex", "khudi-calm-attention", "khudi-house", "khudi-delegate"})
        self.assertIn("MINE clear-writing", (self.home / ".claude/skills/khudi-write/SKILL.md").read_text(encoding="utf-8"))
        cfg = config.config_path().read_text(encoding="utf-8")
        self.assertIn("# my note", cfg)
        self.assertNotIn("skill_packs", cfg)
        self.assertEqual(config.enabled_layers(), [*BUNDLED_LAYERS, str(self.home / "lay")])

        self.assertEqual(migrate(), [])
        self.assertNotIn("upgraded", self.khudi("sync").stderr)
        first = self.khudi("hook", "--offline", stdin='{"prompt": "a", "session_id": "1"}').stdout
        self.assertIn("khudi people", first)
        self.assertNotIn("was upgraded", self.khudi("hook", "--offline", stdin='{"prompt": "a", "session_id": "2"}').stdout)

    def test_only_agent_skills_before_means_only_those_layers_after(self) -> None:
        self.old_install(packs='["agent"]')
        migrate()
        self.assertEqual([x for x in config.enabled_layers() if x in BUNDLED_LAYERS], ["writing", "research", "craft"])

    def test_damaged_contacts_are_left_alone_and_nothing_else_stops(self) -> None:
        self.old_install()
        bad = b"SQLite format 3\x00" + b"junk" * 900
        (self.brain / "codex.sqlite").write_bytes(bad)
        r = self.khudi("sync")
        self.assertIn("left exactly as it was", r.stderr)
        self.assertEqual((self.brain / "codex.sqlite").read_bytes(), bad)
        self.assertFalse((self.brain / "people.sqlite").exists())
        with self.assertRaises(people.PeopleError):
            people.add_person(self.brain, name="New", source="user-said")
        with self.assertRaises(MigrationError):
            migrate_people_db(self.brain)
        self.assertIn("contacts are unavailable", self.khudi("doctor").stdout)


class TestTextMatchesTheProduct(unittest.TestCase):
    """What an AI or a person reads must name only skills, commands, and layers that exist."""

    FILES = [
        *(p for d in ("core", "layers", "docs", "stubs") for p in (REPO_ROOT / d).rglob("*.md") if "template" not in p.parts),
        REPO_ROOT / "README.md",
        REPO_ROOT / "AGENTS.md",
    ]

    def test_names_exist(self) -> None:
        known = {*CORE_SKILLS, *(s for x in BUNDLED_LAYERS.values() for s in x), *BUNDLED_LAYERS}
        commands = set(re.findall(r'sub\.add_parser\("([a-z-]+)"', (REPO_ROOT / "khudilib/cli.py").read_text(encoding="utf-8")))
        allowed = {"layer", "layer-example", "migrated", "backup", "context", "hero", "starter"}
        problems = []
        for f in self.FILES:
            text = f.read_text(encoding="utf-8")
            text = re.sub(r"[\w-]+\.(?:png|gif|jpg|webp|mp4)\b|#[\w-]+", "", text)  # pictures and links to a heading are not skills
            for m in re.finditer(r"\bkhudi-([a-z]+(?:-[a-z]+)*)", text):
                if m.group(0) == "khudi-layers" and text[:m.start()].endswith("/"):
                    continue  # owner/khudi-layers names a repository, not a bundled skill
                if m.group(1) not in known | allowed:
                    problems.append(f"{f.relative_to(REPO_ROOT)}: khudi-{m.group(1)}")
            for m in re.finditer(r"(?:`|^|&& )(?:\./)?khudi ([a-z][a-z-]*)", text, re.M):
                if m.group(1) not in commands and (f.name, m.group(1)) != ("07-keep-it-yours.md", "codex"):  # the upgrade notes
                    problems.append(f"{f.relative_to(REPO_ROOT)}: khudi {m.group(1)}")
            for old in RENAMED_SKILLS:  # "verify-first" is also the name of a starting principle
                if "-" in old and old != "verify-first" and re.search(rf"(?<![\w-]){old}(?![\w-])", text):
                    problems.append(f"{f.relative_to(REPO_ROOT)}: old name {old}")
            for m in re.finditer(r"\b(?:agent|packs)/[a-z*]", text):
                problems.append(f"{f.relative_to(REPO_ROOT)}: old folder {m.group(0)}")
        self.assertEqual(sorted(set(problems)), [])

    def test_every_shipped_skill_is_where_names_says(self) -> None:
        self.assertEqual({p.parent.name for p in (REPO_ROOT / "core").glob("*/SKILL.md")}, set(CORE_SKILLS))
        for layer, skills in BUNDLED_LAYERS.items():
            self.assertEqual({p.parent.name for p in (REPO_ROOT / "layers" / layer / "skills").glob("*/SKILL.md")}, set(skills))
        for md in [*(REPO_ROOT / "core").glob("*/SKILL.md"), *(REPO_ROOT / "layers").glob("*/skills/*/SKILL.md")]:
            self.assertRegex(md.read_text(encoding="utf-8"), rf"\A---\nname: {md.parent.name}\ndescription:")


if __name__ == "__main__":
    unittest.main()
