"""Safe git-based update checker & applier for Khudi Shared skills/code (never touches Private brain/)."""
from __future__ import annotations

import json
import re
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

from . import __version__
from .config import REPO_ROOT


PACKAGE_UPGRADE = (
    "For uv tools run `uv tool upgrade khudi && khudi sync`. "
    "For pip run `python -m pip install --upgrade khudi && khudi sync` in the original environment."
)


def upgrade_hint(info: dict) -> str:
    return PACKAGE_UPGRADE if info.get("upstream") == "PyPI" else "Run `khudi update --apply`."


def _ver_tuple(ver: str) -> tuple[int, ...]:
    nums = [int(x) for x in re.findall(r"\d+", ver)]
    return tuple(nums[:3]) if nums else (0,)


def _check_pypi_update(timeout: int = 3) -> dict:
    try:
        req = urllib.request.Request(
            "https://pypi.org/pypi/khudi/json",
            headers={"User-Agent": f"khudi/{__version__} (+https://dsq.studio)"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        latest = str((data.get("info") or {}).get("version") or "").strip()
        if not latest:
            return {"status": "offline", "behind": 0, "commits": [], "detail": "PyPI metadata unavailable"}
        if _ver_tuple(latest) > _ver_tuple(__version__):
            return {
                "status": "update-available",
                "behind": 1,
                "commits": [f"khudi {latest} on PyPI (installed: {__version__})"],
                "upstream": "PyPI",
                "detail": f"khudi {latest} available on PyPI (installed: {__version__})",
            }
        return {"status": "up-to-date", "behind": 0, "commits": [], "upstream": "PyPI", "detail": f"up to date ({__version__})"}
    except (OSError, ValueError, urllib.error.URLError) as e:
        return {"status": "offline", "behind": 0, "commits": [], "detail": f"PyPI check skipped ({e})"}


def _git(args: list[str], cwd: Path, *, timeout: int = 5) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(cwd), *args],
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def _upstream_ref(repo: Path) -> str | None:
    r = _git(["rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"], repo)
    if r.returncode == 0 and r.stdout.strip():
        return r.stdout.strip()
    for cand in ("origin/main", "origin/master"):
        c = _git(["rev-parse", "--verify", "--quiet", cand], repo)
        if c.returncode == 0:
            return cand
    return None


def check_update(repo_root: Path | None = None, *, fetch: bool = True, timeout: int = 5) -> dict:
    """Check whether upstream has newer Layer 1 commits. Safe offline; never modifies files."""
    repo = (repo_root or REPO_ROOT).resolve()
    # A package inside a project's .venv must never fetch that project's origin.
    if not (repo / ".git").exists():
        return _check_pypi_update(timeout=timeout) if fetch else {"status": "not-git", "behind": 0, "commits": [], "detail": "package install"}
    try:
        inside = _git(["rev-parse", "--is-inside-work-tree"], repo, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return _check_pypi_update(timeout=timeout) if fetch else {"status": "not-git", "behind": 0, "commits": [], "detail": "git unavailable"}
    if inside.returncode != 0 or inside.stdout.strip() != "true":
        return _check_pypi_update(timeout=timeout) if fetch else {"status": "not-git", "behind": 0, "commits": [], "detail": "not a git checkout"}

    has_origin = _git(["remote", "get-url", "origin"], repo, timeout=timeout)
    if has_origin.returncode != 0:
        return {"status": "not-git", "behind": 0, "commits": [], "detail": "no origin remote configured"}

    if fetch:
        try:
            fr = _git(["fetch", "--quiet", "origin"], repo, timeout=timeout)
            if fr.returncode != 0:
                return {
                    "status": "offline",
                    "behind": 0,
                    "commits": [],
                    "detail": (fr.stderr or fr.stdout or "could not reach origin").strip().splitlines()[0],
                }
        except subprocess.TimeoutExpired:
            return {"status": "offline", "behind": 0, "commits": [], "detail": "origin check timed out (offline)"}

    upstream = _upstream_ref(repo)
    if not upstream:
        return {"status": "not-git", "behind": 0, "commits": [], "detail": "no upstream branch found"}

    log = _git(["rev-list", "--oneline", f"HEAD..{upstream}"], repo, timeout=timeout)
    if log.returncode != 0:
        return {"status": "offline", "behind": 0, "commits": [], "detail": "could not compare with upstream"}
    commits = [l.strip() for l in log.stdout.splitlines() if l.strip()]
    if commits:
        return {
            "status": "update-available",
            "behind": len(commits),
            "commits": commits[:10],
            "upstream": upstream,
            "detail": f"{len(commits)} new commit(s) available on {upstream}",
        }
    return {"status": "up-to-date", "behind": 0, "commits": [], "upstream": upstream, "detail": "up to date"}


def apply_update(repo_root: Path | None = None, *, timeout: int = 15) -> tuple[int, str]:
    """Fast-forward Shared repo files cleanly. Refuses on dirty worktree; never touches brain/."""
    repo = (repo_root or REPO_ROOT).resolve()
    if not (repo / ".git").exists():
        return 0, "Package version unchanged. Syncing installed skills only. " + PACKAGE_UPGRADE
    dirty = _git(["status", "--porcelain"], repo, timeout=timeout)
    if dirty.returncode != 0:
        return 1, "error: could not check git working tree"
    if dirty.stdout.strip():
        return 1, "refused: local changes exist in khudi repo; commit or stash them before updating"

    upstream = _upstream_ref(repo)
    if not upstream:
        return 1, "error: no upstream branch configured"
    remote, _, branch = upstream.partition("/")
    pull = _git(["pull", "--ff-only", remote, branch or "main"], repo, timeout=timeout)
    if pull.returncode != 0:
        return 1, f"error: git pull --ff-only failed: {(pull.stderr or pull.stdout).strip()}"
    return 0, (pull.stdout.strip() or f"updated cleanly from {upstream}")
