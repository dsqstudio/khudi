"""Local consent is specific to a source, a recipient worktree and reviewed revisions."""
from __future__ import annotations

import json
import shutil
from unittest import mock

from test_repo_mode import _make_git_repo, _run_cli
from test_v07_setup_layers_migration import Isolated

from khudilib import project, repo
from khudilib.people import dnc_add, init_people


class ProjectTrust(Isolated):
    def setUp(self):
        super().setUp()
        self.web = _make_git_repo(self.home / "web", real=True)
        self.source = _make_git_repo(self.home / "library", real=True)
        for path in (self.web, self.source):
            repo.init_repo(path)
        self.first = self.add("Preserve the author credit.", "mobile", "web")
        self.hidden = self.add("Mobile only.", "mobile")
        repo.trust_repo(self.source)
        repo.trust_repo(self.web)

    def add(self, decision, *audience):
        return repo.remember_repo(self.source, "", decision, source="PR #17", share_with=list(audience))[1]

    def command(self, *args, member=None, ok=True):
        rc, out, err = _run_cli(["project", *args, "--json"], env=self.env, cwd=member or self.web)
        if not ok:
            self.assertNotEqual(rc, 0, out)
            return err
        self.assertEqual(rc, 0, err)
        return json.loads(out)

    def link(self, member=None, source="../library"):
        token = self.command("link", source, member=member)["token"]
        self.command("link", source, "--confirm", token, member=member)

    def cases(self, member=None, roots=None):
        state = repo.inspect_repo_trust(member or self.web)
        return project.linked_cases(state, brain_dir=self.brain, roots=roots)[1]

    def test_bind_preview_to_revisions_and_recipient_without_copying_contents(self):
        self.add("Local case.")
        repo.trust_repo(self.source)
        before = repo.trust_registry_path().read_bytes()
        preview = self.command("link", "../library")
        self.assertEqual(preview["cases"], {self.first.stem: self.first.read_text()})
        self.assertFalse(self.command("status")["linked"])
        self.assertEqual(before, repo.trust_registry_path().read_bytes())
        self.assertFalse(self.cases())

        mobile = _make_git_repo(self.home / "mobile", real=True)
        repo.init_repo(mobile)
        repo.trust_repo(mobile)
        self.command("link", "../library", "--confirm", preview["token"], member=mobile, ok=False)
        self.first.write_text(self.first.read_text() + "**Limits:** Unless anonymous.\n")
        repo.trust_repo(self.source)
        self.command("link", "../library", "--confirm", preview["token"], ok=False)
        self.link()
        self.link(member=mobile)
        self.assertEqual(set(self.cases(mobile)), {self.first.stem, self.hidden.stem})
        self.assertEqual(set(self.cases()), {self.first.stem})
        self.assertNotIn("Preserve the author credit", repo.trust_registry_path().read_text())
        self.command("unlink")
        self.assertFalse(self.cases())
        self.assertEqual(len(self.cases(mobile)), 2)

    def test_only_unchanged_revisions_survive_trust_refresh(self):
        second = self.add("Keep a title.", "web")
        repo.trust_repo(self.source)
        self.link()
        updated = self.add("Newly shared.", "web")
        self.first.write_text(self.first.read_text() + "**Limits:** Unless anonymous.\n")
        self.assertTrue(self.command("status")["pending"])
        self.assertEqual(set(self.cases()), {second.stem})
        repo.trust_repo(self.source)
        self.assertEqual(set(self.cases()), {second.stem})
        self.link()
        self.assertEqual(set(self.cases()), {self.first.stem, second.stem, updated.stem})
        original = second.read_bytes()
        repo.supersede_repo_case(self.source, second.stem)
        self.assertNotIn(second.stem, self.cases())
        repo.trust_repo(self.source)
        second.write_bytes(original)
        repo.trust_repo(self.source)
        self.assertNotIn(second.stem, self.cases())

    def test_retired_case_cannot_keep_approval_under_another_filename(self):
        self.link()
        original = self.first.read_bytes()
        self.first.with_name("another.md").write_bytes(original)
        repo.supersede_repo_case(self.source, self.first.stem)
        repo.trust_repo(self.source)
        self.first.write_bytes(original)
        repo.trust_repo(self.source)
        self.assertFalse(self.cases())

    def test_markers_are_private_created_only_on_confirmation_and_never_follow_links(self):
        web_marker = self.web / ".git" / project._MARKER
        source_marker = self.source / ".git" / project._MARKER
        self.command("link", "../library")
        self.command("link", "../library", "--confirm", "wrong", ok=False)
        self.assertFalse(web_marker.exists() or source_marker.exists())
        self.link()
        self.assertNotEqual(web_marker.read_bytes(), source_marker.read_bytes())
        self.assertEqual(web_marker.stat().st_mode & 0o777, 0o600)
        elsewhere = self.home / "marker-copy"
        source_marker.rename(elsewhere)
        source_marker.symlink_to(elsewhere)
        self.assertFalse(self.cases())
        self.command("link", "../library", ok=False)
        source_marker.unlink()
        with self.assertRaises(FileExistsError):
            project._marker(self.web, create=True)
        self.assertFalse(self.cases())

    def test_recreating_a_checkout_with_reused_inodes_still_requires_new_consent(self):
        self.link()
        original = project._identity
        identities = {path: original(path, repo._load_registry()) for path in (self.web, self.source)}
        for root in (self.web, self.source):
            # Filesystems may immediately recycle both the repo and .git directory inodes.
            moved = root.with_suffix(".old")
            root.rename(moved)
            _make_git_repo(root, real=True)
            shutil.copytree(moved / ".khudi", root / ".khudi")
            with mock.patch.object(project, "_identity", side_effect=lambda path, registry: identities[path]):
                self.assertFalse(self.cases())
            shutil.rmtree(root)
            moved.rename(root)
            self.assertTrue(self.cases())

    def test_replacement_between_preview_and_first_confirmation(self):
        token = self.command("link", "../library")["token"]
        identities = {path: project._identity(path, repo._load_registry()) for path in (self.web, self.source)}
        shutil.rmtree(self.web)
        repo.init_repo(_make_git_repo(self.web, real=True))
        with mock.patch.object(project, "_identity", side_effect=lambda path, registry: identities[path]):
            self.command("link", "../library", "--confirm", token, ok=False)
        self.assertFalse((self.web / ".git" / project._MARKER).exists())
        self.link()
        self.assertTrue(self.cases())

    def test_unlink_invalidates_pending_confirmations_even_with_markers_in_place(self):
        self.link()
        self.command("unlink")
        token = self.command("link", "../library")["token"]
        self.command("link", "../library", "--confirm", token)
        self.command("unlink")
        self.command("link", "../library", "--confirm", token, ok=False)
        self.assertFalse(self.cases())

    def test_revoke_either_end_including_follow_mode(self):
        for target in (self.web, self.source):
            token = self.command("link", "../library")["token"]
            repo.untrust_repo(target)
            repo.trust_repo(target)
            self.command("link", "../library", "--confirm", token, ok=False)
            self.link()
            repo.untrust_repo(target)
            self.command("link", "../library", ok=False)
            repo.trust_repo(target)
            self.assertFalse(self.command("status")["linked"])
            self.link()
            repo.trust_repo(target, follow=True)
            self.command("link", "../library", ok=False)
            repo.trust_repo(target)
            self.assertFalse(self.cases())

    def test_active_workspace_roots_checked_before_reading_the_source(self):
        self.link()
        member = repo.inspect_repo_trust(self.web)
        with mock.patch.object(repo, "inspect_repo_trust", side_effect=AssertionError("source opened")):
            for roots in ([], [self.web], [self.source]):
                self.assertEqual(project.linked_cases(member, brain_dir=self.brain, roots=roots), ("", {}))
        self.assertEqual(set(self.cases(roots=[self.web, self.source])), {self.first.stem})

    def test_unlink_during_a_lookup_takes_effect_before_delivery(self):
        self.link()
        original = project._exports

        def revoke(*args):
            cases = original(*args)
            self.assertTrue(cases)
            self.command("unlink")
            return cases

        with mock.patch.object(project, "_exports", side_effect=revoke):
            self.assertFalse(self.cases())

    def test_clone_replacement_or_symlink_cannot_inherit_a_link(self):
        self.link()
        for path in (self.web, self.source):
            moved = path.with_suffix(".original")
            path.rename(moved)
            path.symlink_to(moved, target_is_directory=True)
            self.assertFalse(self.cases())
            path.unlink()
            shutil.copytree(moved, path)
            self.assertFalse(self.cases())
            shutil.rmtree(path)
            moved.rename(path)
            self.assertTrue(self.cases())

    def test_worktrees_have_independent_links_and_cannot_link_to_themselves(self):
        self.git(self.web, "add", "-f", ".khudi")
        self.git(self.web, "commit", "-m", "Initial cases")
        checkout = self.home / "other-worktree"
        self.git(self.web, "worktree", "add", "-b", "topic", str(checkout))
        self.link()
        self.assertFalse(self.cases(checkout))
        self.command("link", str(checkout), ok=False)
        self.link(member=checkout)
        admin = checkout / (checkout / ".git").read_text().split("gitdir: ", 1)[1].strip()
        self.assertTrue((admin / project._MARKER).is_file())
        self.assertNotEqual(project._marker(checkout), project._marker(self.web))
        self.command("unlink")
        self.assertTrue(self.cases(checkout))

    def test_invalid_or_private_cases_are_never_offered(self):
        original = self.first.read_text()
        for replacement in ("**Share with:** Web", "**Share with:** web, *",
                            "**Share with:** web\n**Share with:** mobile",
                            "**Share with:** web\n> \"Raw chat\" — User",
                            f"**Share with:** web\n**Memo text:** /home/{self.web.name}/private"):
            self.first.write_text(original.replace("**Share with:** mobile, web", replacement))
            repo.trust_repo(self.source)
            self.command("link", "../library", ok=False)
        self.first.write_text(original + "**Context:** Jordan Patel submitted the piece.\n")
        repo.trust_repo(self.source)
        self.link()
        self.assertTrue(self.cases())
        init_people(self.brain)
        dnc_add(self.brain, kind="name", value="Jordan Patel")
        self.assertFalse(self.cases())
        self.command("link", "../library", ok=False)

    def test_another_source_cannot_forward_a_received_case(self):
        self.link()
        mobile = _make_git_repo(self.home / "mobile", real=True)
        repo.init_repo(mobile)
        repo.trust_repo(mobile)
        self.command("link", "../web", member=mobile, ok=False)
        self.assertFalse(self.cases(mobile))
