"""Layer 0/1 leak guard: scans repo files for unexpected emails, secrets, tailnet hosts, or local paths."""
from __future__ import annotations

import os
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@(?!example\.(?:com|org|net)\b)[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
SECRET_RE = re.compile(
    r"\b(?:sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{30,})\b"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----"
)
TAILNET_RE = re.compile(r"\b[a-z0-9-]+\.ts\.net\b", re.I)
LOCAL_HOME_RE = re.compile(r"(?:/home/(?!user\b)[a-zA-Z0-9._-]+/|/Users/(?!user\b)[a-zA-Z0-9._-]+/)")

SKIP_DIRS = {".git", "__pycache__", "book-out", ".ruff_cache", "build", "dist"}
SKIP_SUFFIXES = {".woff2", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".mp4", ".ico", ".sqlite", ".pyc"}


def _load_local_denylist() -> re.Pattern[str] | None:
    """Load optional host-local forbidden terms from KHUDI_LEAK_DENYLIST or ~/.khudi/leak-denylist.txt."""
    env_path = os.environ.get("KHUDI_LEAK_DENYLIST")
    denylist_path = Path(env_path).expanduser() if env_path else Path.home() / ".khudi" / "leak-denylist.txt"
    if not denylist_path.is_file():
        return None
    terms = [
        line.strip()
        for line in denylist_path.read_text(encoding="utf-8", errors="replace").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    if not terms:
        return None
    return re.compile(r"(?<![a-z0-9])(" + "|".join(re.escape(t) for t in terms) + r")(?![a-z0-9])", re.I)


class TestLeakGuard(unittest.TestCase):
    def test_repo_has_zero_personal_or_private_leaks(self) -> None:
        denylist_rx = _load_local_denylist()
        violations: list[str] = []

        for path in sorted(REPO_ROOT.rglob("*")):
            if not path.is_file():
                continue
            if any(part in SKIP_DIRS for part in path.parts):
                continue
            if path.suffix.lower() in SKIP_SUFFIXES:
                continue
            rel = path.relative_to(REPO_ROOT).as_posix()
            txt = path.read_text(encoding="utf-8", errors="replace")

            for i, line in enumerate(txt.splitlines(), 1):
                if denylist_rx is not None:
                    if m := denylist_rx.search(line):
                        if rel == "LICENSE" and "license " in line.lower():
                            continue
                        violations.append(f"{rel}:{i}: forbidden identifier '{m.group(0)}'")
                if path.name != "test_cli_init.py":
                    if em := EMAIL_RE.search(line):
                        if not rel.startswith("khudilib/ui/theme/fonts/"):
                            violations.append(f"{rel}:{i}: unexpected email '{em.group(0)}'")
                if path.name not in ("test_cli_init.py", "test_leak_guard.py", "wisdoms.py"):
                    if sec := SECRET_RE.search(line):
                        violations.append(f"{rel}:{i}: possible secret '{sec.group(0)[:12]}...'")
                if path.name != "test_leak_guard.py":
                    if tn := TAILNET_RE.search(line):
                        violations.append(f"{rel}:{i}: unexpected tailnet host '{tn.group(0)}'")
                    if lh := LOCAL_HOME_RE.search(line):
                        violations.append(f"{rel}:{i}: hardcoded local home path '{lh.group(0)}'")

        self.assertEqual(violations, [], msg="Leak guard violations:\n" + "\n".join(violations))


if __name__ == "__main__":
    unittest.main()
