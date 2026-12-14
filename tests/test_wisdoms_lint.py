"""Unit tests for khudilib.wisdoms and khudilib.append (Layer 0/1 pure)."""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from khudilib import append as A  # noqa: E402
from khudilib import wisdoms as W  # noqa: E402

PREAMBLE = (
    "# Wisdoms log (L2, canonical)\n\n"
    "User decisions, corrections, taste, and rules. Append-only. This preamble is allowed.\n\n"
)

ENTRY1 = """### 2026-01-01-example · Example headline
meta: rule · task: building-tools · lanes: all · tags: lint · people: — · status: active
by: builder · source: test · supersedes: —

> "example" — User
**Call:** Do the thing.

**Read:** *Builder's read — interpretation, not the user's words.* Test.
"""

ENTRY2 = """### 2026-01-02-second · Second headline
meta: rule · task: building-tools · lanes: all · tags: lint · people: — · status: active
by: builder · source: test · supersedes: —
> "second" — User
**Call:** Also this.
**Became:** a playbook line
**Read:** *Builder's read — interpretation, not the user's words.* Second.
via: inbox-laptop merged 2026-01-02T12:00+00:00
"""

FREEFORM = """## 2026-01-01-freeform-note
- User (1 Jan 2026): a historical free-form block, not a loose trailing line.
- Agent read: headed ## blocks stay inside a headed block.
"""

MIN_WISDOM = "# WISDOM\n\n1. **Example principle.** (from: 2026-01-01-example)\n"
MIN_PLAY = "# Playbooks\n\n## building-tools\n- Use the lint. (from: 2026-01-01-example)\n"
MIN_INDEX = "# Index\n\n- **building-tools**: 2026-01-01-example\n- **lint**: 2026-01-01-example\n"


def write_brain(d: Path, log: str, *, wisdom: str = MIN_WISDOM, play: str = MIN_PLAY, idx: str = MIN_INDEX) -> None:
    (d / "WISDOM.md").write_text(wisdom, encoding="utf-8")
    (d / "playbooks.md").write_text(play, encoding="utf-8")
    (d / "index.md").write_text(idx, encoding="utf-8")
    (d / "log.md").write_text(log, encoding="utf-8")
    (d / "dreams.md").write_text("# Dreams\n", encoding="utf-8")


