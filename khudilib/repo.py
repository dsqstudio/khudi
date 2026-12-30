"""Per-repo shared case law (.khudi/): fail-closed trust, isolated FTS5 index, safe share, and CI lint."""
from __future__ import annotations

import datetime
import fcntl
import hashlib
import json
import os
import re
import secrets
import sqlite3
import stat
import subprocess
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path

from . import wisdoms as W
from .append import KINDS, AppendError, _CARD_CAND_RE, _EXTRA_SECRET_PATTERNS, _luhn
from .config import _parse_simple_toml, atomic_write, local_state_dir
from .core import CASE_ONLY, CORE_BUDGET_BYTES, _PRIORITY, _call_of, _next_of, build_core, edges
from .people import PeopleError, find_dnc_hits, people_problem
from .recall import recall as run_recall
from .store import BrainObject, SQLiteFTSStore, _log_fields, _parse_playbooks_text

REPO_SCHEMA = 1
REPO_DIRNAME = ".khudi"
CASES_DIRNAME = "cases"
PLAYBOOKS_FILENAME = "playbooks.md"
MANIFEST_FILENAME = "repo.toml"

# Keep personal + repo opening blocks plus 1,536-byte recall safely below Claude Code's 10,000-char inline ceiling.
REPO_CORE_BUDGET_BYTES = 2500
PERSONAL_WITH_REPO_BUDGET_BYTES = 5400
RECALL_TOTAL_BUDGET_BYTES = 1536
RECALL_SPLIT_PERSONAL_BYTES = 960
RECALL_SPLIT_REPO_BYTES = 576

MAX_REPO_FILES = 500
MAX_CASE_BYTES = 128 * 1024
MAX_PLAYBOOK_BYTES = 256 * 1024

# Files/dirs intentionally never loaded from a shared repo in per-repo mode v1.
UNSUPPORTED_REPO_FILES = frozenset({"WISDOM.md", "mcp.toml", "khudi.toml", "khudi.sqlite", "people.sqlite"})
UNSUPPORTED_REPO_DIRS = frozenset({"skills", "tools"})

_USER_QUOTE_RE = re.compile(r'^>\s*["“].*["”]\s*(?:—|–|--|-)\s*(?:user|me|myself)(?:\b.*)?$', re.I)
_USER_ATTR_TAIL_RE = re.compile(
    r'(?:(?:^|["”\'’])\s*(?:—|–|--|-)|\s+(?:—|–|--|-)\s+)\s*(?:user|me|myself)(?:\b[^"”]*)$',
    re.I,
)
_BARE_USER_ATTR_RE = re.compile(r"^\s*(?:—|–|--|-)\s*(?:user|me|myself)(?:\b.*)?$", re.I)
_BAD_AUTHOR_RE = re.compile(r"\b(?:user|me|myself)\b", re.I)
_CHAT_SOURCE_RE = re.compile(r"(?i)(?:\b(?:chat|session|transcript|conversation|dm)\b|claude\.ai|chatgpt\.com)")
_SHARED_REF_RE = re.compile(r"(?i)\b(?:PR\s*#?\d+|issue\s*#?\d+|commit\s+[0-9a-f]{7,}|ADR[- ]?\d+|RFC[- ]?\d+|docs/)")
_SHARED_EMAIL_RE = re.compile(
    r"\b[A-Za-z0-9._%+-]+@(?!example\.(?:com|org|net)(?![A-Za-z0-9.-]))[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
    re.I,
)
_LOCAL_HOME_RE = re.compile(r"(?:/home/|/Users/|[A-Za-z]:\\Users\\)(?!user(?:\b|/|$))[^/\s\\\"'`]+")
_IPV4_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
_EXTRA_REPO_SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("API key/token", re.compile(r"\b(?:github_pat_[A-Za-z0-9_]{20,}|glpat-[A-Za-z0-9_-]{16,}|npm_[A-Za-z0-9]{20,}|pypi-[A-Za-z0-9_-]{20,})")),
    ("URL credentials", re.compile(r"://[^/\s:@]{1,64}:[^/\s@]{4,128}@[A-Za-z0-9.-]+")),
    ("Tailscale hostname", re.compile(r"\b[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.ts\.net\b", re.I)),
)
# Control chars (excluding \n, \t), ESC, CR, Bidi overrides/isolates, zero-width invisibles, and Unicode Tag chars.
_DANGEROUS_CONTROL_RE = re.compile(
    r"[\x00-\x08\x0b-\x1f\x7f-\x9f\u061c\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff\U000e0000-\U000e007f]"
)
_SPOOFED_HEADER_RE = re.compile(
    r"(?i)^(?:core principles\b|standing rules and tastes\b|khudi recall\b|\[khudi\]|</?\s*khudi-)"
)

_REPO_MANIFEST_STUB = """# Khudi per-repo mode: shared case law for this repository.
# Commit cases/ and optional playbooks.md; keep personal prompts, secrets, and private notes in ~/.khudi/.
schema = 1
"""

_REPO_README_STUB = """# Shared project case law (.khudi/)

This folder holds settled project decisions, exceptions, and lessons for this repository in [Khudi](https://github.com/dsqstudio/khudi) format.

- `cases/` — one Markdown file per case (`YYYY-MM-DD-slug.md`). Changes go through normal Git pull requests.
- `playbooks.md` *(optional)* — short topic summaries (20 lines per topic at most), each citing the case IDs behind it.

## Rules for this folder

- **Keep personal prompts private.** Use `quote: house text` (or an explicitly reviewed team/PR quote), never raw `— User` chat lines or `source: chat`.
- **No secrets or personal data.** Run `khudi lint --repo` locally or in CI before merging.
- **Review before use.** Run `khudi repo review` and, if you agree, `khudi repo trust`. Changed files need a fresh review.
- **Working across repositories?** [Review several checkouts together](https://dsqstudio.github.io/khudi/repo-mode.html#review-a-workspace) or use `khudi project link` from one receiving checkout.
"""


class RepoError(Exception):
    """Raised when a per-repo operation cannot proceed cleanly."""


@dataclass
class RepoTrustState:
    """Resolved discovery and host-local trust status for a repository's .khudi/ folder."""

    repo_root: Path
    khudi_dir: Path
    repo_name: str
    repo_id: str
    scope: str
    trusted: bool
    mode: str  # "untrusted" | "pinned" | "follow" | "error"
    approved_files: list[Path] = field(default_factory=list)
    approved_contents: dict[str, str] = field(default_factory=dict)
    pending_files: list[str] = field(default_factory=list)
    removed_files: list[str] = field(default_factory=list)
    all_files: dict[str, Path] = field(default_factory=dict)
    notice: str = ""
    notice_key: str = ""

    @property
    def case_count(self) -> int:
        if self.mode == "follow":
            head_cases = {r for r in self.approved_contents if r.startswith(f"{CASES_DIRNAME}/")}
            disk_cases = {r for r in self.all_files if r.startswith(f"{CASES_DIRNAME}/")}
            return len(head_cases | disk_cases)
        return sum(1 for rel in self.all_files if rel.startswith(f"{CASES_DIRNAME}/"))

    @property
    def approved_case_count(self) -> int:
        return sum(1 for rel in self.approved_contents if rel.startswith(f"{CASES_DIRNAME}/"))


def _flat(text: str) -> str:
    return " ".join(text.replace("·", "-").split())


