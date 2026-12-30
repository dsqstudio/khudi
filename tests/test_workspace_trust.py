"""Separate initial file trust from permission to share those files."""
from __future__ import annotations

import os
import shlex
import shutil
import subprocess
from unittest import mock

from test_repo_mode import _make_git_repo, _run_cli
from test_v07_setup_layers_migration import Isolated
from khudilib import repo, workspace_trust


class WorkspaceTrust(Isolated):
    def setUp(self):
        super().setUp()
        self.one, self.two = self.paths = [
            _make_git_repo(self.home / seat / "api", real=True) for seat in ("a", "b")
        ]
        repo.init_repo(self.one)
        self.call = "Use a cursor for the live feed."
        self.case = repo.remember_repo(self.one, "", self.call, source="PR #7", share_with=["web"])[1]
        shutil.copytree(self.one / ".khudi", self.two / ".khudi")

    def review(self, token=None):
        with repo._registry_lock():
            return workspace_trust.review(self.paths, repo._load_registry(), token)

    def test_cli_initial_approval_never_grants_a_link(self):
        web = _make_git_repo(self.home / "one seat" / "web", real=True)
        repo.init_repo(web)
        args = ["project", "review", "a/api", "one seat/web", "--trust"]
        code, out, err = _run_cli(args, env=self.env, cwd=self.home)
        self.assertEqual(code, 0, err)
        command = shlex.split(out.splitlines()[-1])
        self.assertEqual(command[:3], ["khudi", "project", "review"])
        code, out, err = _run_cli(command[1:], env=self.env, cwd=self.home)
        self.assertEqual(code, 0, err)
        self.assertTrue(repo.inspect_repo_trust(web).trusted)
        self.assertNotIn("project_links", repo._load_registry())
        code, out, err = _run_cli(args[:-1] + ["--confirm", command[command.index("--confirm") + 1]],
                                  env=self.env, cwd=self.home)
        self.assertNotEqual(code, 0, out)
        self.assertNotIn("project_links", repo._load_registry())

    def test_group_revisions_keep_exact_paths_and_grant_no_links(self):
        info, preview = self.review()
        self.assertEqual(info["new_count"], 2)
        self.assertEqual(len(info["files"]), 1)
        self.assertEqual(preview.count("**Call:** " + self.call), 1)
        self.assertEqual(info["files"][0]["content"], self.case.read_text())
        for root in self.paths:
            self.assertIn(str(root / ".khudi/cases" / self.case.name), preview)
            self.assertFalse(repo.inspect_repo_trust(root).trusted)
            self.assertFalse((root / ".git/khudi-project-id").exists())
        self.assertFalse(repo.trust_registry_path().exists())
        self.review(info["token"])
        self.assertEqual(set(repo._load_registry()), {repo.repo_identity(p) for p in self.paths})
        self.assertNotIn(self.call, repo.trust_registry_path().read_text())
        self.assertNotIn("token", self.review()[0])
        self.case.write_text(self.case.read_text().replace("a cursor", "a key"))
        self.assertFalse(repo.inspect_repo_trust(self.one).approved_contents)
        self.assertTrue(repo.inspect_repo_trust(self.two).approved_contents)

    def test_existing_trust_is_never_updated_and_follow_is_refused(self):
        repo.trust_repo(self.one, follow=True)
        with self.assertRaisesRegex(repo.RepoError, "pinned"):
            self.review()
        repo.trust_repo(self.one)
        previous = repo._load_registry()
        self.case.write_text(self.case.read_text().replace("a cursor", "a key"))
        preview = self.review()[0]
        self.assertEqual((preview["new_count"], preview["existing_count"]), (1, 1))
        self.review(preview["token"])
        self.assertEqual(repo._load_registry()[repo.repo_identity(self.one)], next(iter(previous.values())))
        self.assertFalse(repo.inspect_repo_trust(self.one).approved_contents)

    def test_changed_file_replaced_checkout_and_revoked_approval_invalidate_preview(self):
        original = self.case.read_text()
        token = self.review()[0]["token"]
        self.case.write_text(original.replace("a cursor", "a key"))
        with self.assertRaises(repo.RepoError):
            self.review(token)
        self.case.write_text(original)
        moved = self.two.rename(self.two.with_name("replaced"))
        shutil.copytree(moved, self.two)
        with self.assertRaises(repo.RepoError):
            self.review(token)
        self.assertFalse(repo._load_registry())
        token = self.review()[0]["token"]
        self.review(token)
        for path in self.paths:
            repo.untrust_repo(path)
        with self.assertRaises(repo.RepoError):
            self.review(token)
        self.assertFalse(repo._load_registry())

    def test_shared_git_trust_requires_matching_worktrees(self):
        for args in (["add", "-f", ".khudi"], ["commit", "-qm", "Decisions"],
                     ["worktree", "add", "-q", "--detach", str(self.home / "linked")]):
            subprocess.run(["git", "-C", str(self.one), *args], check=True)
        self.paths = [self.one, self.home / "linked"]
        info, preview = self.review()
        self.assertEqual(info["new_count"], 1)
        self.assertIn("all worktrees", preview)
        self.case.write_text(self.case.read_text().replace("a cursor", "a key"))
        with self.assertRaisesRegex(repo.RepoError, "different files"):
            self.review(info["token"])
        self.assertFalse(repo._load_registry())

        self.case.write_text(self.case.read_text().replace("a key", "a cursor"))
        self.review(self.review()[0]["token"])
        for root in self.paths:
            self.assertTrue(repo.inspect_repo_trust(root).trusted)

    def test_earlier_checkout_changes_during_trust_confirmation(self):
        token = self.review()[0]["token"]
        lint = repo._lint_snapshot

        def edit_first(root, *args, **kwargs):
            result = lint(root, *args, **kwargs)
            if root == self.two:
                self.case.write_text(self.case.read_text().replace("a cursor", "a key"))
            return result

        with mock.patch.object(repo, "_lint_snapshot", side_effect=edit_first):
            with self.assertRaisesRegex(repo.RepoError, "changed during review"):
                self.review(token)
        self.assertFalse(repo._load_registry())

    def test_no_partial_save_or_hidden_content(self):
        token = self.review()[0]["token"]
        with mock.patch.object(repo, "_save_registry", side_effect=OSError):
            with self.assertRaises(OSError):
                self.review(token)
        self.assertFalse(repo._load_registry())
        original = self.case.read_text()
        for suffix in ("\n> \"Verbatim scratchpad\" — User", "\x1b[2J", "\u202e", "\u200b", "\u2028"):
            self.case.write_text(original + suffix)
            with self.assertRaises(repo.RepoError):
                self.review()
        self.case.unlink()
        self.case.symlink_to(self.two / ".khudi/cases" / self.case.name)
        with self.assertRaises(repo.RepoError):
            self.review()
        self.case.unlink()
        os.mkfifo(self.case)
        with self.assertRaises(repo.RepoError):
            self.review()
        self.assertFalse(repo._load_registry())