class TestWisdomsLint(unittest.TestCase):
    def test_outside_headed_blocks(self) -> None:
        clean = PREAMBLE + ENTRY1 + "\n" + FREEFORM + "\n" + ENTRY2 + "\n"
        self.assertEqual(W.outside_headed_blocks(clean), [])

        trailing = clean + '\n- 2026-12-01 12:28 [agent] User verbatim: "Spam".\n'
        got = W.outside_headed_blocks(trailing)
        self.assertEqual(len(got), 1)
        self.assertIn("line outside a headed ### block:", got[0])
        self.assertIn("Spam", got[0])

        between = PREAMBLE + ENTRY1 + "\n- loose interstitial bullet\n\n" + ENTRY2 + "\n"
        got_between = W.outside_headed_blocks(between)
        self.assertEqual(len(got_between), 1)
        self.assertIn("interstitial", got_between[0])

        no_close = (
            PREAMBLE
            + "### 2026-01-01-open · Open ended\n"
            + "meta: rule · task: building-tools · lanes: all · tags: t · people: — · status: active\n"
            + 'by: builder · source: test · supersedes: —\n> "x" — User\n**Call:** list:\n- item one\n- item two\n'
        )
        self.assertEqual(W.outside_headed_blocks(no_close), [])

    def test_lint_cli_clean_and_dirty(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-lint-") as tmp:
            t = Path(tmp)
            clean = t / "clean"
            clean.mkdir()
            write_brain(clean, PREAMBLE + ENTRY1 + "\n")
            state = t / "clean-state.json"

            r = subprocess.run(
                [str(REPO_ROOT / "khudi"), "lint", "--dir", str(clean), "--state", str(state)],
                capture_output=True,
                text=True,
                timeout=20,
            )
            self.assertEqual(r.returncode, 0, msg=r.stdout + r.stderr)
            self.assertEqual(r.stdout.strip(), "")

            dirty = t / "dirty"
            dirty.mkdir()
            write_brain(dirty, PREAMBLE + ENTRY1 + '\n- loose trailing "Spam"\n')
            dstate = t / "dirty-state.json"
            r2 = subprocess.run(
                [str(REPO_ROOT / "khudi"), "lint", "--dir", str(dirty), "--state", str(dstate)],
                capture_output=True,
                text=True,
                timeout=20,
            )
            self.assertEqual(r2.returncode, 1)
            self.assertIn("WARN khudi: log.md:", r2.stdout)
            self.assertIn("outside a headed ### block", r2.stdout)

    def test_supersedes_and_money_and_baseline(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-sup-") as tmp:
            t = Path(tmp)
            b = t / "brain"
            b.mkdir()
            state = t / "state.json"
            sup_entry = ENTRY1.replace("status: active", "status: superseded")
            v2_entry = """### 2026-01-03-example-v2 · Updated example
meta: rule · task: building-tools · lanes: all · tags: lint · people: — · status: active
by: builder · source: test · supersedes: 2026-01-01-example
> "updated" — User
**Call:** Do the updated thing.
**Read:** *Builder's read — interpretation, not the user's words.* Updated.
"""
            write_brain(
                b,
                PREAMBLE + sup_entry + "\n" + v2_entry,
                wisdom="# WISDOM\n\n1. **Updated.** (from: 2026-01-03-example-v2)\n",
                play="# Playbooks\n\n## building-tools\n- Use updated lint. (from: 2026-01-03-example-v2; overrules: 2026-01-01-example)\n",
                idx="# Index\n\n- **building-tools**: 2026-01-03-example-v2\n",
            )
            warns, _ = W.lint(b, state_path=state)
            self.assertEqual(warns, [])

            # Mutating an earlier line (other than status:) fails baseline check
            txt = (b / "log.md").read_text(encoding="utf-8")
            (b / "log.md").write_text(txt.replace("Do the thing.", "Tampered."), encoding="utf-8")
            warns2, _ = W.lint(b, state_path=state)
            self.assertTrue(any("earlier line changed" in w for w in warns2), msg=warns2)

    def test_money_check_and_leak_check(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-money-") as tmp:
            b = Path(tmp) / "brain"
            b.mkdir()
            price_entry = """### 2026-01-05-spend · Price in body
meta: decision · task: money-purchases · lanes: all · tags: spend · people: — · status: active
by: builder · source: test · supersedes: —
> "We paid $45 for the widget" — User
**Call:** Track widget cost.
**Read:** *Builder's read — interpretation, not the user's words.* Spend logged.
"""
            write_brain(
                b,
                PREAMBLE + price_entry,
                wisdom="# WISDOM\n\n1. **Spend.** (from: 2026-01-05-spend)\n",
                play="# Playbooks\n\n## money-purchases\n- Track spend. (from: 2026-01-05-spend)\n",
                idx="# Index\n\n- **spend**: 2026-01-05-spend\n",
            )
            warns, _ = W.lint(b, read_only=True)
            self.assertTrue(any("dollar amount(s)" in w for w in warns), msg=warns)

            # With money: reason exception, clean
            cap_entry = price_entry.replace("status: active", "status: active · money: cap is the rule")
            (b / "log.md").write_text(PREAMBLE + cap_entry, encoding="utf-8")
            warns_ok, _ = W.lint(b, read_only=True)
            self.assertEqual(warns_ok, [])

            # Leak check catches email addresses
            (b / "log.md").write_text(
                PREAMBLE + cap_entry.replace("test", "user@example.org"),
                encoding="utf-8",
            )
            warns_leak, _ = W.lint(b, read_only=True, leak_check=True)
            self.assertTrue(any("email address found" in w for w in warns_leak), msg=warns_leak)

    def test_append_flock_and_clash(self) -> None:
        with tempfile.TemporaryDirectory(prefix="khudi-app-") as tmp:
            b = Path(tmp) / "brain"
            b.mkdir()
            write_brain(b, PREAMBLE)
            eid, warns, sups = A.append_entry(b, ENTRY1)
            self.assertEqual(eid, "2026-01-01-example")
            self.assertEqual(warns, [])
            self.assertEqual(sups, [])

            # Clash suggests -2
            with self.assertRaises(A.AppendError) as ctx:
                A.append_entry(b, ENTRY1)
            self.assertIn("2026-01-01-example-2", str(ctx.exception))

            # Unlabelled **Read:** is rejected
            bad_read = ENTRY2.replace("*Builder's read — interpretation, not the user's words.*", "Actually:")
            with self.assertRaises(A.AppendError) as ctx2:
                A.append_entry(b, bad_read)
            self.assertIn("must label interpretation", str(ctx2.exception))

    def test_append_privacy_dnc_gates_and_merge_inbox(self) -> None:
        from khudilib.people import dnc_add

        with tempfile.TemporaryDirectory(prefix="khudi-mi-") as tmp:
            b = Path(tmp) / "brain"
            b.mkdir()
            write_brain(b, PREAMBLE)
            dnc_add(b, kind="name", value="Suppressed Person", reason="opt-out")

            # Secret blocked before write
            fake_key = "sk-" + "live1234567890abcdef"
            secret_entry = ENTRY1.replace("Do the thing.", f"Use key {fake_key}.")
            with self.assertRaises(A.AppendError) as ctx_sec:
                A.append_entry(b, secret_entry)
            self.assertIn("privacy/secret gate", str(ctx_sec.exception))

            # DNC name blocked before write
            dnc_entry = ENTRY1.replace("Do the thing.", "Call Suppressed Person tomorrow.")
            with self.assertRaises(A.AppendError) as ctx_dnc:
                A.append_entry(b, dnc_entry)
            self.assertIn("do-not-contact", str(ctx_dnc.exception))

            # check_leaks also detects DNC matches in brain files
            (b / "log.md").write_text(PREAMBLE + "\nSuppressed Person note\n", encoding="utf-8")
            leaks = W.check_leaks(b)
            self.assertTrue(any("do-not-contact" in w for w in leaks), msg=leaks)

            # Reset clean log.md and test merge_inboxes (--check + live + idempotency + skip bad)
            (b / "log.md").write_text(PREAMBLE, encoding="utf-8")
            inbox = b / "inbox-laptop.md"
            inbox.write_text(
                "# Inbox laptop\n\n"
                + ENTRY1
                + "\n"
                + dnc_entry.replace("2026-01-01-example", "2026-01-04-dnc-bad")
                + "\n",
                encoding="utf-8",
            )
            chk = A.merge_inboxes(b, check_only=True)
            self.assertEqual(chk["would_merge"], 1)
            self.assertEqual(chk["skipped"], 1)
            self.assertEqual(chk["errors"], 0)
            self.assertNotIn("2026-01-01-example", (b / "log.md").read_text(encoding="utf-8"))

            live = A.merge_inboxes(b, check_only=False)
            self.assertEqual(live["merged"], 1)
            self.assertEqual(live["skipped"], 1)
            self.assertEqual(live["errors"], 0)
            log_txt = (b / "log.md").read_text(encoding="utf-8")
            self.assertIn("2026-01-01-example", log_txt)
            self.assertIn("via: inbox-laptop merged ", log_txt)
            # Skipped DNC entry remains in inbox, merged entry cleared
            rem = inbox.read_text(encoding="utf-8")
            self.assertNotIn("2026-01-01-example", rem)
            self.assertIn("2026-01-04-dnc-bad", rem)


if __name__ == "__main__":
    unittest.main()
