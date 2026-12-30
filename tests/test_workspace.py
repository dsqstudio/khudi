"""The batch is a local review, never an instruction to follow a directory."""
from __future__ import annotations

import json
import shlex
import shutil
from unittest import mock

from test_repo_mode import _make_git_repo, _run_cli
from test_v07_setup_layers_migration import Isolated

from khudilib import project, repo


class Workspace(Isolated):
    def setUp(self):
        super().setUp()
        self.base = (self.home / "work space").resolve()
        self.api, self.shop, self.mobile = [
            _make_git_repo(self.base / name, real=True) for name in ("api", "shop", "mobile")]
        for root in (self.api, self.shop, self.mobile):
            repo.init_repo(root)
        self.call = "The API sends prices in cents."
        self.case = repo.remember_repo(self.api, "", self.call, surface="price", source="PR #12",
                                       share_with=["shop", "mobile"])[1]
        self.args = ("api", "shop", "mobile")

    def cli(self, *args, cwd=None, ok=True):
        rc, out, err = _run_cli(["project", *args], env=self.env, cwd=cwd or self.base)
        if not ok:
            self.assertNotEqual(rc, 0, out)
            return err
        self.assertEqual(rc, 0, err)
        return out

    def review(self, *args, **opts):
        out = self.cli("review", *args, "--json", **opts)
        return json.loads(out) if opts.get("ok", True) else out

    def approve(self, *args):
        preview = self.review(*args)
        self.review(*args, "--confirm", preview["token"])
        return preview

    def cases(self, path):
        return project.linked_cases(repo.inspect_repo_trust(path), brain_dir=self.brain)[1]

    def trust(self):
        self.approve(*self.args, "--trust")

    def test_printed_commands_separate_initial_trust_from_links(self):
        self.assertIn("--trust", self.review(*self.args, ok=False))
        for extra in [("--trust",), ()]:
            text = self.cli("review", *self.args, *extra)
            self.assertEqual(text.count("**Call:** " + self.call), 1)
            self.assertFalse(self.cases(self.shop))
            command = shlex.split(text.splitlines()[-1])
            self.assertEqual(command[:3], ["khudi", "project", "review"])
            self.cli(*command[2:])
        for path in (self.shop, self.mobile):
            self.assertIn(self.case.stem, self.cases(path))
            self.assertFalse(json.loads(self.cli("status", "--json", cwd=path))["pending"])
        self.assertNotIn(self.call, repo.trust_registry_path().read_text())
        self.assertNotIn("token", self.review(*self.args))

    def test_same_named_clones_exact_members_relative_to_manifest(self):
        self.trust()
        other = _make_git_repo(self.base / "nested" / "shop", real=True)
        repo.init_repo(other)
        repo.trust_repo(other)
        manifest = self.base / "workspace.json"
        plan = dict(groups=[dict(source="api", recipients=["shop"])])
        manifest.write_text(json.dumps(plan))
        args = ("--file", str(manifest))
        preview = self.review(*args, cwd=self.home)
        plan["groups"][0]["recipients"] = ["nested/shop"]
        manifest.write_text(json.dumps(plan))
        self.review(*args, "--confirm", preview["token"], ok=False)
        self.approve(*args)
        self.assertFalse(self.cases(self.shop))
        self.assertTrue(self.cases(other))
        self.assertTrue(self.review(*self.args)["token"])
        self.assertFalse(self.cases(self.mobile))
        self.assertTrue(self.cases(other))  # omission never removes a link

    def test_stale_update_and_removal_cannot_partially_apply_or_replay(self):
        self.trust()
        self.approve(*self.args)
        before = self.case.read_text()
        self.case.write_text(before + "**Limits:** Australian dollars only.\n")
        self.assertFalse(self.cases(self.shop))
        repo.trust_repo(self.api)
        self.assertFalse(self.cases(self.mobile))
        plan = self.base / "links.json"
        plan.write_text(json.dumps(dict(groups=[dict(source="api", recipients=["mobile"])], remove=["shop"])))
        args = ("--file", str(plan))
        preview = self.review(*args)
        row = preview["links"][0]
        self.assertEqual(row["cases"]["cases/" + self.case.name]["action"], "change")
        self.cli("unlink", cwd=self.shop)
        self.review(*args, "--confirm", preview["token"], ok=False)
        self.assertFalse(self.cases(self.mobile))
        self.approve(*self.args)
        self.review(*args, "--confirm", preview["token"], ok=False)
        self.approve(*args)
        self.assertFalse(self.cases(self.shop))
        self.assertTrue(self.cases(self.mobile))
        self.approve("--remove", "mobile")
        self.assertFalse(self.cases(self.mobile))

    def test_individual_links_never_overwritten_or_removed(self):
        self.trust()
        token = json.loads(self.cli("link", "../api", "--json", cwd=self.shop))["token"]
        self.cli("link", "../api", "--confirm", token, cwd=self.shop)
        previous = repo._load_registry()[project._LINKS][str(self.shop)]
        self.assertEqual(self.approve(*self.args)["links"][0]["action"], "individual")
        self.review("--remove", "shop", ok=False)
        self.review("mobile", "shop", ok=False)
        self.assertEqual(repo._load_registry()[project._LINKS][str(self.shop)], previous)
        self.assertTrue(self.cases(self.shop))

    def test_replacement_and_failure_before_write_leave_no_partial_approval(self):
        self.trust()
        token = self.review(*self.args)["token"]
        moved = self.mobile.rename(self.base / "old")
        shutil.copytree(moved, self.mobile)
        self.review(*self.args, "--confirm", token, ok=False)
        self.assertFalse(repo.inspect_repo_trust(self.mobile).trusted)
        self.assertEqual(self.approve(*self.args, "--trust")["new_count"], 1)
        before = repo.trust_registry_path().read_bytes()
        token = self.review(*self.args)["token"]
        marker = project._marker

        def fail_last(root, *, create=False):
            if create and root == self.mobile:
                raise OSError("No space")
            return marker(root, create=create)

        with mock.patch.object(project, "_marker", side_effect=fail_last):
            self.assertIn("No space", self.review(*self.args, "--confirm", token, ok=False))
        self.assertEqual(before, repo.trust_registry_path().read_bytes())
        self.assertFalse(self.cases(self.shop))
        self.approve(*self.args)
        self.assertTrue(self.cases(self.mobile))

    def test_edit_during_review_and_lookup_withholds_the_case(self):
        self.trust()
        token = self.review(*self.args)["token"]
        original = self.case.read_text()
        export = project._exports

        def withdraw(*args):
            offered = export(*args)
            self.case.write_text(original.replace("shop, mobile", "mobile"))
            return offered

        with mock.patch.object(project, "_exports", side_effect=withdraw):
            self.review(*self.args, "--confirm", token, ok=False)
        self.assertFalse(repo._load_registry().get(project._LINKS))
        self.case.write_text(original)
        self.approve(*self.args)
        with mock.patch.object(project, "_exports", side_effect=withdraw):
            self.assertFalse(self.cases(self.shop))

    def test_invalid_ambiguous_and_follow_inputs(self):
        self.trust()
        (self.shop / "src").mkdir()
        for args in [("api", "shop", "./shop"), ("api", "shop/src"), ("api", "api"),
                     ("--remove", "mobile", "--trust"), ("api", "shop", "--file", "plan")]:
            self.review(*args, ok=False)
        bad = self.base / "test.json"
        for data in ['{"groups": [], "groups": []}', '{"groups": [], "run": "ls"}',
                     '{"groups": [{"source":"api","recipients":"shop"}]}',
                     '{"groups": [{"source":"api","recipients":["shop"]}], "remove":["shop"]}']:
            bad.write_text(data)
            self.review("--file", str(bad), ok=False)
        repo.trust_repo(self.mobile, follow=True)
        self.review(*self.args, ok=False)
        self.assertFalse(self.cases(self.shop))
