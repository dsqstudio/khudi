"""Explicit project lookups through CLI and MCP, using disposable nested repositories."""
import json
from unittest import mock

from test_repo_mode import _make_git_repo, _run_cli
from test_v07_setup_layers_migration import Isolated

from khudilib import project, repo
from khudilib.config import resolve_paths
from khudilib.mcp import handle_tool_call


FEED = "Keep the pagination cursor."
PRICE = "Prices are in cents."
QUERY = "order/total and events/feed"


class ProjectLookup(Isolated):
    def setUp(self):
        super().setUp()
        self.env.pop("CODEX_THREAD_ID", None)
        self.source = _make_git_repo(self.home / "private-contracts", real=True)
        self.web = _make_git_repo(self.source / "web", real=True)
        self.child = self.web / "src"
        self.child.mkdir()
        self.cli("init", "--no-hooks")
        for checkout in (self.source, self.web):
            repo.init_repo(checkout)
        self.feed = self.add("events/feed", FEED)
        self.add("order/total", PRICE, limits="Excludes tax.", counterexample="Refunds are separate.")
        repo.trust_repo(self.web)

    def add(self, surface, call, **kwargs):
        return repo.remember_repo(self.source, "", call, surface=surface, source="PR #71",
                                  share_with=["web"], **kwargs)[1]

    def cli(self, *args, stdin=""):
        rc, out, err = _run_cli(list(args), cwd=self.child, env=self.env, stdin_text=stdin)
        self.assertEqual(rc, 0, out + err)
        return out

    def link(self):
        repo.trust_repo(self.source)
        args = ("project", "link", str(self.source))
        token = json.loads(self.cli(*args, "--json"))["token"]
        self.cli(*args, "--confirm", token)

    def lookup(self, *args, query=QUERY):
        result = self.cli("hydrate", "--offline", "--no-core", "--no-nudges", query, *args)
        if "--json" in args:
            return "\n".join(h["body"] for h in json.loads(result) if h["origin"] == "project")
        return result

    def mcp(self, roots, query=QUERY, **kwargs):
        _, brain, db, config = resolve_paths()
        result, error = handle_tool_call("khudi_hydrate", {"query": query, **kwargs},
                                         brain_dir=brain, db_path=db, prof_cfg=config,
                                         workspace_roots=roots, roots_required=True)
        self.assertFalse(error, result)
        return result

    def test_named_interfaces_return_complete_examples_in_request_order(self):
        self.add("feed", "This is a different interface.")
        self.link()
        for result in (self.lookup(), self.mcp([self.source], cwd=str(self.child)),
                       self.lookup("--json", "--limit", "20")):
            self.assertLess(result.index(PRICE), result.index(FEED))
            self.assertIn("Excludes tax.", result)
            self.assertIn("Refunds are separate.", result)
            self.assertIn("PR #71", result)
            self.assertNotIn("different interface", result)
        self.assertNotIn(FEED, self.lookup("--exclude-ids", self.feed.stem))
        self.assertIn(PRICE, self.lookup("--limit", "1"))
        self.assertNotIn(FEED, self.lookup("--limit", "1"))
        self.assertEqual(self.lookup(query="EVENTS/FEED and /events/feed").count(FEED), 1)
        self.assertNotIn("Project example", self.lookup(query="toolbar colour"))

    def test_ties_are_local_to_each_interface_and_hooks_stay_quiet(self):
        self.add("Events/Feed", "Return only opaque tokens.")
        self.link()
        result = self.lookup()
        self.assertIn("matched equally", result)
        self.assertIn(PRICE, result)
        self.assertNotIn(FEED, result)
        self.assertNotIn("opaque tokens", result)
        self.assertIn(FEED, self.lookup(query="events/feed cursor"))
        data = dict(hook_event_name="UserPromptSubmit", session_id="test", cwd=str(self.child), prompt=QUERY)
        hook = self.cli("hook", "--offline", stdin=json.dumps(data))
        self.assertNotIn("matched equally", hook)
        self.assertNotIn("Project example", hook)

    def test_never_cut_a_qualification_to_fit_another_example(self):
        self.add("archive/date", "Use calendar days.", limits="Décembre " * 180)
        self.link()
        for args in ((), ("--json", "--limit", "20")):
            result = self.lookup(*args, query="archive/date and " + QUERY)
            self.assertNotIn("Use calendar days.", result)
            self.assertIn(FEED, result)
            self.assertIn(PRICE, result)
            if not args:
                self.assertLessEqual(len(result.encode()), repo.RECALL_TOTAL_BUDGET_BYTES)

    def test_report_only_local_access_state_without_opening_or_naming_the_source(self):
        args = dict(cwd=str(self.child), session_id="scope")
        note = "Open both repositories"
        self.assertNotIn(note, self.mcp([self.web], **args))
        self.link()
        with mock.patch.object(project, "_exports", side_effect=AssertionError("read source cases")):
            blocked = self.mcp([self.web], **args)
        self.assertIn(note, blocked)
        for secret in (self.source.name, self.feed.stem, FEED, PRICE, "PR #71"):
            self.assertNotIn(secret, blocked)
        self.assertNotIn(note, self.mcp([self.web], **args))
        self.assertIn(FEED, self.mcp([self.source], **args))
        self.assertIn(note, self.mcp([self.web], **args))
        self.assertNotIn(note, self.mcp([self.source], query="choose a font", **args))
        self.cli("project", "unlink")
        self.assertNotIn(note, self.mcp([self.web], cwd=str(self.child)))

    def test_ambiguous_folder_needs_cwd_and_replacement_never_inherits_hint(self):
        self.link()
        result = self.mcp([self.web, self.source])
        self.assertIn("Pass `cwd`", result)
        self.assertNotIn(FEED, result)
        self.assertIn(PRICE, self.mcp([self.web, self.source], cwd=str(self.child)))
        self.web.rename(self.home / "old")
        repo.init_repo(_make_git_repo(self.web, real=True))
        repo.trust_repo(self.web)
        self.assertNotIn("Open both repositories", self.mcp([self.web], cwd=str(self.web)))
