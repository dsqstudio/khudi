"""Exercise linked, reviewed cases through the same entry points as an agent."""
import json
import os
from unittest import mock

from test_repo_mode import _make_git_repo, _run_cli
from test_v07_setup_layers_migration import Isolated

from khudilib.config import resolve_paths
from khudilib.mcp import McpSessionState, handle_request, handle_tool_call
from khudilib.repo import RECALL_TOTAL_BUDGET_BYTES, check_repo_entry_text


QUERY = "repair pagination in events/feed"
CALL = "Preserve the cursor between requests."
CONTEXT = "The live feed changes during a scroll."
LIMIT = "Only for live lists."
EXCEPTION = "Frozen exports may use offsets."


class ProjectDelivery(Isolated):
    def setUp(self):
        super().setUp()
        self.env.pop("CODEX_THREAD_ID", None)
        self.source = _make_git_repo(self.home / "source", real=True)
        self.web = _make_git_repo(self.home / "web", real=True)
        self.cli(self.home, "init", "--no-hooks")
        for repo in (self.web, self.source):
            self.cli(repo, "repo", "init")
        self.cli(self.source, "remember", "--repo", "Private scratchpad text", "--call", CALL,
                 "--topic", "pagination", "--surface", "events/feed", "--source", "PR #412",
                 "--context", CONTEXT, "--limits", LIMIT, "--counterexample", EXCEPTION,
                 "--share-with", "mobile", "--share-with", "web")
        self.case = next((self.source / ".khudi/cases").glob("*.md"))
        self.cli(self.source, "remember", "--repo", QUERY, "--call", "Source-only pagination rule.",
                 "--topic", "pagination", "--source", "PR #413")
        for repo in (self.web, self.source):
            self.cli(repo, "repo", "trust")

    def cli(self, cwd, *args, stdin=""):
        rc, out, err = _run_cli(list(args), env=self.env, cwd=cwd, stdin_text=stdin)
        self.assertEqual(rc, 0, msg=out + err)
        return out

    def link(self):
        args = ("project", "link", "../source")
        preview = json.loads(self.cli(self.web, *args, "--json"))
        self.cli(self.web, *args, "--confirm", preview["token"])

    def lookup(self, *args, query=QUERY):
        return self.cli(self.web, "hydrate", "--offline", "--no-nudges", "--no-core", query, *args)

    def test_lookup_keeps_evidence_and_exceptions_together(self):
        self.assertNotIn(CALL, self.lookup())
        self.link()
        result = self.lookup()
        for expected in (CALL, CONTEXT, LIMIT, EXCEPTION, "PR #412", self.case.stem):
            self.assertIn(expected, result)
        self.assertIn("project", result.lower())
        self.assertLessEqual(len(result.encode()), RECALL_TOTAL_BUDGET_BYTES)
        raw = self.lookup("--json")
        hits = [h for h in json.loads(raw) if h["origin"] == "project"]
        self.assertEqual(len(hits), 1)
        self.assertIn(CALL, hits[0]["body"])
        for private in ("Private scratchpad text", "Source-only", str(self.source)):
            self.assertNotIn(private, result + raw)
        self.assertNotIn(CALL, self.lookup("--scope", "global"))
        self.assertNotIn(CALL, self.lookup(query="choose a colour for the toolbar"))
        self.assertNotIn(CALL, self.lookup(query="list changes during a database upgrade"))
        self.assertNotIn(CALL, self.lookup(query="a gap between requests for invoices"))
        self.assertIn(CALL, self.lookup(query="inspect events/feed"))
        self.assertIn(CALL, self.lookup(query="inspect pagination"))
        self.assertFalse(list((self.web / ".khudi/cases").glob("*.md")))
        self.cli(self.web, "project", "unlink")
        self.assertNotIn(CALL, self.lookup() + self.lookup("--json"))

    def test_hook_uses_the_prompt_once_and_rechecks_the_revision(self):
        self.link()

        def hook(prompt="", session="first"):
            data = {"hook_event_name": "UserPromptSubmit" if prompt else "SessionStart",
                    "session_id": session, "cwd": str(self.web), "prompt": prompt}
            return self.cli(self.home, "hook", "--offline", stdin=json.dumps(data))

        self.assertNotIn(CALL, hook())
        self.assertIn(CALL, hook(QUERY))
        self.assertNotIn(CALL, hook(QUERY))
        self.assertIn(CALL, hook(QUERY, "second"))
        revised = "Use an unreviewed replacement."
        self.case.write_text(self.case.read_text(encoding="utf-8").replace(CALL, revised), encoding="utf-8")
        result = hook(QUERY, "third") + self.lookup("--json")
        self.assertNotIn(CALL, result)
        self.assertNotIn(revised, result)

    def test_mcp_requires_both_roots_and_an_unambiguous_member(self):
        self.link()
        _, brain, db, config = resolve_paths()

        def lookup(roots, **args):
            result, error = handle_tool_call(
                "khudi_hydrate", {"query": QUERY, **args}, brain_dir=brain, db_path=db,
                prof_cfg=config, workspace_roots=roots, roots_required=True,
            )
            self.assertFalse(error, result)
            return result

        both = [self.web, self.source]
        self.assertNotIn(CALL, lookup(both))
        selected = lookup(both, cwd=str(self.web))
        self.assertIn(CALL, selected)
        self.assertNotIn("Source-only", selected)
        self.assertNotIn(CALL, lookup([self.web], cwd=str(self.web)))
        self.assertNotIn(CALL, lookup([]))

    def test_local_surface_works_without_project_access(self):
        local = "Preserve line endings in the archive."
        self.cli(self.web, "remember", "--repo", local, "--surface", "export/manifest", "--source", "PR #22")
        self.cli(self.web, "repo", "trust")
        self.assertIn(local, self.lookup(query="update export/manifest"))
        self.assertNotIn(CALL, self.lookup())

    def test_mcp_roots_refresh_suspends_access_and_rejects_outside_defaults(self):
        self.link()
        _, brain, db, config = resolve_paths()
        state = McpSessionState(supports_roots=True, roots=[self.web, self.source], default_cwd=self.home)

        def request(**req):
            return handle_request(req, brain_dir=brain, db_path=db, prof_cfg=config, session_state=state)

        def lookup(**args):
            result = request(method="tools/call", id=12, params={"name": "khudi_hydrate",
                             "arguments": {"query": QUERY, **args}})
            return result["result"]["content"][0]["text"]

        self.assertIn(CALL, lookup(cwd=str(self.web)))
        for reply in ({}, {"roots": []}, {"roots": [{"uri": self.web.as_uri()}]}):
            refresh = request(method="notifications/roots/list_changed")
            self.assertNotIn(CALL, lookup(cwd=str(self.web)))
            request(id=refresh["id"], result=reply)
            self.assertNotIn(CALL, lookup(cwd=str(self.web)))
            state.default_cwd = self.source
            self.assertNotIn("Source-only", lookup())
            state.default_cwd = None
            with mock.patch.dict(os.environ, KHUDI_REPO=str(self.source)):
                self.assertNotIn("Source-only", lookup())
            refresh = request(method="notifications/roots/list_changed")
            request(id=refresh["id"], result={"roots": [{"uri": self.home.as_uri()}]})
            self.assertIn(CALL, lookup(cwd=str(self.web)))

    def test_ambiguous_shared_markdown_is_rejected(self):
        original = self.case.read_text()
        audience = "**Share with:** mobile, web"
        self.assertIn(audience, original)
        for changed in (original.replace(audience, '  > "Private quote" — User\n' + audience),
                        original.replace(audience, "```md\n" + audience + "\n```"),
                        original.replace("**Limits:**", " **Limits:**"),
                        original.replace("**Limits:**", "**limits:**"),
                        original + "**Limits:** Another exception.\n",
                        original + "**Call:** Another call.\n"):
            with self.subTest(entry=changed):
                self.assertTrue(check_repo_entry_text(changed)[1])

    def test_mcp_never_relabels_a_private_quote_and_discloses_raw_audiences(self):
        _, brain, db, config = resolve_paths()

        def invoke(name, **args):
            return handle_tool_call(name, {"repo_path": str(self.source), **args}, brain_dir=brain,
                                    db_path=db, prof_cfg=config, workspace_roots=[self.source], roots_required=True)

        before = sorted(self.case.parent.glob("*.md"))
        for audience in ([], ["web"]):
            result, error = invoke("khudi_append", quote="My private scratchpad phrase", share_with=audience,
                                   source="PR #17", user_confirmed=True)
            self.assertTrue(error, result)
            self.assertNotIn("scratchpad", result)
        entry = self.case.read_text().replace(self.case.stem, self.case.stem + "-replacement")
        replacement = entry.replace("supersedes: —", "supersedes: " + self.case.stem)
        for preview, error in (invoke("khudi_append", entry=entry),
                               invoke("khudi_supersede", target_id=self.case.stem, replacement_entry=replacement)):
            self.assertFalse(error, preview)
            self.assertIn("mobile, web", preview)
        self.assertEqual(sorted(self.case.parent.glob("*.md")), before)

    def test_skip_tied_cases_and_oversize_examples(self):
        self.cli(self.source, "remember", "--repo", "Second rule.", "--topic", "pagination",
                 "--surface", "events/feed", "--source", "PR #414", "--share-with", "web")
        self.cli(self.source, "repo", "trust")
        self.link()
        self.assertNotIn("Project example", self.lookup())
        self.case.write_text(self.case.read_text().replace(LIMIT, "A longer exception. " * 120))
        self.cli(self.source, "repo", "trust")
        self.link()
        self.assertNotIn("Project example", self.lookup(query="preserve the cursor in events/feed"))
