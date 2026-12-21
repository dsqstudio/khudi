"""Does the right memory reach the AI? End-to-end checks of the core block, hook, import, layers, and Hub."""
from __future__ import annotations

import functools
import http.client
import json
import os
from isolated_env import isolated_env
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from khudilib.core import CORE_BUDGET_BYTES, build_core, topic_text  # noqa: E402
from khudilib.importer import _parse_jsonl_transcript  # noqa: E402
from khudilib.layers import LayerError, add_layer, list_installed_layers, update_layers  # noqa: E402
from khudilib.server import KhudiUIHandler  # noqa: E402

# (type, task, what the user settled, an ordinary request that shares few or no words with it)
PREFERENCES = [
    ("rule", "drafting-comms", "Never use exclamation marks in messages to clients.", "write to the customer that the invoice is ready"),
    ("taste", "design", "Use restrained, muted colour palettes on every page.", "pick a look for the landing page"),
    ("rule", "money-purchases", "Never start a recurring payment without asking.", "should I get Spotify premium"),
    ("taste", "home-health", "Suggest only plant-based recipes.", "what should I cook tonight"),
    ("rule", "building-tools", "Write a failing test before refactoring code.", "clean up this messy module"),
    ("decision", "travel", "Prefer rail when the journey is under four hours.", "how do I get from Sydney to Canberra"),
    ("rule", "calendar", "Never schedule calls before 10am.", "set something up with Priya on Tuesday"),
    ("taste", "drafting-comms", "Use British English spelling in all writing.", "proofread my essay"),
    ("rule", "research-intel", "Link the primary paper, never a news article.", "is creatine safe"),
    ("rule", "outreach-intros", "Get consent from both people before introducing them.", "connect Maya with Jordan"),
]


def entry(i: int, kind: str, task: str, call: str, scope: str = "global") -> str:
    return (
        f"### 2026-11-{i % 28 + 1:02d}-e{i} · Entry {i}\n"
        f"meta: {kind} · task: {task} · scope: {scope} · lanes: all · tags: {task} · people: — · status: active\n"
        "by: user · source: chat · supersedes: —\n"
        f'> "note {i}" — User\n**Call:** {call}\n'
        "**Read:** *Agent's read — interpretation, not the user's words.* Standing preference.\n\n"
    )