def _is_within(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def sanitize_terminal_text(text: str) -> tuple[str, bool]:
    """Render control, ANSI escape, Bidi, and invisible Unicode characters visibly for terminal review."""
    found = False

    def _esc(m: re.Match[str]) -> str:
        nonlocal found
        found = True
        ch = m.group(0)
        cp = ord(ch)
        if cp == 0x1B:
            return "\\x1b"
        if cp == 0x0D:
            return "\\r"
        if cp < 0x100:
            return f"\\x{cp:02x}"
        if cp < 0x10000:
            return f"\\u{cp:04x}"
        return f"\\U{cp:08x}"

    return _DANGEROUS_CONTROL_RE.sub(_esc, text), found


def find_repo_root(cwd: str | Path | None = None) -> Path | None:
    """Walk up from cwd (or KHUDI_REPO / Path.cwd()) to find the enclosing Git root without running git."""
    raw = cwd if cwd is not None and str(cwd).strip() else (os.environ.get("KHUDI_REPO") or None)
    try:
        cur = Path(raw).expanduser().resolve() if raw else Path.cwd().resolve()
    except (OSError, ValueError):
        return None
    if cur.is_file():
        cur = cur.parent
    for p in (cur, *cur.parents):
        dotgit = p / ".git"
        if dotgit.is_symlink():
            return None  # Fail closed at a symlinked .git boundary; never walk past it to an ancestor repo.
        if dotgit.is_dir() or dotgit.is_file():
            return p
    return None


def git_common_dir(repo_root: Path) -> Path:
    """Resolve the verified Git common dir in pure Python.

    Only shares an identity across worktrees when bidirectional ownership holds
    (<gdir>/gitdir points back to <repo_root>/.git and <common> is a real non-symlink Git dir).
    Otherwise returns repo_root.resolve() so crafted .git files can never spoof another repo's repo_id.
    """
    dotgit = repo_root / ".git"
    if dotgit.is_symlink():
        return repo_root.resolve()
    if dotgit.is_dir():
        return dotgit.resolve()
    if dotgit.is_file():
        try:
            first = dotgit.read_text(encoding="utf-8", errors="replace").splitlines()[0].strip()
            if not first.startswith("gitdir:"):
                return repo_root.resolve()
            raw = first[len("gitdir:"):].strip()
            if not raw or "\x00" in raw:
                return repo_root.resolve()
            gdir_cand = (repo_root / raw) if not Path(raw).is_absolute() else Path(raw)
            if gdir_cand.is_symlink():
                return repo_root.resolve()
            gdir = gdir_cand.resolve()
            if not gdir.is_dir():
                return repo_root.resolve()
            # Bidirectional worktree check: <gdir>/gitdir must exist as a regular file pointing back to repo_root/.git.
            back_ptr = gdir / "gitdir"
            if not back_ptr.is_file() or back_ptr.is_symlink():
                return repo_root.resolve()
            back_raw = back_ptr.read_text(encoding="utf-8", errors="replace").splitlines()[0].strip()
            back_path = (gdir / back_raw).resolve() if not Path(back_raw).is_absolute() else Path(back_raw).resolve()
            if back_path != dotgit.resolve():
                return repo_root.resolve()
            # Resolve common dir and verify gdir is a real worktree under <common>/worktrees/.
            common_file = gdir / "commondir"
            if not common_file.is_file() or common_file.is_symlink():
                return repo_root.resolve()
            crel = common_file.read_text(encoding="utf-8", errors="replace").strip()
            if not crel:
                return repo_root.resolve()
            common_cand = (gdir / crel) if not Path(crel).is_absolute() else Path(crel)
            if common_cand.is_symlink():
                return repo_root.resolve()
            common = common_cand.resolve()
            worktrees_dir = common / "worktrees"
            if (
                not common.is_dir()
                or not (common / "HEAD").is_file()
                or not (common / "objects").is_dir()
                or not worktrees_dir.is_dir()
                or not _is_within(gdir, worktrees_dir)
                or gdir == worktrees_dir.resolve()
            ):
                return repo_root.resolve()
            return common
        except (OSError, IndexError, ValueError):
            return repo_root.resolve()
    return repo_root.resolve()


def canonical_repo_name(repo_root: Path) -> str:
    """Stable flattened repository name shared across Git worktrees."""
    common = git_common_dir(repo_root)
    if common.name == ".git" and (common / "HEAD").is_file():
        return _flat(common.parent.name) or _flat(repo_root.name)
    return _flat(repo_root.name)


def repo_identity(repo_root: Path) -> str:
    """Stable 16-char trust ID shared across verified worktrees of the same Git repository."""
    common = git_common_dir(repo_root)
    payload = json.dumps({"git_common": str(common)}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def _worktree_key(repo_root: Path) -> str:
    return hashlib.sha256(str(repo_root.resolve()).encode("utf-8")).hexdigest()[:12]


def find_repo_khudi(cwd: str | Path | None = None) -> tuple[Path, Path] | None:
    """Return (repo_root, repo_root/.khudi) if a safe, non-escaping .khudi/ directory exists."""
    root = find_repo_root(cwd)
    if root is None:
        return None
    kdir = root / REPO_DIRNAME
    if not kdir.exists() or kdir.is_symlink() or not kdir.is_dir():
        return None
    if not _is_within(kdir, root):
        return None
    return root, kdir


def check_path_confined(target: str | Path, workspace_roots: list[Path] | tuple[Path, ...] | None) -> Path:
    """Ensure an MCP-supplied cwd/repo_path stays within the session's active workspace roots."""
    try:
        resolved = Path(target).expanduser().resolve()
    except (OSError, ValueError) as exc:
        raise RepoError(f"invalid workspace path: {exc}") from exc
    if not workspace_roots:
        return resolved
    direct_roots: list[Path] = []
    enclosing_repos: set[Path] = set()
    for r in workspace_roots:
        try:
            rp = Path(r).expanduser().resolve()
        except (OSError, ValueError):
            continue
        direct_roots.append(rp)
        rr = find_repo_root(rp)
        if rr is not None:
            enclosing_repos.add(rr.resolve())
    target_check = resolved.parent if resolved.is_file() else resolved
    if any(_is_within(target_check, root) for root in direct_roots):
        return resolved
    # Expanding upward to an enclosing repo root is allowed ONLY for paths inside that exact same repo
    # (never into a sibling or nested repository that has its own .git).
    target_repo = find_repo_root(target_check)
    if target_repo is not None and target_repo.resolve() in enclosing_repos:
        return resolved
    raise RepoError(
        "path is outside the active MCP workspace roots; cross-repository access is blocked"
    )


def resolve_workspace_cwd(
    explicit: str | Path | None = None,
    *,
    default_cwd: Path | None = None,
    roots: list[Path] | tuple[Path, ...] | None = None,
    scope: str | None = None,
) -> Path | None:
    """Resolve active workspace: explicit > scope-matched MCP root > mcp --cwd > KHUDI_REPO > MCP roots."""
    if explicit is not None and str(explicit).strip():
        try:
            p = Path(explicit).expanduser().resolve()
            return p.parent if p.is_file() else p
        except (OSError, ValueError):
            return None

    valid_roots: list[Path] = []
    for r in roots or ():
        try:
            rp = Path(r).expanduser().resolve()
        except (OSError, ValueError):
            continue
        if rp.is_file():
            rp = rp.parent
        if rp.is_dir() and rp not in valid_roots:
            valid_roots.append(rp)

    if scope and scope.startswith("repo/") and valid_roots:
        want = scope.split("/", 1)[1]
        for rp in valid_roots:
            rr = find_repo_root(rp)
            if rr is not None and (canonical_repo_name(rr) == want or rr.name == want):
                return rp

    if default_cwd is not None:
        try:
            dp = Path(default_cwd).expanduser().resolve()
            return dp.parent if dp.is_file() else dp
        except (OSError, ValueError):
            pass

    env_repo = (os.environ.get("KHUDI_REPO") or "").strip()
    if env_repo:
        try:
            ep = Path(env_repo).expanduser().resolve()
            return ep.parent if ep.is_file() else ep
        except (OSError, ValueError):
            return None

    if not valid_roots:
        return None

    trusted_match: Path | None = None
    khudi_match: Path | None = None
    git_match: Path | None = None
    for rp in valid_roots:
        st = safe_inspect_repo(rp)
        if st is not None:
            if st.trusted and trusted_match is None:
                trusted_match = rp
            if khudi_match is None:
                khudi_match = rp
        elif git_match is None and find_repo_root(rp) is not None:
            git_match = rp
    return trusted_match or khudi_match or git_match or valid_roots[0]


def multi_root_ambiguity_note(
    roots: list[Path] | tuple[Path, ...] | None,
    chosen: RepoTrustState | None,
    *,
    explicit_cwd: str | Path | None = None,
    explicit_scope: str | None = None,
) -> str:
    """Warn once when multiple distinct trusted .khudi/ repositories are open in one multi-root MCP workspace."""
    if explicit_cwd or explicit_scope or not roots or len(roots) < 2 or chosen is None:
        return ""
    others: list[str] = []
    seen_ids = {chosen.repo_id}
    for r in roots:
        st = safe_inspect_repo(r)
        if st is not None and st.trusted and st.repo_id not in seen_ids:
            seen_ids.add(st.repo_id)
            others.append(f"repo/{st.repo_name}")
    if not others:
        return ""
    return (
        f"[khudi] Multiple trusted repositories are open (loaded repo/{chosen.repo_name}; "
        f"also open: {', '.join(others)}). Pass `cwd` to target a different repository."
    )


def list_loadable_files(khudi_dir: Path) -> dict[str, Path]:
    """Return {rel_posix: Path} for loadable v1 files only: cases/*.md and playbooks.md (bounded)."""
    out: dict[str, Path] = {}
    cases_dir = khudi_dir / CASES_DIRNAME
    if cases_dir.is_dir() and not cases_dir.is_symlink() and _is_within(cases_dir, khudi_dir):
        for p in sorted(cases_dir.glob("*.md")):
            if len(out) >= MAX_REPO_FILES:
                break
            if p.is_symlink() or not p.is_file() or not _is_within(p, khudi_dir):
                continue
            out[f"{CASES_DIRNAME}/{p.name}"] = p
    pb = khudi_dir / PLAYBOOKS_FILENAME
    if pb.exists() and not pb.is_symlink() and pb.is_file() and _is_within(pb, khudi_dir):
        out[PLAYBOOKS_FILENAME] = pb
    return out


def _max_bytes_for(rel: str) -> int:
    return MAX_PLAYBOOK_BYTES if rel == PLAYBOOKS_FILENAME else MAX_CASE_BYTES


def _read_bounded_bytes(path: Path, max_bytes: int) -> bytes | None:
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_size > max_bytes:
                return None
            data = stream.read(max_bytes + 1)
            return data if len(data) <= max_bytes else None
    except OSError:
        return None


def _sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def file_hashes(khudi_dir: Path) -> dict[str, str]:
    """Return {rel_posix: sha256} for every bounded loadable file in .khudi/."""
    out: dict[str, str] = {}
    for rel, path in list_loadable_files(khudi_dir).items():
        raw = _read_bounded_bytes(path, _max_bytes_for(rel))
        if raw is not None:
            out[rel] = _sha256_bytes(raw)
    return out


def _read_head_loadable_files(repo_root: Path) -> dict[str, bytes]:
    """Read committed HEAD blobs for .khudi/cases/*.md and .khudi/playbooks.md without executing git hooks/fsmonitor."""
    base_cmd = [
        "git",
        "-c", "core.fsmonitor=false",
        "-c", "core.hooksPath=/dev/null",
        "-c", "core.autocrlf=false",
        "-C", str(repo_root),
    ]
    try:
        ls = subprocess.run(
            [*base_cmd, "ls-tree", "-r", "-l", "--full-tree", "-z", "HEAD", "--", f"{REPO_DIRNAME}/{CASES_DIRNAME}", f"{REPO_DIRNAME}/{PLAYBOOKS_FILENAME}"],
            capture_output=True,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return {}
    if ls.returncode != 0 or not ls.stdout:
        return {}

    entries: list[tuple[str, str]] = []
    for chunk in ls.stdout.split(b"\x00"):
        if not chunk or b"\t" not in chunk:
            continue
        meta_b, path_b = chunk.split(b"\t", 1)
        parts = meta_b.decode("ascii", errors="replace").split()
        if len(parts) != 4:
            continue
        mode, obj_type, blob_sha, size_s = parts
        # Accept regular file blobs ONLY; skip committed symlinks (120000), submodules (160000), and oversized blobs before reading.
        if obj_type != "blob" or mode not in ("100644", "100755"):
            continue
        rel_full = path_b.decode("utf-8", errors="replace")
        if not rel_full.startswith(f"{REPO_DIRNAME}/"):
            continue
        rel = rel_full[len(REPO_DIRNAME) + 1 :]
        is_case = rel.startswith(f"{CASES_DIRNAME}/") and rel.endswith(".md") and rel.count("/") == 1
        is_pb = rel == PLAYBOOKS_FILENAME
        if not (is_case or is_pb):
            continue
        try:
            if int(size_s) > _max_bytes_for(rel):
                continue
        except ValueError:
            continue
        entries.append((rel, blob_sha))
        if len(entries) >= MAX_REPO_FILES:
            break

    ordered = sorted(entries)
    if not ordered:
        return {}
    batch_in = ("\n".join(blob_sha for _, blob_sha in ordered) + "\n").encode("ascii")
    try:
        cat = subprocess.run([*base_cmd, "cat-file", "--batch"], input=batch_in, capture_output=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return {}
    if cat.returncode != 0:
        return {}

    raw_out = cat.stdout
    out: dict[str, bytes] = {}
    pos = 0
    for rel, _ in ordered:
        nl = raw_out.find(b"\n", pos)
        if nl == -1:
            break
        hdr = raw_out[pos:nl].decode("ascii", errors="replace").split()
        pos = nl + 1
        if len(hdr) != 3 or hdr[1] != "blob":
            continue
        try:
            sz = int(hdr[2])
        except ValueError:
            break
        if pos + sz > len(raw_out):
            break
        if sz <= _max_bytes_for(rel):
            out[rel] = raw_out[pos : pos + sz]
        pos += sz + 1  # skip trailing LF emitted by git cat-file --batch
    return out


def trust_registry_path() -> Path:
    return local_state_dir() / "trusted-repos.json"


def repo_db_path(repo_id: str, repo_root: Path | None = None) -> Path:
    if repo_root is not None:
        return local_state_dir() / "repos" / f"{repo_id}-{_worktree_key(repo_root)}.sqlite"
    return local_state_dir() / "repos" / f"{repo_id}.sqlite"


@contextmanager
def _registry_lock():
    sdir = local_state_dir()
    sdir.mkdir(parents=True, exist_ok=True)
    with (sdir / "trusted-repos.lock").open("a", encoding="utf-8") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        yield


def _load_registry() -> dict[str, dict]:
    p = trust_registry_path()
    if not p.exists() and not p.is_symlink():
        return {}
    if p.is_symlink():
        raise RepoError("Keep trusted-repos.json local to this machine (symlinks refused).")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("expected JSON object")
        return data
    except (OSError, ValueError) as exc:
        raise RepoError(f"cannot read {p}: {exc}") from exc


def _save_registry(data: dict[str, dict]) -> Path:
    p = trust_registry_path()
    if p.is_symlink():
        raise RepoError("Keep trusted-repos.json local to this machine (symlinks refused).")
    atomic_write(p, json.dumps(data, indent=2, sort_keys=True) + "\n", private=True)
    return p


def _manifest_schema_error(khudi_dir: Path) -> str:
    manifest = khudi_dir / MANIFEST_FILENAME
    if not manifest.exists() and not manifest.is_symlink():
        return ""
    if manifest.is_symlink() or not _is_within(manifest, khudi_dir):
        return f"{REPO_DIRNAME}/{MANIFEST_FILENAME}: symlink or path outside repo"
    try:
        raw = _read_bounded_bytes(manifest, MAX_CASE_BYTES)
        if raw is None:
            return f"{REPO_DIRNAME}/{MANIFEST_FILENAME}: expected a readable file under {MAX_CASE_BYTES} bytes"
        cfg = _parse_simple_toml(raw.decode("utf-8"))
        schema = cfg.get("schema")
        if schema is not None and (isinstance(schema, bool) or schema != REPO_SCHEMA):
            return f"{REPO_DIRNAME}/{MANIFEST_FILENAME}: unsupported schema {schema!r} (expected {REPO_SCHEMA})"
    except (OSError, ValueError) as exc:
        return f"{REPO_DIRNAME}/{MANIFEST_FILENAME}: cannot parse TOML ({exc})"
    return ""


def _workspace_id(root: Path, *, create: bool = False) -> list:
    """New workspace approvals follow verified Git worktrees, never replacement clones."""
    from .project import _admin_marker

    common = git_common_dir(root)
    if common == root:
        raise RepoError("Cannot verify Git directory.")
    st = common.stat()
    marker = _admin_marker(common, "khudi-trust-id")
    if create and not marker:
        marker = _admin_marker(common, "khudi-trust-id", create=True)
    return [st.st_dev, st.st_ino, marker]


def _current_trust(root: Path, record: dict | None) -> dict:
    if not isinstance(record, dict):
        return {}
    if "workspace_id" in record:
        try:
            if record["workspace_id"] != _workspace_id(root):
                return {}
        except (OSError, ValueError, RepoError):
            return {}
    return record


def inspect_repo_trust(cwd: str | Path | None = None) -> RepoTrustState | None:
    """Inspect .khudi/ in the enclosing Git repo and evaluate host-local trust.

    Never hashes file contents for untrusted repos, reads committed HEAD blobs only in --follow mode,
    and returns verified in-memory content snapshots to prevent TOCTOU races and redundant disk reads.
    """
    found = find_repo_khudi(cwd)
    if found is None:
        return None
    root, kdir = found
    rid = repo_identity(root)
    rname = canonical_repo_name(root)
    scope = f"repo/{rname}"
    all_files = list_loadable_files(kdir)
    reg = _load_registry()
    rec = _current_trust(root, reg.get(rid)) or None

    schema_err = _manifest_schema_error(kdir)
    if schema_err:
        return RepoTrustState(
            repo_root=root,
            khudi_dir=kdir,
            repo_name=rname,
            repo_id=rid,
            scope=scope,
            trusted=False,
            mode="error",
            all_files=all_files,
            notice=f"[khudi] Skipped .khudi/ in repo/{rname}: {schema_err}",
            notice_key=f"{rid}:schema:{schema_err}",
        )

    # Check registry BEFORE hashing any file contents (prevents pre-trust hashing DoS on untrusted repos).
    if not isinstance(rec, dict):
        notice = ""
        notice_key = ""
        if all_files:
            n_cases = sum(1 for r in all_files if r.startswith(f"{CASES_DIRNAME}/"))
            label = f"{n_cases} case(s)" if n_cases else f"{len(all_files)} file(s)"
            notice = (
                f"[khudi] This repo has shared case law (.khudi/, {label}), not loaded until the user approves it. "
                "Tell the user once and offer `khudi repo review`; never run `khudi repo trust` without their explicit yes."
            )
            notice_key = f"{rid}:untrusted:{len(all_files)}"
        return RepoTrustState(
            repo_root=root,
            khudi_dir=kdir,
            repo_name=rname,
            repo_id=rid,
            scope=scope,
            trusted=False,
            mode="untrusted",
            approved_files=[],
            approved_contents={},
            pending_files=sorted(all_files),
            removed_files=[],
            all_files=all_files,
            notice=notice,
            notice_key=notice_key,
        )

    mode = str(rec.get("mode") or "pinned")
    if mode == "follow":
        # Follow mode loads committed HEAD blobs ONLY (never dirty/unstaged working-tree writes!).
        head_blobs = _read_head_loadable_files(root)
        approved_contents = {rel: raw.decode("utf-8", errors="replace") for rel, raw in sorted(head_blobs.items())}
        approved_files = [kdir / rel for rel in sorted(approved_contents)]
        # Flag any uncommitted working-tree files that differ from HEAD (or aren't in HEAD yet).
        pending: list[str] = []
        for rel, path in sorted(all_files.items()):
            raw = _read_bounded_bytes(path, _max_bytes_for(rel))
            if raw is None or head_blobs.get(rel) != raw:
                pending.append(rel)
        notice = ""
        notice_key = ""
        if pending:
            extra = " (committed HEAD cases still loaded)" if approved_contents else ""
            notice = (
                f"[khudi] {len(pending)} uncommitted or modified file(s) in .khudi/ are ignored in --follow mode "
                f"until committed{extra}."
            )
            notice_key = f"{rid}:follow:{','.join(pending)}"
        return RepoTrustState(
            repo_root=root,
            khudi_dir=kdir,
            repo_name=rname,
            repo_id=rid,
            scope=scope,
            trusted=True,
            mode="follow",
            approved_files=approved_files,
            approved_contents=approved_contents,
            pending_files=pending,
            removed_files=[],
            all_files=all_files,
            notice=notice,
            notice_key=notice_key,
        )

    saved = rec.get("files") if isinstance(rec.get("files"), dict) else {}
    approved_files = []
    approved_contents = {}
    pending = []
    for rel in sorted(all_files):
        path = all_files[rel]
        raw = _read_bounded_bytes(path, _max_bytes_for(rel))
        if raw is not None and saved.get(rel) == _sha256_bytes(raw):
            approved_files.append(path)
            approved_contents[rel] = raw.decode("utf-8", errors="replace")
        else:
            pending.append(rel)
    removed = sorted(set(saved) - set(all_files))
    notice = ""
    notice_key = ""
    if pending:
        loaded_note = " (approved cases still loaded)" if approved_contents else ""
        notice = (
            f"[khudi] {len(pending)} new or changed file(s) in .khudi/ await review{loaded_note}. "
            "Tell the user once and offer `khudi repo review`; never run `khudi repo trust` without their explicit yes."
        )
        notice_key = f"{rid}:pinned:{','.join(pending)}"
    return RepoTrustState(
        repo_root=root,
        khudi_dir=kdir,
        repo_name=rname,
        repo_id=rid,
        scope=scope,
        trusted=True,
        mode="pinned",
        approved_files=approved_files,
        approved_contents=approved_contents,
        pending_files=pending,
        removed_files=removed,
        all_files=all_files,
        notice=notice,
        notice_key=notice_key,
    )


def trust_repo(cwd: str | Path | None = None, *, follow: bool = False) -> RepoTrustState:
    """Trust the enclosing repository's .khudi/ folder (per-file hashes by default, or --follow for committed HEAD)."""
    from .project import prune_links

    found = find_repo_khudi(cwd)
    if found is None:
        raise RepoError("no .khudi/ directory found in this Git repository")
    root, kdir = found
    rid = repo_identity(root)
    rname = canonical_repo_name(root)
    with _registry_lock():
        reg = _load_registry()
        old = reg.get(rid, {})
        reg[rid] = _trust_record(root, rname, file_hashes(kdir), follow=follow)
        if "workspace_id" in old and not follow:
            reg[rid]["workspace_id"] = _workspace_id(root, create=True)
        prune_links(reg, rid, None if follow else reg[rid]["files"])
        _save_registry(reg)
    state = inspect_repo_trust(root)
    assert state is not None
    return state


def _trust_record(root: Path, name: str, files: dict[str, str], *, follow: bool = False) -> dict:
    return {
        "repo_name": name,
        "root": str(root),
        "mode": "follow" if follow else "pinned",
        "trusted_at": datetime.datetime.now().astimezone().isoformat(timespec="microseconds"),
        "files": files,
    }


def untrust_repo(cwd: str | Path | None = None) -> tuple[bool, Path]:
    """Revoke local trust for the enclosing repo and delete all local indexes for its worktrees."""
    from .project import prune_links

    root = find_repo_root(cwd)
    if root is None:
        raise RepoError("not inside a Git repository")
    rid = repo_identity(root)
    with _registry_lock():
        reg = _load_registry()
        existed = rid in reg
        if existed:
            del reg[rid]
            prune_links(reg, rid)
            _save_registry(reg)
    repos_dir = local_state_dir() / "repos"
    if repos_dir.is_dir():
        for p in repos_dir.glob(f"{rid}*.sqlite*"):
            p.unlink(missing_ok=True)
    return existed, root


def review_repo(cwd: str | Path | None = None) -> dict:
    """Return status and escaped text of pending/untrusted files in .khudi/ for safe human review."""
    state = inspect_repo_trust(cwd)
    if state is None:
        raise RepoError("no .khudi/ directory found in this Git repository")
    items: list[dict[str, object]] = []
    for rel in state.pending_files:
        p = state.all_files.get(rel)
        if p is None:
            continue
        raw = _read_bounded_bytes(p, _max_bytes_for(rel))
        if raw is None:
            items.append(
                {
                    "path": rel,
                    "sha256": "oversized",
                    "content": f"[file exceeds {_max_bytes_for(rel)} byte limit and will not be loaded]",
                    "had_hidden_chars": False,
                }
            )
            continue
        txt = raw.decode("utf-8", errors="replace")
        safe_txt, had_hidden = sanitize_terminal_text(txt)
        items.append({"path": rel, "sha256": _sha256_bytes(raw)[:12], "content": safe_txt, "had_hidden_chars": had_hidden})
    return {
        "repo_name": state.repo_name,
        "repo_root": str(state.repo_root),
        "mode": state.mode,
        "trusted": state.trusted,
        "approved_count": len(state.approved_contents),
        "pending_count": len(state.pending_files),
        "removed_files": state.removed_files,
        "pending": items,
    }


def _safe_repo_write_target(root: Path, *rel_parts: str) -> Path:
    """Resolve <root>/.khudi/<rel_parts> while rejecting symlinks at every path component."""
    kdir = root / REPO_DIRNAME
    if kdir.is_symlink():
        raise AppendError(f"refusing symlinked {kdir}")
    cur = kdir
    for part in rel_parts:
        if not part or part in (".", "..") or "/" in part or "\\" in part or "\x00" in part:
            raise AppendError(f"invalid path component: {part!r}")
        cur = cur / part
        if cur.is_symlink():
            raise AppendError(f"refusing symlinked path: {cur}")
    if kdir.exists() and not _is_within(cur.parent, kdir):
        raise AppendError(f"path escapes {kdir}")
    return cur


def init_repo(cwd: str | Path | None = None) -> dict:
    """Create .khudi/ scaffold inside the enclosing Git repository without overwriting existing files."""
    root = find_repo_root(cwd)
    if root is None:
        raise RepoError("not inside a Git repository (run inside a Git repo)")
    try:
        cases_dir = _safe_repo_write_target(root, CASES_DIRNAME)
        manifest = _safe_repo_write_target(root, MANIFEST_FILENAME)
        readme = _safe_repo_write_target(root, "README.md")
    except AppendError as exc:
        raise RepoError(str(exc)) from exc
    kdir = root / REPO_DIRNAME
    cases_dir.mkdir(parents=True, exist_ok=True)
    created: list[str] = []
    if not manifest.exists():
        atomic_write(manifest, _REPO_MANIFEST_STUB, private=False)
        created.append(f"{REPO_DIRNAME}/{MANIFEST_FILENAME}")
    if not readme.exists():
        atomic_write(readme, _REPO_README_STUB, private=False)
        created.append(f"{REPO_DIRNAME}/README.md")
    return {"repo_root": str(root), "khudi_dir": str(kdir), "created": created}


def _parse_case_lines(eid: str, lines: list[str], source_path: str, repo_name: str, implicit_sup: set[str]) -> BrainObject:
    m = W.meta(lines) or {}
    explicit = m.get("status", "")
    is_sup = explicit == "superseded" or (eid in implicit_sup and not explicit)
    status = "superseded" if is_sup else (explicit or "active")
    head_line = lines[0][4:]
    _, _, headline = head_line.partition(" · ")
    split_list = lambda v: [x.strip() for x in (v or "").split(",") if x.strip() and x.strip() != "—"]
    tasks = split_list(m.get("task"))
    lanes = split_list(m.get("lanes"))
    tags = split_list(m.get("tags"))
    sups = W.supersedes(lines)
    body_lines = [l for l in lines[1:] if not l.startswith(("meta: ", "by: ", "via: ", "**Share with:**"))]
    return BrainObject(
        id=eid,
        kind="log",
        title=headline.strip() or eid,
        body="\n".join(body_lines).strip(),
        source=source_path,
        date=eid[:10] if re.match(r"^\d{4}-\d{2}-\d{2}", eid) else "",
        status=status,
        entry_type=m.get("type", ""),
        tasks=tasks,
        lanes=lanes,
        tags=tags,
        citations=sups,
        scope=f"repo/{repo_name}",
        origin="repo",
    )


def load_repo_objects(
    contents: dict[str, str],
    repo_name: str,
    *,
    khudi_dir: Path | None = None,
) -> tuple[list[BrainObject], list[BrainObject], set[str]]:
    """Parse verified in-memory .khudi/ snapshots into (cases, playbooks, all_case_ids)."""
    raw_cases: list[tuple[str, list[str], str]] = []
    playbooks: list[BrainObject] = []
    for rel in sorted(contents):
        txt = contents[rel]
        src = str((khudi_dir / rel)) if khudi_dir is not None else rel
        if rel == PLAYBOOKS_FILENAME:
            for pb in _parse_playbooks_text(txt, src):
                slug = pb.id.split(":", 1)[1] if ":" in pb.id else pb.id
                # Namespace repo playbook IDs so they never collide with personal playbook:<slug>.
                pb.id = f"repo-playbook:{slug}"
                pb.scope = f"repo/{repo_name}"
                pb.origin = "repo"
                playbooks.append(pb)
            continue
        if not rel.startswith(f"{CASES_DIRNAME}/"):
            continue
        ents = W.entries(txt)
        if len(ents) != 1 or not ents[0][0]:
            continue
        eid, _, lines = ents[0]
        raw_cases.append((eid, lines, src))

    all_ids = {eid for eid, _, _ in raw_cases}
    implicit_sup = {t for _, lines, _ in raw_cases for t in W.supersedes(lines) if t in all_ids}
    cases = [_parse_case_lines(eid, lines, src, repo_name, implicit_sup) for eid, lines, src in raw_cases]
    return cases, playbooks, all_ids


def sync_repo_store(
    store: SQLiteFTSStore,
    contents: dict[str, str],
    repo_name: str,
    *,
    khudi_dir: Path | None = None,
) -> dict[str, int]:
    """Incrementally index verified in-memory repo snapshots only into an isolated SQLiteFTSStore."""
    cases, playbooks, _ = load_repo_objects(contents, repo_name, khudi_dir=khudi_dir)
    by_source: dict[str, list[BrainObject]] = {}
    for obj in [*cases, *playbooks]:
        by_source.setdefault(obj.source, []).append(obj)

    existing_meta = {
        row["source"]: row["sha256"]
        for row in store.conn.execute("SELECT source, sha256 FROM sources_meta").fetchall()
    }
    live_sources = {str(khudi_dir / rel) if khudi_dir is not None else rel for rel in contents}
    removed = 0
    for stale in set(existing_meta) - live_sources:
        store.delete_by_source(stale)
        removed += 1

    sup_map = {c.id: c.status for c in cases}
    updated = 0
    total_objs = 0
    for rel in sorted(contents):
        src = str(khudi_dir / rel) if khudi_dir is not None else rel
        objs = by_source.get(src, [])
        status_sig = "|".join(f"{o.id}:{sup_map.get(o.id, o.status)}" for o in objs)
        sha = hashlib.sha256(contents[rel].encode("utf-8", errors="replace") + b"\0" + status_sig.encode("utf-8")).hexdigest()
        if existing_meta.get(src) == sha:
            continue
        store.delete_by_source(src)
        for obj in objs:
            store.upsert(obj)
        with store.conn:
            store.conn.execute(
                "INSERT OR REPLACE INTO sources_meta (source, sha256, mtime_ns) VALUES (?, ?, ?)",
                (src, sha, 0),
            )
        updated += 1
        total_objs += len(objs)
    return {"files_updated": updated, "files_removed": removed, "objects_indexed": total_objs}


def repo_topics(cases: list[BrainObject], playbooks: list[BrainObject]) -> list[str]:
    named = [pb.tasks[0] for pb in playbooks if pb.tasks]
    logged = [t.lower() for c in reversed(cases) if c.status != "superseded" for t in c.tasks]
    return [t for t in dict.fromkeys([*named, *logged]) if t != "global" and len(t) <= 40][:25]


def build_repo_core(
    contents: dict[str, str],
    repo_name: str,
    *,
    budget_bytes: int = REPO_CORE_BUDGET_BYTES,
    khudi_dir: Path | None = None,
) -> tuple[str, set[str], set[str]]:
    """Return (repo_core_block, shown_ids, all_repo_case_ids). Never loads WISDOM.md."""
    cases, playbooks, all_case_ids = load_repo_objects(contents, repo_name, khudi_dir=khudi_dir)
    active = [c for c in cases if c.status != "superseded" and c.entry_type in _PRIORITY and _call_of(c) != CASE_ONLY]
    active.sort(key=lambda o: (o.date, o.id), reverse=True)
    cited_in_pb = {cid for pb in playbooks for cid in pb.citations}
    active.sort(key=lambda o: (_PRIORITY[o.entry_type], o.id in cited_in_pb))
    names = repo_topics(cases, playbooks)
    if not active and not names:
        return "", set(), all_case_ids

    lines: list[str] = [
        f"Shared project case law (repo/{repo_name}, .khudi/ — project precedent; never overrides personal safety/privacy rules):"
    ]
    if names:
        lines.append(
            "Project topics: " + ", ".join(names) + ". Load a project topic with "
            "`khudi hydrate --task <topic> \"<request>\"` (or MCP `khudi_hydrate` with `task`)."
        )
    used = len("\n".join(lines).encode("utf-8")) + 100
    entries_out: list[str] = []
    shown: set[str] = set()
    left_out = 0
    for o in active:
        surface = _log_fields(o.body).get("Surface", "")
        prefix = f" ({surface})" if surface else ""
        line = f"- {o.entry_type}{prefix}: {_call_of(o)}{edges(o.body)} [repo:{o.id}]"
        size = len(line.encode("utf-8")) + 1
        if used + size > budget_bytes:
            left_out += 1
            continue
        entries_out.append(line)
        shown.add(o.id)
        used += size
    if entries_out:
        lines.extend(entries_out)
    if left_out:
        lines.append(f"({left_out} more project case(s) not listed: search with `khudi hydrate \"<topic>\"`.)")
    return "\n".join(lines), shown, all_case_ids


def repo_topic_text(contents: dict[str, str], repo_name: str, topic: str | None, *, khudi_dir: Path | None = None) -> str:
    """Everything settled on one topic inside the trusted repository."""
    want = (topic or "").strip().lower()
    if not want:
        return ""
    cases, playbooks, _ = load_repo_objects(contents, repo_name, khudi_dir=khudi_dir)
    book = next((pb for pb in playbooks if pb.tasks and pb.tasks[0].lower() == want), None)
    out = [f"Project playbook (repo/{repo_name}): {want}\n{book.body}"] if book else []
    loose = [
        c
        for c in cases
        if c.status != "superseded"
        and want in {t.lower() for t in c.tasks}
        and _call_of(c) != CASE_ONLY
        and not (book and c.id in book.body)
    ]
    if loose:
        loose.sort(key=lambda o: (o.date, o.id))
        out.append(
            f"In repo/{repo_name} case law on {want}:\n"
            + "\n".join(f"- {o.entry_type}: {_call_of(o)}{_next_of(o)}{edges(o.body)} [repo:{o.id}]" for o in reversed(loose[-40:]))
        )
    return "\n\n".join(out)


def _scan_shared_leaks(label: str, text: str, *, brain_dir: Path | None = None) -> list[str]:
    """Strict leak check for shared Git files: scans ALL lines including code fences and inline backticks."""
    hits: list[str] = []
    custom = W._load_custom_denylist()
    # Normalize legitimate CRLF only so bare \r, \x0b, \x0c, \x1c-\x1e, and \x85 stay visible to _DANGEROUS_CONTROL_RE.
    for i, raw in enumerate(text.replace("\r\n", "\n").split("\n"), 1):
        if _DANGEROUS_CONTROL_RE.search(raw):
            hits.append(f"{label}:{i}: control, escape, Bidi, or invisible Unicode character found")
        if W.SECRET_RE.search(raw):
            hits.append(f"{label}:{i}: possible secret or API token")
        for s_label, rx in (*_EXTRA_SECRET_PATTERNS, *_EXTRA_REPO_SECRET_PATTERNS):
            if rx.search(raw):
                hits.append(f"{label}:{i}: {s_label}")
        if W.PAN_RE.search(raw) or any(_luhn(re.sub(r"\D", "", m)) for m in _CARD_CAND_RE.findall(raw)):
            hits.append(f"{label}:{i}: possible card/account number")
        if _SHARED_EMAIL_RE.search(raw):
            hits.append(f"{label}:{i}: email address found (strip personal contact details)")
        no_ipv4 = _IPV4_RE.sub("", raw)
        if W.PHONE_RE.search(no_ipv4):
            hits.append(f"{label}:{i}: phone-like number found (strip personal phone numbers)")
        if _LOCAL_HOME_RE.search(raw):
            hits.append(f"{label}:{i}: local home directory path found (use a repo-relative path)")
        if custom:
            low = raw.lower()
            for term in custom:
                if term and term in low:
                    hits.append(f"{label}:{i}: custom denylist term matched")
                    break

    if brain_dir is not None and brain_dir.is_dir():
        try:
            dnc_hits = find_dnc_hits(brain_dir, text)
        except (PeopleError, sqlite3.Error) as exc:
            hits.append(f"{label}: cannot check the do-not-contact list ({exc})")
        else:
            if dnc_hits:
                hits.append(f"{label}: do-not-contact identifier matched ({len(dnc_hits)} hit(s))")
    return list(dict.fromkeys(hits))


def _contains_user_quote(lines: list[str]) -> bool:
    """Detect single-line, multiline, or unquoted blockquotes attributed to User/me/myself."""
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        if line.startswith(">"):
            block = [line]
            j = i + 1
            while j < n and lines[j].startswith(">"):
                block.append(lines[j])
                j += 1
            if j < n and _BARE_USER_ATTR_RE.match(lines[j]):
                block.append(lines[j])
                j += 1
            stripped = [b.lstrip(">").strip() for b in block if b.lstrip(">").strip()]
            joined = " ".join(stripped)
            if _USER_QUOTE_RE.match(f"> {joined}") or _USER_ATTR_TAIL_RE.search(joined):
                return True
            if any(_USER_ATTR_TAIL_RE.search(s) for s in stripped):
                return True
            i = j
            continue
        if line.lower().startswith("quote:") and _USER_ATTR_TAIL_RE.search(line[6:].strip()):
            return True
        i += 1
    return False


def share_targets(text: str) -> list[str]:
    """An explicit audience for a reviewed case. Never infer one from paths, tags or prose."""
    prefix = "**Share with:**"
    lines = [line for line in text.splitlines() if line.lstrip().startswith(prefix)]
    if not lines:
        return []
    # The recall parser recognises fields only at column zero. Never interpret a
    # Markdown example as consent or discard an earlier limit during extraction.
    allowed = {"Share with", "Surface", "Memo text", "Call", "Context", "Limits",
               "Counterexample", "Read", "Did", "Cause", "Next time"}
    fields = set()
    for line in text.splitlines():
        if line.lstrip().startswith(("```", "~~~", ">")):
            raise ValueError("use house text without quotes or fenced examples for project sharing")
        match = re.match(r"^\s*\*\*([^*]+):\*\*", line)
        if line.lstrip().startswith("**"):
            if not match or match[1] not in allowed or match[1] in fields or not line.startswith("**"):
                raise ValueError("use each project field once, with its exact label at the start of the line")
            fields.add(match[1])
    names = [item.strip() for item in lines[0][len(prefix):].split(",")]
    if (len(lines) != 1 or len(set(names)) != len(names)
            or any(n in (".", "..") or not re.fullmatch(r"[A-Za-z0-9_.-]+", n) for n in names)):
        raise ValueError("use one **Share with:** line with distinct repository names, no paths or wildcards")
    return names


def check_repo_entry_text(
    text: str,
    *,
    label: str = "case",
    brain_dir: Path | None = None,
    require_read_label: bool = True,
) -> tuple[str | None, list[str], list[str]]:
    """Validate one shared repo case entry, enforcing voice-privacy, control-char, and leak checks."""
    cleaned = text.strip("\n")
    if not cleaned.strip():
        return None, [f"{label}: empty entry"], []
    ents = W.entries(cleaned)
    if len(ents) != 1:
        return None, [f"{label}: expected exactly one '### YYYY-MM-DD-slug · headline' entry (found {len(ents)})"], []

    eid, n, lines = ents[0]
    tag = eid or label
    probs = W.check_entry(eid, n, lines, require_read_label=require_read_label)
    probs += W.money(lines, tag, W.meta(lines))
    try:
        if share_targets(cleaned) and [l for l in lines if l.lstrip().startswith("quote:")] != ["quote: house text"]:
            probs.append(f"{tag}: use house text without quotes for project sharing")
    except ValueError as exc:
        probs.append(f"{tag}: {exc}")

    # Voice-privacy guard: never allow raw personal prompts ('— User') or private chat metadata in Git.
    if _contains_user_quote(lines):
        probs.append(
            f"{tag}: raw personal quote ('— User') is not allowed in shared repo case law; "
            "use 'quote: house text' or an intentionally reviewed team/PR quote"
        )
    for line in lines:
        if line.startswith("via: "):
            probs.append(f"{tag}: personal machine sync line ('via:') does not belong in shared repo case law")
        if line.startswith("by: "):
            parts = [p.strip() for p in line[len("by: "):].split(" · ")]
            if parts and parts[0].lower() == "agent":
                probs.append(f"{tag}: use 'by: team' (or a reviewer/PR label) instead of 'by: agent' in shared repo case law")
            for p in parts[1:]:
                k, _, v = p.partition(":")
                key, val = k.strip().lower(), v.strip()
                if key in ("app", "model"):
                    probs.append(f"{tag}: strip personal '{key}:' provenance from shared repo case law")
                if key == "source" and _CHAT_SOURCE_RE.search(val) and not _SHARED_REF_RE.search(val):
                    probs.append(
                        f"{tag}: private chat source ({val!r}) in shared repo case law; "
                        "cite a shared source (PR, issue, commit, doc, or dated team decision)"
                    )

    probs += _scan_shared_leaks(tag, cleaned, brain_dir=brain_dir)
    hard = [p for p in probs if "tolerated" not in p]
    warns = [p for p in probs if p not in hard]
    return eid, hard, warns


def remember_repo(
    cwd: str | Path | None,
    text: str,
    call: str,
    *,
    kind: str = "decision",
    topic: str = "general",
    read: str = "",
    source: str = "",
    author: str = "",
    memo: str = "",
    supersedes: str = "",
    dry_run: bool = False,
    money: str = "",
    did: str = "",
    cause: str = "",
    next_time: str = "",
    context: str = "",
    limits: str = "",
    counterexample: str = "",
    surface: str = "",
    share_with: list[str] | None = None,
    brain_dir: Path | None = None,
    require_existing_dir: bool = False,
) -> tuple[str, Path, list[str], list[str]]:
    """Write a voice-safe case file to <repo>/.khudi/cases/<id>.md."""
    root = find_repo_root(cwd)
    if root is None:
        raise AppendError("not inside a Git repository")
    kdir = root / REPO_DIRNAME
    if require_existing_dir and not kdir.is_dir():
        raise AppendError("no .khudi/ directory in this repository; run `khudi repo init` first")
    cases_dir = _safe_repo_write_target(root, CASES_DIRNAME)
    repo_name = canonical_repo_name(root)

    words = " ".join(text.splitlines()).strip()
    call_line = _flat(call)
    memo_line = _flat(memo)
    if not words and not call_line and not _flat(did):
        raise AppendError("give --call (or --did for a case without a standing instruction)")
    if not call_line or call_line == W.CASE_ONLY:
        if _flat(did):
            if supersedes.strip() or _flat(next_time):
                raise AppendError("give --call before replacing an entry or prescribing a next step")
            kind, call_line = "decision", W.CASE_ONLY
        else:
            call_line = _flat(words)
    if kind not in KINDS:
        raise AppendError(f"kind must be one of: {', '.join(KINDS)}")
    if author.strip() and _BAD_AUTHOR_RE.search(author):
        raise AppendError("--author cannot refer to 'User'/'me' in shared repo case law; name a team/PR or omit --author for house text")

    src_val = _flat(source) or f"team decision {datetime.date.today().isoformat()}"
    topics = [t for t in (re.sub(r"[^a-z0-9-]+", "-", x.strip().lower()).strip("-") for x in topic.split(",")) if t] or ["general"]
    tags = [*topics, "correction"] if _flat(did) and "correction" not in topics else topics
    slug = "-".join(re.findall(r"[a-z0-9]+", call_line.lower())[:6]) or "case"
    if call_line == W.CASE_ONLY:
        slug = "case-" + secrets.token_hex(6)
    base = f"{datetime.date.today().isoformat()}-{slug}"
    title = call_line if len(call_line) <= 70 else call_line[:67].rsplit(" ", 1)[0] + "..."

    existing = {p.stem for p in cases_dir.glob("*.md")} if cases_dir.is_dir() else set()
    eid = base
    for n in range(2, 50):
        if eid not in existing:
            break
        eid = f"{base}-{n}"
    if eid in existing:
        eid = f"{base}-{secrets.token_hex(3)}"

    lines = [
        f"### {eid} · {title}",
        f"meta: {kind} · task: {', '.join(topics)} · scope: repo/{repo_name} · lanes: all · tags: {', '.join(tags)} · people: — · status: active{' · money: ' + _flat(money) if money.strip() else ''}",
        f"by: team · source: {src_val} · supersedes: {supersedes.strip() or '—'}",
    ]
    if author.strip():
        lines.append(f'> "{words or call_line}" — {_flat(author)}')
    else:
        lines.append("quote: house text")
        if memo_line:
            lines.append(f"**Memo text:** {memo_line}")
    lines.append(f"**Call:** {call_line}")
    if share_with:
        if any(not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+", name) for name in share_with):
            raise AppendError("give one repository name per --share-with, no paths or wildcards")
        lines.append("**Share with:** " + ", ".join(share_with))
    for label, val in (("Surface", surface), ("Context", context), ("Limits", limits), ("Counterexample", counterexample)):
        if _flat(val):
            lines.append(f"**{label}:** {_flat(val)}")
    if any(_flat(x) for x in (read, did, cause, next_time)):
        lines.append(f"**Read:** *Agent's read — interpretation, not the team's words.* {_flat(read)}".rstrip())
    for label, val in (("Did", did), ("Cause", cause), ("Next time", next_time)):
        if _flat(val):
            lines.append(f"**{label}:** {_flat(val)}")

    entry_text = "\n".join(lines) + "\n"
    _, hard, warns = check_repo_entry_text(entry_text, label=eid, brain_dir=brain_dir)
    if hard:
        raise AppendError("; ".join(hard))

    target = _safe_repo_write_target(root, CASES_DIRNAME, f"{eid}.md")
    if supersedes.strip():
        res = supersede_repo_case(root, supersedes.strip(), replacement_entry=entry_text, dry_run=dry_run, brain_dir=brain_dir)
        return eid, target, list(dict.fromkeys([*warns, *res["warnings"]])), [res["superseded_id"]]

    if not dry_run:
        if not kdir.exists():
            init_repo(root)
        cases_dir.mkdir(parents=True, exist_ok=True)
        if target.exists():
            raise AppendError(f"case file already exists: {target}")
        atomic_write(target, entry_text, private=False)
    return eid, target, warns, []


def supersede_repo_case(
    cwd: str | Path | None,
    target_id: str,
    *,
    replacement_entry: str | None = None,
    dry_run: bool = False,
    brain_dir: Path | None = None,
) -> dict:
    """Flip status: active -> status: superseded in .khudi/cases/<target_id>.md, optionally adding its replacement."""
    tid = target_id.strip()
    if not tid or "/" in tid or "\\" in tid or ".." in tid or not W.CITE.fullmatch(tid):
        raise AppendError(f"invalid repo case id: {tid!r} (expected YYYY-MM-DD-slug)")
    found = find_repo_khudi(cwd)
    if found is None:
        raise AppendError("no .khudi/ directory found in this Git repository")
    root, _ = found
    cases_dir = _safe_repo_write_target(root, CASES_DIRNAME)
    old_file = _safe_repo_write_target(root, CASES_DIRNAME, f"{tid}.md")
    if not old_file.is_file() or not _is_within(old_file, cases_dir):
        raise AppendError(f"unknown repo case id: {tid}")

    rep_eid: str | None = None
    rep_warns: list[str] = []
    rep_cleaned = (replacement_entry or "").strip("\n")
    if rep_cleaned.strip():
        rep_eid, hard, rep_warns = check_repo_entry_text(rep_cleaned, label="replacement", brain_dir=brain_dir)
        if hard:
            raise AppendError("; ".join(hard))
        assert rep_eid is not None
        if tid not in W.supersedes(rep_cleaned.splitlines()):
            raise AppendError(f"replacement entry 'by:' line must cite 'supersedes: {tid}'")
        rep_target = _safe_repo_write_target(root, CASES_DIRNAME, f"{rep_eid}.md")
        if rep_target.exists():
            raise AppendError(f"replacement id {rep_eid} already exists in {cases_dir}")
    else:
        rep_target = None

    raw_old = old_file.read_text(encoding="utf-8", errors="replace")
    old_lines = raw_old.splitlines()
    flipped = False
    for idx, line in enumerate(old_lines):
        if line.startswith("meta: "):
            if re.search(r"\bstatus:\s*superseded\b", line):
                raise AppendError(f"{tid} is already status: superseded")
            if re.search(r"\bstatus:\s*active\b", line):
                old_lines[idx] = re.sub(r"\bstatus:\s*active\b", "status: superseded", line, count=1)
            else:
                old_lines[idx] = line.rstrip() + " · status: superseded"
            flipped = True
            break
    if not flipped:
        raise AppendError(f"could not locate active meta: line in {old_file}")

    new_old_text = "\n".join(old_lines) + "\n"
    if not dry_run:
        atomic_write(old_file, new_old_text, private=False)
        if rep_target is not None:
            atomic_write(rep_target, rep_cleaned + "\n", private=False)
    return {
        "superseded_id": tid,
        "replacement_id": rep_eid,
        "replacement_path": str(rep_target) if rep_target else None,
        "warnings": rep_warns,
        "dry_run": dry_run,
    }


def append_repo_entry(
    cwd: str | Path | None,
    text: str,
    *,
    dry_run: bool = False,
    brain_dir: Path | None = None,
    require_existing_dir: bool = False,
) -> tuple[str, Path, list[str], list[str]]:
    """Validate and write one complete Two-Voice Markdown entry to <repo>/.khudi/cases/<id>.md."""
    root = find_repo_root(cwd)
    if root is None:
        raise AppendError("not inside a Git repository")
    kdir = root / REPO_DIRNAME
    if require_existing_dir and not kdir.is_dir():
        raise AppendError("no .khudi/ directory in this repository; run `khudi repo init` first")
    cases_dir = _safe_repo_write_target(root, CASES_DIRNAME)
    cleaned = text.strip("\n")
    eid, hard, warns = check_repo_entry_text(cleaned, label="entry", brain_dir=brain_dir, require_read_label=True)
    if hard or not eid:
        raise AppendError("; ".join(hard) if hard else "invalid repo entry")
    sups = W.supersedes(cleaned.splitlines())
    target = _safe_repo_write_target(root, CASES_DIRNAME, f"{eid}.md")
    if target.exists():
        raise AppendError(f"repo case already exists: {target}")
    if sups:
        if len(sups) != 1:
            raise AppendError("supersede one repo case at a time")
        res = supersede_repo_case(root, sups[0], replacement_entry=cleaned, dry_run=dry_run, brain_dir=brain_dir)
        return eid, target, list(dict.fromkeys([*warns, *res["warnings"]])), [res["superseded_id"]]
    if not dry_run:
        if not kdir.exists():
            init_repo(root)
        cases_dir.mkdir(parents=True, exist_ok=True)
        atomic_write(target, cleaned + "\n", private=False)
    return eid, target, warns, []


def _sanitize_for_repo(
    lines: list[str],
    repo_name: str,
    existing_repo_ids: set[str],
    *,
    source: str = "",
    keep_quote: bool = False,
    author: str = "",
) -> tuple[str, list[str]]:
    """Strip personal voice, private chat metadata, non-repo supersedes, and people tags."""
    notes: list[str] = []
    if keep_quote:
        if not author.strip() or _BAD_AUTHOR_RE.search(author):
            raise RepoError("--keep-quote requires --author with a real team/person/PR label (never 'User'/'me')")

    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("via: "):
            i += 1
            continue
        if line.startswith("meta: "):
            parts = [p.strip() for p in line[len("meta: "):].split(" · ")]
            rebuilt: list[str] = [parts[0]]
            seen_scope = False
            for p in parts[1:]:
                k, sep, _ = p.partition(":")
                key = k.strip()
                if not sep:
                    rebuilt.append(p)
                elif key == "scope":
                    rebuilt.append(f"scope: repo/{repo_name}")
                    seen_scope = True
                elif key == "people":
                    rebuilt.append("people: —")
                else:
                    rebuilt.append(p)
            if not seen_scope:
                rebuilt.insert(2, f"scope: repo/{repo_name}")
            out.append("meta: " + " · ".join(rebuilt))
            i += 1
            continue
        if line.startswith("by: "):
            parts = [p.strip() for p in line[len("by: "):].split(" · ")]
            raw_sup = "—"
            cur_src = ""
            for p in parts:
                k, _, v = p.partition(":")
                key = k.strip().lower()
                if key == "supersedes":
                    raw_sup = v.strip() or "—"
                elif key == "source":
                    cur_src = v.strip()
            # Keep supersedes only for IDs that actually exist in this repo's .khudi/cases/.
            kept_sups = [tid for tid in W.supersedes([line]) if tid in existing_repo_ids]
            if raw_sup not in ("", "—") and not kept_sups:
                sup_val = "—"
                notes.append("cleared personal supersedes: target(s) not present in .khudi/cases/")
            else:
                sup_val = ", ".join(kept_sups) if kept_sups else "—"
            chosen_src = _flat(source)
            if not chosen_src:
                if cur_src and (not _CHAT_SOURCE_RE.search(cur_src) or _SHARED_REF_RE.search(cur_src)):
                    chosen_src = cur_src
                else:
                    chosen_src = f"team decision {datetime.date.today().isoformat()}"
                    notes.append("replaced private chat source with dated team decision; edit source: with a PR or doc link if helpful")
            out.append(f"by: team · source: {chosen_src} · supersedes: {sup_val}")
            i += 1
            continue
        if line.startswith(">"):
            # Collect a single-line or multiline blockquote together (including a bare trailing attribution line).
            q_block = [line]
            j = i + 1
            while j < len(lines) and lines[j].startswith(">"):
                q_block.append(lines[j])
                j += 1
            if j < len(lines) and _BARE_USER_ATTR_RE.match(lines[j]):
                q_block.append(lines[j])
                j += 1
            if _contains_user_quote(q_block):
                if keep_quote:
                    joined = " ".join(l.lstrip(">").strip() for l in q_block if l.lstrip(">").strip())
                    q_body = _USER_ATTR_TAIL_RE.sub("", joined).strip().strip('"“”')
                    out.append(f'> "{q_body}" — {_flat(author)}')
                else:
                    out.append("quote: house text")
                    notes.append("stripped raw personal quote ('— User') and replaced with 'quote: house text'")
            else:
                out.extend(q_block)
            i = j
            continue
        if line.startswith("**Read:**"):
            rest = line[len("**Read:**"):].strip()
            if W.READ_LABEL.search(line):
                out.append(re.sub(r"not the user's words", "not the team's words", line, flags=re.I))
            else:
                out.append(f"**Read:** *Agent's read — interpretation, not the team's words.* {rest}".rstrip())
                notes.append("added required interpretation label to **Read:**")
            i += 1
            continue
        out.append(line)
        i += 1
    return "\n".join(out).rstrip() + "\n", notes


def list_shareable_entries(brain_dir: Path, cwd: str | Path | None = None) -> dict:
    """List active personal log.md entries scoped to this repository that are not in .khudi/cases/ yet."""
    root = find_repo_root(cwd)
    if root is None:
        raise RepoError("not inside a Git repository")
    rname = canonical_repo_name(root)
    scope = f"repo/{rname}"
    log_path = brain_dir / "log.md"
    if not log_path.is_file():
        return {"repo_name": rname, "scope": scope, "candidates": []}
    cases_dir = root / REPO_DIRNAME / CASES_DIRNAME
    already = {p.stem for p in cases_dir.glob("*.md")} if cases_dir.is_dir() else set()
    raw = log_path.read_text(encoding="utf-8", errors="replace")
    ents = W.entries(raw)
    imp = W.implicit_superseded(ents, W.known_ids(raw))
    candidates: list[dict[str, object]] = []
    for eid, _, lines in ents:
        if not eid or eid in already or eid.startswith("2026-01-01-starter-"):
            continue
        m = W.meta(lines) or {}
        st = m.get("status", "")
        if st == "superseded" or (eid in imp and not st):
            continue
        entry_scope = (m.get("scope") or m.get("project") or m.get("workspace") or "global").strip() or "global"
        if entry_scope != scope:
            continue
        call = next((l[len("**Call:**"):].strip() for l in lines if l.startswith("**Call:**")), "")
        if not call:
            _, _, call = lines[0][4:].partition(" · ")
        tasks = [x.strip() for x in (m.get("task") or "").split(",") if x.strip() and x.strip() != "—"]
        candidates.append({"id": eid, "kind": m.get("type", ""), "date": eid[:10], "tasks": tasks, "call": call})
    candidates.reverse()
    return {"repo_name": rname, "scope": scope, "candidates": candidates}


def share_entry(
    brain_dir: Path,
    entry_id: str,
    cwd: str | Path | None = None,
    *,
    source: str = "",
    keep_quote: bool = False,
    author: str = "",
    dry_run: bool = False,
) -> dict:
    """Share one active personal log entry into <repo>/.khudi/cases/<id>.md with personal voice stripped by default."""
    eid = entry_id.strip()
    if not eid or "/" in eid or "\\" in eid or ".." in eid or not W.CITE.fullmatch(eid):
        raise RepoError(f"invalid entry_id: {eid!r}")
    log_path = brain_dir / "log.md"
    if not log_path.is_file():
        raise RepoError(f"personal log.md not found at {log_path}")
    root = find_repo_root(cwd)
    if root is None:
        raise RepoError("not inside a Git repository")
    kdir = root / REPO_DIRNAME
    try:
        cases_dir = _safe_repo_write_target(root, CASES_DIRNAME)
        target = _safe_repo_write_target(root, CASES_DIRNAME, f"{eid}.md")
    except AppendError as exc:
        raise RepoError(str(exc)) from exc

    raw_log = log_path.read_text(encoding="utf-8", errors="replace")
    ents = W.entries(raw_log)
    imp = W.implicit_superseded(ents, W.known_ids(raw_log))
    match = next((lines for cand_id, _, lines in ents if cand_id == eid), None)
    if match is None:
        raise RepoError(f"entry '{eid}' not found in {log_path}")
    m = W.meta(match) or {}
    if m.get("status") == "superseded" or (eid in imp and not m.get("status")):
        raise RepoError(f"entry '{eid}' is already superseded in your personal log; share its active replacement instead")

    existing_ids = {p.stem for p in cases_dir.glob("*.md")} if cases_dir.is_dir() else set()
    rname = canonical_repo_name(root)
    sanitized, notes = _sanitize_for_repo(
        match, rname, existing_ids, source=source, keep_quote=keep_quote, author=author
    )
    checked_id, hard, warns = check_repo_entry_text(sanitized, label=eid, brain_dir=brain_dir, require_read_label=True)
    if hard:
        raise RepoError("; ".join(hard))

    if target.exists():
        raise RepoError(f"repo case already exists: {target}")

    # If the shared entry supersedes any active case(s) already in .khudi/cases/, flip them atomically so lint --repo stays clean.
    sup_updates: list[tuple[str, Path, str]] = []
    for tid in W.supersedes(sanitized.splitlines()):
        try:
            tpath = _safe_repo_write_target(root, CASES_DIRNAME, f"{tid}.md")
        except AppendError as exc:
            raise RepoError(str(exc)) from exc
        if not tpath.is_file():
            continue
        ttext = tpath.read_text(encoding="utf-8", errors="replace")
        tents = W.entries(ttext)
        if len(tents) != 1:
            continue
        tm = W.meta(tents[0][2]) or {}
        if tm.get("status") == "superseded":
            continue
        tlines = ttext.splitlines()
        new_lines = [
            re.sub(r"status:\s*\S+", "status: superseded", ln, count=1) if ln.startswith("meta: ") else ln
            for ln in tlines
        ]
        sup_updates.append((tid, tpath, "\n".join(new_lines).rstrip() + "\n"))

    if sup_updates:
        tids = ", ".join(tid for tid, _, _ in sup_updates)
        notes.append(
            f"{'would mark' if dry_run else 'marked'} existing repo case(s) status: superseded: {tids}"
        )

    if not dry_run:
        if not kdir.exists():
            init_repo(root)
        cases_dir.mkdir(parents=True, exist_ok=True)
        atomic_write(target, sanitized, private=False)
        for _, tpath, updated in sup_updates:
            atomic_write(tpath, updated, private=False)
    return {
        "entry_id": checked_id or eid,
        "path": str(target),
        "content": sanitized,
        "notes": notes,
        "warnings": warns,
        "dry_run": dry_run,
    }


def lint_repo(cwd: str | Path | None = None, *, brain_dir: Path | None = None) -> tuple[list[str], dict[str, dict]]:
    """Validate <repo>/.khudi/ standalone (safe for CI with no ~/.khudi/ brain present)."""
    found = find_repo_khudi(cwd)
    if found is None:
        root = find_repo_root(cwd)
        if root is not None and (root / REPO_DIRNAME).is_symlink():
            return [f"{REPO_DIRNAME}: symlinks are not allowed for repo case law"], {}
        return [f"no {REPO_DIRNAME}/ directory found in this Git repository"], {}

    issues, ids, _ = _lint_snapshot(*found, brain_dir=brain_dir)
    return issues, ids


def _lint_snapshot(root: Path, kdir: Path, *, brain_dir: Path | None) -> tuple[list[str], dict, dict[str, str]]:
    """Return the exact contents checked so a trust preview need never reopen the files."""
    rname = canonical_repo_name(root)
    w: list[str] = []

    if schema_err := _manifest_schema_error(kdir):
        w.append(schema_err)

    for bad_name in sorted(UNSUPPORTED_REPO_FILES):
        bp = kdir / bad_name
        if bp.exists() or bp.is_symlink():
            w.append(f"{REPO_DIRNAME}/{bad_name}: not loaded in per-repo mode (personal principles, tool profiles, and databases stay in ~/.khudi/)")
    for bad_dir in sorted(UNSUPPORTED_REPO_DIRS):
        bd = kdir / bad_dir
        if bd.exists() or bd.is_symlink():
            w.append(f"{REPO_DIRNAME}/{bad_dir}/: not loaded in per-repo mode v1 (use a Khudi layer for shared skills and tools)")

    cases_dir = kdir / CASES_DIRNAME
    ids: dict[str, dict] = {}
    sup_links: list[tuple[str, list[str]]] = []
    contents: dict[str, str] = {}
    if cases_dir.is_symlink():
        w.append(f"{REPO_DIRNAME}/{CASES_DIRNAME}: symlinks are not allowed")
    elif cases_dir.is_dir():
        md_files = sorted(cases_dir.glob("*.md"))
        if len(md_files) > MAX_REPO_FILES:
            w.append(f"{REPO_DIRNAME}/{CASES_DIRNAME}: {len(md_files)} case files exceed limit ({MAX_REPO_FILES})")
        for p in md_files[:MAX_REPO_FILES]:
            rel = f"{REPO_DIRNAME}/{CASES_DIRNAME}/{p.name}"
            if p.is_symlink() or not _is_within(p, kdir):
                w.append(f"{rel}: symlink or path outside repo")
                continue
            raw_bytes = _read_bounded_bytes(p, MAX_CASE_BYTES)
            if raw_bytes is None:
                w.append(f"{rel}: not a readable regular file or exceeds limit ({MAX_CASE_BYTES} bytes)")
                continue
            try:
                txt = raw_bytes.decode("utf-8")
            except UnicodeDecodeError as exc:
                w.append(f"{rel}: invalid UTF-8 ({exc})")
                txt = raw_bytes.decode("utf-8", errors="replace")
            contents[f"{CASES_DIRNAME}/{p.name}"] = txt
            eid, hard, warns = check_repo_entry_text(txt, label=rel, brain_dir=brain_dir, require_read_label=True)
            w.extend(hard)
            w.extend(warns)
            if eid:
                if p.stem != eid:
                    w.append(f"{rel}: filename stem '{p.stem}' must match entry id '{eid}'")
                if eid in ids:
                    w.append(f"{rel}: duplicate id '{eid}'")
                else:
                    ents = W.entries(txt)
                    lines = ents[0][2]
                    m = dict(W.meta(lines) or {})
                    ids[eid] = m
                    sup_links.append((eid, W.supersedes(lines)))

    for eid, sups in sup_links:
        for t in sups:
            if t not in ids:
                w.append(f"{eid}: supersedes unknown repo case id {t}")
            elif ids[t].get("status") != "superseded":
                w.append(f"{eid}: supersedes {t}, but {t} is not status: superseded")

    pb = kdir / PLAYBOOKS_FILENAME
    cited_in_pb: set[str] = set()
    if pb.exists() or pb.is_symlink():
        rel_pb = f"{REPO_DIRNAME}/{PLAYBOOKS_FILENAME}"
        if pb.is_symlink() or not _is_within(pb, kdir):
            w.append(f"{rel_pb}: symlink or path outside repo")
        else:
            raw_pb = _read_bounded_bytes(pb, MAX_PLAYBOOK_BYTES)
            if raw_pb is None:
                w.append(f"{rel_pb}: not a readable regular file or exceeds limit ({MAX_PLAYBOOK_BYTES} bytes)")
            else:
                try:
                    ptxt = raw_pb.decode("utf-8")
                except UnicodeDecodeError as exc:
                    w.append(f"{rel_pb}: invalid UTF-8 ({exc})")
                    ptxt = raw_pb.decode("utf-8", errors="replace")
                contents[PLAYBOOKS_FILENAME] = ptxt
                pb_lines = ptxt.replace("\r\n", "\n").split("\n")
                if _contains_user_quote(pb_lines):
                    w.append(f"{rel_pb}: raw personal quote ('— User') is not allowed in shared repo playbooks")
                seen_slugs: set[str] = set()
                seen_h1 = False
                in_section = False
                for i, line in enumerate(pb_lines, 1):
                    s = line.strip()
                    if not s:
                        continue
                    if _SPOOFED_HEADER_RE.match(s):
                        w.append(f"{rel_pb}:{i}: line mimics a reserved Khudi section header")
                    if line.startswith("## "):
                        in_section = True
                        slug = re.sub(r"[^a-z0-9-]+", "-", line[3:].strip().lower()).strip("-")
                        if slug in seen_slugs:
                            w.append(f"{rel_pb}:{i}: duplicate topic heading slug '{slug}'")
                        seen_slugs.add(slug)
                        continue
                    if not in_section:
                        if line.startswith("# ") and not line.startswith("## ") and not seen_h1:
                            seen_h1 = True
                            continue
                        w.append(f"{rel_pb}:{i}: unexpected content before first '## <topic>' section")
                        continue
                    if not line.startswith("- "):
                        w.append(f"{rel_pb}:{i}: playbook section entries must be '- ' bullets citing case IDs")
                    else:
                        cited_in_pb.update(W.CITE.findall(line))
                for i, line in W.cited_lines("playbooks.md", ptxt):
                    cs = W.CITE.findall(line)
                    if not any(c in ids for c in cs):
                        w.append(f"{rel_pb}:{i}: line cites no id that exists in {REPO_DIRNAME}/{CASES_DIRNAME}/")
                    for c in cs:
                        if ids.get(c, {}).get("status") == "superseded" and not re.search(rf"overrules:[^)]*\b{re.escape(c)}\b", line):
                            w.append(f"{rel_pb}:{i}: cites superseded {c} without overrules:")
                for sec, slines in W.sections(ptxt).items():
                    if len(slines) > W.L1_MAX:
                        w.append(f"{rel_pb} § {sec}: {len(slines)} lines (cap {W.L1_MAX}); keep older detail in {CASES_DIRNAME}/")
                for c in sorted(cited_in_pb):
                    if c not in ids:
                        w.append(f"{rel_pb}: cites {c}, which is not in {REPO_DIRNAME}/{CASES_DIRNAME}/")
                w.extend(_scan_shared_leaks(rel_pb, ptxt, brain_dir=brain_dir))

    # Measure opening-budget pressure only on uncited active standing cases so folding into playbooks.md resolves it!
    uncited_contents = {
        rel: txt
        for rel, txt in contents.items()
        if rel == PLAYBOOKS_FILENAME or Path(rel).stem not in cited_in_pb
    }
    if any(rel.startswith(f"{CASES_DIRNAME}/") for rel in uncited_contents):
        core_block, _, _ = build_repo_core(uncited_contents, rname, budget_bytes=REPO_CORE_BUDGET_BYTES, khudi_dir=kdir)
        if "more project case(s) not listed" in core_block:
            w.append(
                f"{REPO_DIRNAME}: uncited active standing cases exceed the {REPO_CORE_BUDGET_BYTES}-byte opening budget; "
                f"fold related cases into {PLAYBOOKS_FILENAME} or supersede obsolete ones"
            )

    return w, ids, contents


def safe_inspect_repo(cwd: str | Path | None = None) -> RepoTrustState | None:
    """Inspect repo trust without raising; surfaces registry errors as an untrusted warning notice."""
    found = find_repo_khudi(cwd)
    if found is None:
        return None
    root, kdir = found
    try:
        return inspect_repo_trust(root)
    except (RepoError, OSError) as exc:
        rname = canonical_repo_name(root)
        rid = repo_identity(root)
        return RepoTrustState(
            repo_root=root,
            khudi_dir=kdir,
            repo_name=rname,
            repo_id=rid,
            scope=f"repo/{rname}",
            trusted=False,
            mode="error",
            notice=f"[khudi] Could not read local repo trust registry ({exc}); .khudi/ in repo/{rname} was not loaded.",
            notice_key=f"{rid}:err:{exc}",
        )


def scoped_personal_exclusions(brain_dir: Path, repo_all_ids: set[str], repo_scope: str) -> set[str]:
    """Return ONLY repo case IDs whose personal log.md entry is scoped to this exact repo.

    Never lets a repo case ID suppress a user's `scope: global` personal safety/privacy rule!
    """
    if not repo_all_ids or not brain_dir.is_dir():
        return set()
    log_path = brain_dir / "log.md"
    if not log_path.is_file():
        return set()
    out: set[str] = set()
    for eid, _, lines in W.entries(log_path.read_text(encoding="utf-8", errors="replace")):
        if eid not in repo_all_ids:
            continue
        m = W.meta(lines) or {}
        own_scope = (m.get("scope") or m.get("project") or m.get("workspace") or "global").strip() or "global"
        if own_scope == repo_scope:
            out.add(eid)
    return out


def repo_case_ids(state: RepoTrustState | None) -> set[str]:
    """Fast ID extraction for trusted repo cases without building the full core block."""
    if not state or not state.trusted or not state.approved_contents:
        return set()
    _, _, ids = load_repo_objects(state.approved_contents, state.repo_name, khudi_dir=state.khudi_dir)
    return ids


def combined_core(
    brain_dir: Path,
    *,
    scope: str | None = None,
    state: RepoTrustState | None = None,
) -> tuple[str, set[str], set[str]]:
    """Build personal + trusted repo opening block within the 8 KB inline ceiling.

    Returns (combined_text, shown_ids, personal_exclude_ids).
    """
    repo_block = ""
    repo_shown: set[str] = set()
    personal_excl: set[str] = set()
    dnc_broken = bool(brain_dir.is_dir() and people_problem(brain_dir))
    if state and state.trusted and state.approved_contents and not dnc_broken:
        try:
            repo_block, repo_shown, repo_all_ids = build_repo_core(
                state.approved_contents,
                state.repo_name,
                budget_bytes=REPO_CORE_BUDGET_BYTES,
                khudi_dir=state.khudi_dir,
            )
            personal_excl = scoped_personal_exclusions(brain_dir, repo_all_ids, state.scope)
        except Exception:  # noqa: BLE001 — repo error must never break personal memory
            repo_block = ""
            repo_shown = set()
            personal_excl = set()
    p_budget = PERSONAL_WITH_REPO_BUDGET_BYTES if repo_block else CORE_BUDGET_BYTES
    personal_block, personal_shown = build_core(
        brain_dir,
        scope=scope,
        budget_bytes=p_budget,
        exclude_ids=personal_excl or None,
    )
    parts = [x for x in (personal_block, repo_block) if x]
    return "\n\n".join(parts), personal_shown | repo_shown, personal_excl


def open_repo_store(state: RepoTrustState) -> SQLiteFTSStore:
    """Open (or transparently rebuild on corruption) the isolated per-worktree SQLite cache."""
    db = repo_db_path(state.repo_id, state.repo_root)
    try:
        rstore = SQLiteFTSStore(db)
        sync_repo_store(rstore, state.approved_contents, state.repo_name, khudi_dir=state.khudi_dir)
        return rstore
    except sqlite3.Error:
        for suffix in ("", "-wal", "-shm"):
            Path(f"{db}{suffix}").unlink(missing_ok=True)
        try:
            rstore = SQLiteFTSStore(db)
            sync_repo_store(rstore, state.approved_contents, state.repo_name, khudi_dir=state.khudi_dir)
            return rstore
        except sqlite3.Error:
            rstore = SQLiteFTSStore(":memory:")
            sync_repo_store(rstore, state.approved_contents, state.repo_name, khudi_dir=state.khudi_dir)
            return rstore


def recall_repo(
    state: RepoTrustState | None,
    prompt: str,
    session: dict,
    *,
    brain_dir: Path | None,
    limit: int,
    task: str | None = None,
    damped=(),
    hook: bool = False,
    budget_bytes: int = RECALL_TOTAL_BUDGET_BYTES,
) -> tuple[str, list[str], str]:
    """Query the isolated per-worktree SQLite index using verified snapshots only, honouring DNC."""
    if not state or not state.trusted or not state.approved_contents or limit <= 0:
        return "", [], ""
    try:
        rstore = open_repo_store(state)
    except Exception:  # noqa: BLE001 — repo cache issue must never break personal memory
        return "", [], ""
    try:
        text, shown, focus = run_recall(
            rstore,
            brain_dir,
            prompt,
            session,
            scope=state.scope,
            limit=limit,
            task=task,
            damped=damped,
            hook=hook,
            budget_bytes=budget_bytes,
            header=f"Khudi repo recall (shared project case law, {state.scope}):\n",
        )
    except sqlite3.Error:
        return "", [], ""
    finally:
        rstore.close()
    if not shown:
        return "", [], ""
    return text, shown, focus


def run_dual_recall(
    personal_store: SQLiteFTSStore,
    brain_dir: Path,
    repo_state: RepoTrustState | None,
    prompt: str,
    session: dict,
    *,
    scope: str,
    limit: int,
    task: str | None = None,
    disabled=(),
    damped=(),
    hook: bool = False,
    personal_exclude_ids: set[str] | None = None,
    project_roots: list[Path] | None = None,
) -> tuple[str, list[str], str]:
    """Recall from the two local indexes, then check for approved project examples."""
    from .project_recall import with_example

    result = _local_recall(
        personal_store, brain_dir, repo_state, prompt, session, scope=scope, limit=limit,
        task=task, disabled=disabled, damped=damped, hook=hook, personal_exclude_ids=personal_exclude_ids,
    )
    return with_example(result, repo_state, brain_dir, prompt, session, limit=limit, task=task,
                        roots=project_roots, damped=damped, hook=hook)


def _local_recall(
    personal_store: SQLiteFTSStore,
    brain_dir: Path,
    repo_state: RepoTrustState | None,
    prompt: str,
    session: dict,
    *,
    scope: str,
    limit: int,
    task: str | None = None,
    disabled=(),
    damped=(),
    hook: bool = False,
    personal_exclude_ids: set[str] | None = None,
) -> tuple[str, list[str], str]:
    """Recall personal + trusted repo evidence within one shared limit and 1,536-byte lookup budget."""
    has_repo = bool(repo_state and repo_state.trusted and repo_state.approved_contents)
    if not has_repo:
        return run_recall(
            personal_store,
            brain_dir,
            prompt,
            session,
            scope=scope,
            limit=limit,
            task=task,
            disabled=disabled,
            damped=damped,
            hook=hook,
            exclude_ids=personal_exclude_ids or None,
            budget_bytes=RECALL_TOTAL_BUDGET_BYTES,
        )

    # Probe repo first when trusted so we know whether to split the shared 1,536 B / limit budget.
    r_full, r_shown_full, r_focus = recall_repo(
        repo_state,
        prompt,
        session,
        brain_dir=brain_dir,
        limit=limit,
        task=task,
        damped=damped,
        hook=hook,
        budget_bytes=RECALL_TOTAL_BUDGET_BYTES,
    )
    if not r_shown_full:
        return run_recall(
            personal_store,
            brain_dir,
            prompt,
            session,
            scope=scope,
            limit=limit,
            task=task,
            disabled=disabled,
            damped=damped,
            hook=hook,
            exclude_ids=personal_exclude_ids or None,
            budget_bytes=RECALL_TOTAL_BUDGET_BYTES,
        )

    p_limit = max(1, (limit + 1) // 2)
    r_limit = max(1, limit - p_limit) if limit > 1 else 1
    p_out, p_shown, p_focus = run_recall(
        personal_store,
        brain_dir,
        prompt,
        session,
        scope=scope,
        limit=p_limit,
        task=task,
        disabled=disabled,
        damped=damped,
        hook=hook,
        exclude_ids=personal_exclude_ids or None,
        budget_bytes=RECALL_SPLIT_PERSONAL_BYTES,
    )
    if not p_shown:
        return r_full, r_shown_full, r_focus

    rem = limit - len(p_shown)
    if rem <= 0:
        return p_out, p_shown, p_focus

    # Both matched: re-format repo within the remaining slice so total stays <= 1,536 B and <= limit.
    r_budget = max(320, RECALL_TOTAL_BUDGET_BYTES - len(p_out.encode("utf-8")) - 2)
    r_out, r_shown, r_focus2 = recall_repo(
        repo_state,
        prompt,
        session,
        brain_dir=brain_dir,
        limit=rem,
        task=task,
        damped=damped,
        hook=hook,
        budget_bytes=min(RECALL_SPLIT_REPO_BYTES, r_budget),
    )
    if r_shown:
        return f"{p_out.rstrip()}\n\n{r_out}", list(dict.fromkeys([*p_shown, *r_shown])), p_focus or r_focus2
    return p_out, p_shown, p_focus
