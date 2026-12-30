"""Unit tests for pull-based Dreaming nudges, cached update hints, `./khudi hook`, and harness wiring."""
from __future__ import annotations

import datetime
import json
import os
from isolated_env import isolated_env
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from khudilib.harnesses import HARNESSES, sync_skills_to_harnesses  # noqa: E402
from khudilib.nudges import backup_status, cached_update_status, dreaming_status, onboarding_status  # noqa: E402


class TestNudgesAndHooks(unittest.TestCase):
    def test_dreaming_status_thresholds(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-drm-") as tmp:
            brain = Path(tmp) / "brain"
            brain.mkdir()
            (brain / "dreams.md").write_text("# Dreams\n\n## 2026-12-01 · Seed\n- initial\n", encoding="utf-8")
            (brain / "log.md").write_text(
                "# Log\n\n### 2026-01-01-starter-one · Starter\n"
                "meta: rule · task: global · lanes: all · tags: starter · people: — · status: active\n"
                "by: khudi · source: starter · supersedes: —\n\n"
                "quote: house text\n**Call:** starter.\n**Read:** *House text.*\n",
                encoding="utf-8",
            )

            st0 = dreaming_status(brain, today=datetime.date(2026, 12, 10))
            self.assertFalse(st0["due"])
            self.assertEqual(st0["new_entries"], 0)

            # One new entry 9 days after last dream (>= 7 days) triggers due nudge
            with (brain / "log.md").open("a", encoding="utf-8") as fh:
                fh.write(
                    "\n### 2026-12-02-short-brief · Keep updates crisp\n"
                    "meta: decision · task: global · lanes: all · tags: prose · people: — · status: active\n"
                    'by: tester · source: chat · supersedes: —\n\n> "Keep updates crisp" — User\n'
                    "**Call:** Answer first.\n**Read:** *Tester's read, interpretation.*\n"
                )
            st1 = dreaming_status(brain, today=datetime.date(2026, 12, 10))
            self.assertTrue(st1["due"])
            self.assertIn("[khudi] Dreaming due", st1["message"])
            self.assertIn("Answer the user fully first", st1["message"])
            self.assertIn("khudi-dream", st1["message"])
            self.assertEqual(st1["uncovered_evenings"], 9)
            self.assertNotIn("offer a separate", st1["message"])

            # Fresh dream pass today clears due state
            with (brain / "dreams.md").open("a", encoding="utf-8") as fh:
                fh.write("\n## 2026-12-10 · Weekly pass\n- tidy\n")
            st2 = dreaming_status(brain, today=datetime.date(2026, 12, 10))
            self.assertFalse(st2["due"])
            self.assertEqual(st2["new_entries"], 0)

    def test_package_update_ignores_enclosing_git_checkout(self):
        from unittest.mock import patch
        from khudilib.updater import check_update, upgrade_hint

        with tempfile.TemporaryDirectory() as tmp:
            package = Path(tmp) / ".venv/site-packages"
            package.mkdir(parents=True)
            (Path(tmp) / ".git").mkdir()
            with patch("khudilib.updater._git") as git, patch("khudilib.updater._check_pypi_update") as pypi:
                pypi.return_value = {"upstream": "PyPI", "status": "update-available"}
                check_update(package, fetch=False)
                pypi.assert_not_called()
                hint = upgrade_hint(check_update(package))
                self.assertIn("uv tool upgrade khudi && khudi sync", hint)
                self.assertIn("pip install --upgrade khudi", hint)
                self.assertNotIn("--apply", hint)
                git.assert_not_called()
                self.assertIn("khudi update --apply", upgrade_hint({"upstream": "origin/main"}))

    def test_refresh_reaches_offline_apps_until_the_installed_version_changes(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp, patch("khudilib.nudges.check_update") as check:
            cache = Path(tmp) / "update.json"
            check.return_value = {"upstream": "PyPI", "status": "update-available", "behind": 1}
            cached_update_status(cache_path=cache, refresh=True)
            offline = cached_update_status(cache_path=cache, allow_network=False)
            self.assertIn("uv tool upgrade khudi && khudi sync", offline["message"])
            with patch.dict(os.environ, KHUDI_NO_UPDATE_CHECK="1"):
                self.assertEqual(cached_update_status(cache_path=cache)["message"], "")
            check.assert_called_once()
            check.return_value = {"status": "not-git"}
            with patch("khudilib.nudges.__version__", "9.9.9"):
                self.assertEqual(cached_update_status(cache_path=cache, allow_network=False)["message"], "")
                self.assertFalse(check.call_args.kwargs["fetch"])
            check.return_value = {"status": "up-to-date"}
            cached_update_status(cache_path=cache, refresh=True)
            self.assertEqual(cached_update_status(cache_path=cache, allow_network=False)["message"], "")

    def test_cached_update_status_ttl_and_remote_detection(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-updc-") as tmp:
            t = Path(tmp)
            bare = t / "remote.git"
            seed = t / "seed"
            clone = t / "clone"
            cache = t / "update-check.json"

            subprocess.run(["git", "init", "--bare", "-b", "main", str(bare)], check=True, capture_output=True)
            subprocess.run(["git", "clone", str(bare), str(seed)], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(seed), "config", "user.email", "test@example.com"], check=True)
            subprocess.run(["git", "-C", str(seed), "config", "user.name", "Tester"], check=True)
            (seed / "f.txt").write_text("v1\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(seed), "add", "."], check=True)
            subprocess.run(["git", "-C", str(seed), "commit", "-m", "init"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(seed), "push", "-u", "origin", "main"], check=True, capture_output=True)
            subprocess.run(["git", "clone", str(bare), str(clone)], check=True, capture_output=True)

            # Warm cache as up-to-date
            u0 = cached_update_status(clone, cache_path=cache, ttl_seconds=86400)
            self.assertEqual(u0["status"], "up-to-date")
            self.assertEqual(u0["message"], "")

            # Push upstream commit, but cache within TTL stays cached until ttl=0
            (seed / "f.txt").write_text("v2\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(seed), "add", "."], check=True)
            subprocess.run(["git", "-C", str(seed), "commit", "-m", "v2"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(seed), "push"], check=True, capture_output=True)

            u1 = cached_update_status(clone, cache_path=cache, ttl_seconds=86400)
            self.assertEqual(u1["status"], "up-to-date")

            u2 = cached_update_status(clone, cache_path=cache, ttl_seconds=0)
            self.assertEqual(u2["status"], "update-available")
            self.assertIn("[khudi] Update available", u2["message"])

    def test_all_harnesses_rules_and_claude_hook(self) -> None:
        self.assertEqual(
            [h.id for h in HARNESSES],
            ["claude", "cursor", "antigravity", "codex", "deepseek", "t3", "hermes", "openclaw", "rakazo"],
        )
        with tempfile.TemporaryDirectory(prefix="khudi-allh-") as tmp:
            home = Path(tmp)
            with mock.patch.dict(os.environ, {**isolated_env(), "HOME": str(home), "KHUDI_HOME": str(home / ".khudi")}, clear=True):
                # Pre-create Claude settings.json with unrelated key to confirm preservation + idempotency
                (home / ".claude").mkdir(parents=True)
                (home / ".claude/settings.json").write_text(json.dumps({"model": "sonnet"}), encoding="utf-8")

                (home / ".codex/rules").mkdir(parents=True)
                (home / ".codex/AGENTS.md").write_text("My own Codex notes.\n", encoding="utf-8")
                (home / ".codex/rules/khudi.md").write_text("old", encoding="utf-8")

                rep1 = sync_skills_to_harnesses(force_all=True, install_hooks=True)
                self.assertEqual(set(rep1.keys()), {h.id for h in HARNESSES})
                self.assertTrue((home / ".claude/skills/khudi-remember/SKILL.md").is_file())
                claude_rule = (home / ".claude/rules/khudi.md").read_text(encoding="utf-8")
                self.assertIn("hydrate", claude_rule)
                self.assertIn("remember", claude_rule)
                self.assertIn("Only the user changes their principles", claude_rule)
                self.assertTrue((home / ".cursor/rules/khudi.mdc").is_file())
                self.assertIn("alwaysApply: true", (home / ".cursor/rules/khudi.mdc").read_text(encoding="utf-8"))
                self.assertTrue((home / ".gemini/config/rules/khudi.md").is_file())
                # Codex reads AGENTS.md, so Khudi keeps its own marked block there and leaves the rest alone
                codex_rule = (home / ".codex/AGENTS.md").read_text(encoding="utf-8")
                self.assertTrue(codex_rule.startswith("My own Codex notes."))
                self.assertIn("# Khudi: the user's own memory", codex_rule)
                self.assertFalse((home / ".codex/rules/khudi.md").exists())
                self.assertTrue((home / ".dsh/AGENTS.md").is_file())
                self.assertTrue((home / ".dsh/skills/khudi-remember/SKILL.md").is_file())
                self.assertTrue((home / ".t3/rules/khudi.md").is_file())
                self.assertTrue((home / ".hermes/rules/khudi.md").is_file())
                self.assertTrue((home / ".openclaw/rules/khudi.md").is_file())
                self.assertTrue((home / ".rakazo/rules/khudi.md").is_file())

                settings = json.loads((home / ".claude/settings.json").read_text(encoding="utf-8"))
                self.assertEqual(settings["model"], "sonnet")
                self.assertEqual(len(settings["hooks"]["UserPromptSubmit"]), 1)
                self.assertIn("hook", settings["hooks"]["UserPromptSubmit"][0]["hooks"][0]["command"])

                # Second sync must remain idempotent (no duplicate UserPromptSubmit hook)
                sync_skills_to_harnesses(force_all=True, install_hooks=True)
                settings2 = json.loads((home / ".claude/settings.json").read_text(encoding="utf-8"))
                self.assertEqual(len(settings2["hooks"]["UserPromptSubmit"]), 1)
                self.assertEqual(len(settings2["hooks"]["SessionStart"]), 1)
                self.assertEqual((home / ".codex/AGENTS.md").read_text(encoding="utf-8").count("khudi:start"), 1)

    def test_khudi_hook_cli(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-hook-") as tmp:
            home = Path(tmp)
            env = {
                **isolated_env(),
                "HOME": str(home),
                "KHUDI_HOME": str(home / ".khudi"),
                "XDG_DATA_HOME": str(home / ".local/share"),
                "KHUDI_NO_UPDATE_CHECK": "1",
            }
            # Before init: hook must exit 0 and emit Day-0 onboarding context so Turn 1 wakes onboarding
            r0 = subprocess.run(
                [str(REPO_ROOT / "khudi"), "hook", "--offline"],
                input=json.dumps({"prompt": "help me write an email"}),
                capture_output=True,
                text=True,
                env=env,
                timeout=20,
            )
            self.assertEqual(r0.returncode, 0)
            self.assertIn("<khudi-context>", r0.stdout)
            self.assertIn("[khudi] First-time setup", r0.stdout)

            subprocess.run(
                [str(REPO_ROOT / "khudi"), "init", "--profile", "p1"],
                capture_output=True,
                text=True,
                env=env,
                check=True,
                timeout=20,
            )
            r1 = subprocess.run(
                [str(REPO_ROOT / "khudi"), "hook", "--profile", "p1", "--offline"],
                input=json.dumps({"prompt": "verify sources before speaking"}),
                capture_output=True,
                text=True,
                env=env,
                timeout=20,
            )
            self.assertEqual(r1.returncode, 0, msg=r1.stderr)
            self.assertIn("<khudi-context>", r1.stdout)
            self.assertIn("</khudi-context>", r1.stdout)

    def test_backup_status_weekly_nudge(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-bk-") as tmp:
            t = Path(tmp)
            khome = t / "khudi_home"
            khome.mkdir()
            brain = khome / "profiles" / "default" / "brain"
            brain.mkdir(parents=True)
            (khome / "khudi.toml").write_text('active_profile = "default"\n', encoding="utf-8")
            (brain / "log.md").write_text(
                "# Log\n\n### 2026-01-01-starter-one · Starter\n"
                "meta: rule · task: global · lanes: all · tags: starter · people: — · status: active\n"
                "by: khudi · source: starter · supersedes: —\n\n"
                "quote: house text\n**Call:** starter.\n**Read:** *House text.*\n",
                encoding="utf-8",
            )
            stamp = khome / "last-backup"
            old_kh = os.environ.get("KHUDI_HOME")
            try:
                os.environ["KHUDI_HOME"] = str(khome)
                # Brand-new Day-0 stub brain with fresh khudi.toml stays silent
                b0 = backup_status(brain, stamp_path=stamp)
                self.assertFalse(b0["due"])
                self.assertEqual(b0["message"], "")

                # Adding one real personal entry with no backup stamp triggers reminder
                with (brain / "log.md").open("a", encoding="utf-8") as fh:
                    fh.write(
                        "\n### 2026-12-10-real-note · Keep backups weekly\n"
                        "meta: decision · task: global · lanes: all · tags: backups · people: — · status: active\n"
                        'by: tester · source: chat · supersedes: —\n\n> "Back it up weekly" — User\n'
                        "**Call:** Snapshot ~/.khudi weekly.\n**Read:** *Tester's read, interpretation.*\n"
                    )
                b1 = backup_status(brain, stamp_path=stamp)
                self.assertTrue(b1["due"])
                self.assertIn("[khudi] Backup reminder", b1["message"])

                # Fresh stamp clears the nudge
                stamp.write_text("ok\n", encoding="utf-8")
                now = stamp.stat().st_mtime
                b2 = backup_status(brain, stamp_path=stamp, now_ts=now + 60)
                self.assertFalse(b2["due"])
                self.assertEqual(b2["message"], "")

                # 8 days later triggers weekly reminder again
                b3 = backup_status(brain, stamp_path=stamp, now_ts=now + (8 * 86400))
                self.assertTrue(b3["due"])
                self.assertIn("last backup 8d ago", b3["message"])

                # last_backup in khudi.toml is honoured for 7-day cadence
                stamp.unlink()
                recent_day = (datetime.date.today() - datetime.timedelta(days=2)).isoformat()
                (khome / "khudi.toml").write_text(
                    f'[khudi]\nactive_profile = "default"\nlast_backup = "{recent_day}"\n',
                    encoding="utf-8",
                )
                b4 = backup_status(brain, stamp_path=stamp)
                self.assertFalse(b4["due"])

                stale_day = (datetime.date.today() - datetime.timedelta(days=10)).isoformat()
                (khome / "khudi.toml").write_text(
                    f'[khudi]\nactive_profile = "default"\nlast_backup = "{stale_day}"\n',
                    encoding="utf-8",
                )
                b5 = backup_status(brain, stamp_path=stamp)
                self.assertTrue(b5["due"])
                self.assertIn("[khudi] Backup reminder", b5["message"])
            finally:
                if old_kh is None:
                    os.environ.pop("KHUDI_HOME", None)
                else:
                    os.environ["KHUDI_HOME"] = old_kh

    def test_autonomous_dream_state_cli(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-drmcli-") as tmp:
            home = Path(tmp)
            env = {
                **isolated_env(),
                "HOME": str(home),
                "KHUDI_HOME": str(home / ".khudi"),
                "XDG_DATA_HOME": str(home / ".local/share"),
                "KHUDI_NO_UPDATE_CHECK": "1",
            }
            subprocess.run([str(REPO_ROOT / "khudi"), "init"], env=env, check=True, capture_output=True, timeout=20)

            r_done = subprocess.run(
                [
                    str(REPO_ROOT / "khudi"),
                    "dream",
                    "--mark-done",
                    "--cutoff",
                    "2026-12-10T18:10:00+00:00",
                    "--summary",
                    "Nightly pass complete",
                    "--json",
                ],
                env=env,
                check=True,
                capture_output=True,
                text=True,
                timeout=20,
            )
            st_done = json.loads(r_done.stdout)
            self.assertEqual(st_done["cutoffs"]["log"], "2026-12-10")
            self.assertIsNone(st_done["handed_back"])
            self.assertIsNotNone(st_done["last_success"])

            # Handback records attempt + reason without advancing cutoffs or last_success
            r_hb = subprocess.run(
                [str(REPO_ROOT / "khudi"), "dream", "--handback", "transcript permission denied", "--json"],
                env=env,
                check=True,
                capture_output=True,
                text=True,
                timeout=20,
            )
            st_hb = json.loads(r_hb.stdout)
            self.assertEqual(st_hb["cutoffs"]["log"], "2026-12-10")
            self.assertEqual(st_hb["last_success"], st_done["last_success"])
            self.assertEqual(st_hb["handed_back"]["reason"], "transcript permission denied")

            r_st = subprocess.run(
                [str(REPO_ROOT / "khudi"), "dream", "--status", "--json"],
                env=env,
                check=True,
                capture_output=True,
                text=True,
                timeout=20,
            )
            st_now = json.loads(r_st.stdout)
            self.assertTrue(st_now["due"])
            self.assertEqual(st_now["handed_back"]["reason"], "transcript permission denied")

    def test_onboarding_status_uninitialised_starter_and_complete(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-ob-") as tmp:
            brain = Path(tmp) / "brain"
            o0 = onboarding_status(brain)
            self.assertTrue(o0["due"])
            self.assertEqual(o0["stage"], "uninitialised")
            self.assertIn("[khudi] First-time setup", o0["message"])

            brain.mkdir()
            (brain / "dreams.md").write_text("# Dreams\n\n## 2026-01-01 · Starter Seed\n- init\n", encoding="utf-8")
            (brain / "log.md").write_text(
                "# Log\n\n### 2026-01-01-starter-one · Starter\n"
                "meta: rule · task: global · lanes: all · tags: starter · people: — · status: active\n"
                "by: khudi · source: starter · supersedes: —\n\n"
                "quote: house text\n**Call:** starter.\n**Read:** *House text.*\n",
                encoding="utf-8",
            )
            o1 = onboarding_status(brain)
            self.assertTrue(o1["due"])
            self.assertEqual(o1["stage"], "starter-only")
            self.assertIn("[khudi] Day-0 onboarding ready", o1["message"])

            with (brain / "log.md").open("a", encoding="utf-8") as fh:
                fh.write(
                    "\n### 2026-12-13-focus-work · Keep focus on work\n"
                    "meta: decision · task: global · lanes: all · tags: focus · people: — · status: active\n"
                    'by: tester · source: chat · supersedes: —\n\n> "Focus on work" — User\n'
                    "**Call:** Run work focus.\n**Read:** *Tester's read, interpretation.*\n"
                )
            o2 = onboarding_status(brain)
            self.assertFalse(o2["due"])
            self.assertEqual(o2["stage"], "complete")

    def test_per_profile_dream_state_doctor_and_wheel_update(self) -> None:
        from khudilib.people import init_people
        from khudilib.doctor import run_doctor
        from khudilib.nudges import load_dream_state, record_dream_done
        from khudilib.updater import apply_update

        with tempfile.TemporaryDirectory(prefix="khudi-profdoc-") as tmp:
            home = Path(tmp)
            khome = home / ".khudi"
            brain_a = khome / "profiles" / "work" / "brain"
            brain_b = khome / "profiles" / "personal" / "brain"
            brain_a.mkdir(parents=True)
            brain_b.mkdir(parents=True)

            # Per-profile dream-state isolation
            record_dream_done(cutoff="2026-12-01", summary="work done", brain_dir=brain_a)
            st_a = load_dream_state(brain_dir=brain_a)
            st_b = load_dream_state(brain_dir=brain_b)
            self.assertEqual(st_a["cutoffs"]["log"], "2026-12-01")
            self.assertEqual(st_b["cutoffs"], {})
            self.assertTrue((brain_a.parent / "dream-state.json").is_file())

            # An unsupported package install must not report a successful upgrade
            rc_upd, msg_upd = apply_update(home / "not-a-git-repo")
            self.assertEqual(rc_upd, 1)
            self.assertIn("uv tool upgrade khudi && khudi sync", msg_upd)

            # Doctor checks: false +hook eliminated, stale inbox, weekly spike, codex snapshot age
            old_home = os.environ.get("HOME")
            old_kh = os.environ.get("KHUDI_HOME")
            old_noupd = os.environ.get("KHUDI_NO_UPDATE_CHECK")
            try:
                os.environ["HOME"] = str(home)
                os.environ["KHUDI_HOME"] = str(khome)
                os.environ["KHUDI_NO_UPDATE_CHECK"] = "1"
                (home / ".claude").mkdir(parents=True)
                (home / ".claude/settings.json").write_text(json.dumps({"model": "sonnet"}), encoding="utf-8")

                for fname in ("WISDOM.md", "playbooks.md", "index.md", "dreams.md"):
                    (brain_a / fname).write_text(f"# {fname}\n", encoding="utf-8")
                today_str = datetime.date.today().isoformat()
                spike_entries = [
                    f"### {today_str}-e{i} · Entry {i}\n"
                    f"meta: decision · task: global · lanes: all · tags: t · people: — · status: active\n"
                    f"by: noisybot · source: chat · supersedes: —\n\n"
                    f'> "note {i}" — User\n**Call:** call {i}.\n**Read:** *Bot read — interpretation.*\n'
                    for i in range(22)
                ]
                (brain_a / "log.md").write_text("# Log\n\n" + "\n".join(spike_entries), encoding="utf-8")
                stale_ib = brain_a / "inbox-laptop.md"
                stale_ib.write_text("# Inbox\n\n### 2026-12-01-x · Pending\n", encoding="utf-8")
                old_ts = (datetime.datetime.now(tz=datetime.timezone.utc) - datetime.timedelta(hours=48)).timestamp()
                os.utime(stale_ib, (old_ts, old_ts))
                init_people(brain_a)

                _, lines = run_doctor(dir_override=str(brain_a))
                joined = "\n".join(lines)
                self.assertNotIn("+hook", joined)
                self.assertIn("Unmerged inbox 'inbox-laptop.md'", joined)
                self.assertIn("Weekly log spike: author 'noisybot'", joined)
                self.assertIn("People snapshot:", joined)
                self.assertIn("no snapshot yet", joined)
            finally:
                if old_home is not None:
                    os.environ["HOME"] = old_home
                if old_kh is None:
                    os.environ.pop("KHUDI_HOME", None)
                else:
                    os.environ["KHUDI_HOME"] = old_kh
                if old_noupd is None:
                    os.environ.pop("KHUDI_NO_UPDATE_CHECK", None)
                else:
                    os.environ["KHUDI_NO_UPDATE_CHECK"] = old_noupd


if __name__ == "__main__":
    unittest.main()