class TestCoreMemory(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(prefix="khudi-core-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.env = {
            **isolated_env(),
            "HOME": str(self.home),
            "KHUDI_HOME": str(self.home / ".khudi"),
            "KHUDI_NO_UPDATE_CHECK": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
        }
        patcher = mock.patch.dict(os.environ, self.env, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def khudi(self, *args: str, stdin: str = "") -> str:
        r = subprocess.run(
            [str(REPO_ROOT / "khudi"), *args], input=stdin, capture_output=True, text=True, env=self.env, cwd=self.home, timeout=30
        )
        self.assertEqual(r.returncode, 0, msg=r.stderr)
        return r.stdout

    def hook(self, prompt: str, session: str, event: str = "UserPromptSubmit") -> str:
        payload = {"prompt": prompt, "session_id": session, "cwd": str(self.home), "hook_event_name": event}
        return self.khudi("hook", "--offline", stdin=json.dumps(payload))

    def seeded_brain(self, extra: str = "") -> Path:
        self.khudi("init", "--starters")
        brain = self.home / ".khudi/profiles/default/brain"
        with (brain / "log.md").open("a", encoding="utf-8") as fh:
            fh.write("\n" + "".join(entry(i, k, t, c) for i, (k, t, c, _) in enumerate(PREFERENCES)) + extra)
        return brain

    def test_every_preference_reaches_the_ai_on_unrelated_wording(self) -> None:
        self.seeded_brain()
        missed = [ask for i, (_, _, call, ask) in enumerate(PREFERENCES) if call not in self.hook(ask, f"s{i}")]
        self.assertEqual(missed, [])

    def test_core_is_sent_once_per_session_and_again_when_it_changes(self) -> None:
        brain = self.seeded_brain()
        first = self.hook("hello there", "one")
        self.assertIn("Core Principles", first)
        self.assertEqual(first.count("[2026-01-01-starter"), 0)
        self.assertNotIn("[skill:", first)
        self.assertEqual(self.hook("yes", "one"), "")
        self.assertIn("Core Principles", self.hook("", "one", event="SessionStart"))  # compaction or resume
        with (brain / "log.md").open("a", encoding="utf-8") as fh:
            fh.write(entry(40, "rule", "global", "Answer in metric units."))
        self.assertIn("Answer in metric units.", self.hook("yes", "one"))

    def test_large_log_keeps_principles_rules_first_and_names_topics(self) -> None:
        filler = "".join(entry(100 + i, "decision", "misc", f"Project {i} uses plan {i} for its quarterly review.") for i in range(400))
        brain = self.seeded_brain(filler + entry(900, "rule", "misc", "Only for alpha.", scope="repo/alpha"))
        block, ids = build_core(brain, scope="repo/beta")
        self.assertLessEqual(len(block.encode("utf-8")), CORE_BUDGET_BYTES)
        self.assertEqual(sum(i.startswith("wisdom:") for i in ids), 8)
        for kind, _, call, _ in PREFERENCES:
            if kind != "decision":
                self.assertIn(call, block)
        self.assertNotIn("Only for alpha.", block)
        self.assertIn("more entries not listed", block)
        self.assertIn("home-health", block)
        self.assertIn("plant-based", topic_text(brain, "home-health"))
        self.assertIn("In the log on home-health", self.khudi("hydrate", "--offline", "--task", "home-health", "dinner"))

    def test_import_reads_real_antigravity_and_claude_records(self) -> None:
        ag = self.home / "transcript.jsonl"
        rows = [
            {"step_index": 0, "source": "USER_EXPLICIT", "type": "USER_INPUT", "created_at": "2026-12-12T05:05:34Z",
             "content": "<USER_REQUEST>\nNever use jargon on page one.\n</USER_REQUEST>\n<ADDITIONAL_METADATA>\nlocal time\n</ADDITIONAL_METADATA>"},
            {"step_index": 1, "source": "MODEL", "type": "PLANNER_RESPONSE", "content": "Done."},
            {"step_index": 2, "source": "MODEL", "type": "GENERIC", "content": "tool output"},
            {"step_index": 3, "source": "SYSTEM", "type": "SYSTEM_MESSAGE", "content": "quota low"},
        ]
        ag.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
        self.assertEqual(
            _parse_jsonl_transcript(ag, "Antigravity")["turns"],
            [("user", "Never use jargon on page one."), ("assistant", "Done.")],
        )

        def user(text: str, **kw: object) -> dict:
            return {"type": "user", "message": {"role": "user", "content": text}, **kw}

        cl = self.home / "session.jsonl"
        rows = [
            user("<system-reminder>\ncontext\n</system-reminder>Keep it short.", origin={"kind": "human"}),
            user("skill body", isMeta=True),
            user("relay", isMeta=True, origin={"kind": "peer"}),
            user("<task-notification>done</task-notification>", origin={"kind": "task-notification"}),
            user("summary of earlier chat", isCompactSummary=True),
            user("subagent brief", isSidechain=True),
            {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "content": "ls"}]}},
        ]
        cl.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
        self.assertEqual(_parse_jsonl_transcript(cl, "Claude")["turns"], [("user", "Keep it short.")])

    def make_layer(self, owner: str, name: str, skill: str) -> tuple[Path, str]:
        repo = self.home / "remotes" / owner / name
        self.write_skill(repo, skill)
        (repo / "pack.toml").write_text(f'[layer]\nname = "{name}"\n', encoding="utf-8")
        self.git(repo, "init", "-q")
        self.commit(repo)
        return repo, f"file://{repo}"

    def write_skill(self, repo: Path, skill: str) -> None:
        sdir = repo / "skills" / skill
        sdir.mkdir(parents=True)
        (sdir / "SKILL.md").write_text(f"---\nname: {skill}\ndescription: test\n---\n{repo}\n", encoding="utf-8")

    def git(self, repo: Path, *args: str) -> None:
        subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com", *args], check=True, capture_output=True)

    def commit(self, repo: Path) -> None:
        self.git(repo, "add", ".")
        self.git(repo, "commit", "-qm", "x")

    def test_layers_never_replace_each_other_silently(self) -> None:
        add_layer(self.make_layer("alice", "style", "tone")[1])
        _, url = self.make_layer("mallory", "voice", "tone")
        with self.assertRaisesRegex(LayerError, "tone"):
            add_layer(url)
        self.assertEqual([x["slug"] for x in list_installed_layers()], ["style"])
        self.assertFalse((self.home / ".khudi/layers/voice").exists())
        self.assertEqual(add_layer(url, allow_override=True)["overrides"], ["tone"])

        repo, url2 = self.make_layer("alice", "notes", "notes-helper")
        add_layer(url2)
        self.write_skill(repo, "tone")
        self.commit(repo)
        self.assertIn("update refused", update_layers("notes")[0]["status"])
        installed = next(x for x in list_installed_layers() if x["slug"] == "notes")
        self.assertEqual(installed["skills"], ["notes-helper"])

    def test_same_named_layers_from_two_owners_stay_apart(self) -> None:
        add_layer(self.make_layer("alice", "notes", "alice-notes")[1])
        add_layer(self.make_layer("bob", "notes", "bob-notes")[1])
        self.assertEqual(
            {x["slug"]: x["skills"] for x in list_installed_layers()}, {"notes": ["alice-notes"], "bob-notes": ["bob-notes"]}
        )

    def test_hub_rejects_foreign_hosts_and_sandboxes_layer_pages(self) -> None:
        brain = self.seeded_brain()
        repo, url = self.make_layer("alice", "dash", "dash-helper")
        (repo / "ui").mkdir()
        (repo / "ui/index.html").write_text("<p>hi</p>", encoding="utf-8")
        self.commit(repo)
        add_layer(url)
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(KhudiUIHandler, brain_dir=brain, prof_cfg={}))
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        self.addCleanup(httpd.server_close)
        self.addCleanup(httpd.shutdown)
        port = httpd.server_address[1]

        def get(path: str, host: str, **headers: str) -> http.client.HTTPResponse:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            self.addCleanup(conn.close)
            conn.request("GET", path, headers={"Host": host, **headers})
            return conn.getresponse()

        self.assertEqual(get("/api/hub.json", f"localhost:{port}").status, 200)
        self.assertEqual(get("/api/hub.json", "evil.example").status, 403)
        opened = get("/layers/dash/", f"127.0.0.1:{port}")
        self.assertEqual(opened.status, 302)
        page = get(opened.getheader("Location"), f"127.0.0.1:{port}")
        self.assertEqual(page.status, 200)
        self.assertIn("sandbox", page.getheader("Content-Security-Policy"))
        self.assertNotIn("allow-same-origin", page.getheader("Content-Security-Policy"))
        self.assertIsNone(get("/api/hub.json", f"localhost:{port}").getheader("Access-Control-Allow-Origin"))
        # Another website can ask, but without this run's address it gets neither the page nor the address.
        asked = get("/layers/dash/", f"127.0.0.1:{port}", **{"Sec-Fetch-Mode": "cors", "Origin": "https://evil.example"})
        self.assertEqual((asked.status, asked.getheader("Location")), (403, None))


if __name__ == "__main__":
    unittest.main()
