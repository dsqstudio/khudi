"""Read selected case revisions from one reviewed source into a named Git worktree."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import secrets
import shlex
import sqlite3
import stat
import sys
from pathlib import Path

from . import repo, wisdoms
from .config import resolve_paths
from .people import PeopleError, scrub_dnc_text

# Reserved registry key. Ordinary repo trust keys are hex. No case text goes here.
_LINKS = "project_links"
_MARKER = "khudi-project-id"
_ERRORS = (repo.RepoError, PeopleError, sqlite3.Error, OSError, ValueError, RuntimeError, KeyError, TypeError, AttributeError)


def prune_links(registry: dict, rid: str, approved: dict | None = None) -> None:
    """Called under the repo lock. Revoking either end must also revoke the link."""
    links = registry.get(_LINKS)
    if not isinstance(links, dict):
        registry.pop(_LINKS, None)
        return
    for root, link in list(links.items()):
        if not isinstance(link, dict) or not isinstance(link.get("pins"), dict):
            del links[root]
        elif approved is None and rid in (link.get("member_id"), link.get("source_id")):
            del links[root]
        elif rid == link.get("source_id") and approved is not None:
            # A withdrawn revision must not return if someone restores an old file later.
            if link.get("workspace"):
                # Keep only the fingerprints for the next review. Recall reads pins alone.
                link.setdefault("withdrawn", {}).update(
                    {path: digest for path, digest in link["pins"].items() if approved.get(path) != digest})
            link["pins"] = {path: digest for path, digest in link["pins"].items()
                            if isinstance(digest, str) and approved.get(path) == digest}


def _marker(root: Path, *, create: bool = False) -> str:
    """Keep a random worktree identity outside Git's tracked files, even after inode reuse."""
    common = repo.git_common_dir(root)
    admin = root / ".git"
    if common == root or common.resolve(strict=True) != common:
        raise repo.RepoError("Cannot verify Git administration directory.")
    if admin != common:
        # git_common_dir verified the two-way worktree pointers. Only accept a direct
        # child of the real worktrees directory, never an alias into another tree.
        pointer = admin.read_text(encoding="utf-8").strip()
        if not pointer.startswith("gitdir:") or "\n" in pointer:
            raise repo.RepoError("Invalid Git worktree pointer.")
        raw = pointer[len("gitdir:"):]
        admin = (root / raw.strip()).resolve(strict=True)
        if admin.parent != common / "worktrees":
            raise repo.RepoError("Invalid Git worktree directory.")
    return _admin_marker(admin, _MARKER, create=create)


def _admin_marker(admin: Path, name: str, *, create: bool = False) -> str:
    directory = os.open(admin, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        if create:
            value = secrets.token_hex(32)
            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
            with os.fdopen(os.open(name, flags, 0o600, dir_fd=directory), "w", encoding="ascii") as f:
                f.write(value)
            return value
        try:
            fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        except FileNotFoundError:
            return ""
        try:
            st = os.fstat(fd)
            if (not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or st.st_uid != os.getuid()
                    or st.st_mode & 0o077):
                raise repo.RepoError("Unsafe Khudi worktree marker.")
            value = os.read(fd, 65).decode("ascii")
            if not re.fullmatch("[0-9a-f]{64}", value):
                raise repo.RepoError("Invalid Khudi worktree marker.")
            return value
        finally:
            os.close(fd)
    finally:
        os.close(directory)


def _identity(root: Path, registry: dict) -> tuple[str, list[int]]:
    """A path and a common Git directory alone would also match a replacement clone."""
    if (not root.is_absolute() or root.resolve(strict=True) != root
            or repo.sanitize_terminal_text(str(root))[1] or repo.find_repo_root(root) != root):
        raise repo.RepoError("Use the exact Git worktree root.")
    common = repo.git_common_dir(root)
    rid = repo.repo_identity(root)
    if common == root or repo._current_trust(root, registry.get(rid)).get("mode") != "pinned":
        raise repo.RepoError("Review and trust both repositories with pinned files (khudi repo trust).")
    ids = []
    for path in (root, root / ".git", common):
        st = path.stat()
        ids.extend([st.st_dev, st.st_ino])
    return rid, ids


def _exports(state: repo.RepoTrustState, recipient: str, brain_dir: Path) -> dict[str, str]:
    """Consider only active, voice-safe house text, including the current contact exclusions."""
    cases = {Path(rel).stem: text for rel, text in state.approved_contents.items()
             if rel.startswith("cases/")}
    replaced = {eid for text in cases.values() for eid in wisdoms.supersedes(text.splitlines())}
    retired = {eid for eid, text in cases.items()
               if (wisdoms.meta(text.splitlines()) or {}).get("status") == "superseded"}
    result = {}
    for eid, text in cases.items():
        if eid in replaced or "**Share with:**" not in text:
            continue
        try:
            if recipient not in repo.share_targets(text):
                continue
        except ValueError:
            continue
        lines = text.splitlines()
        meta = wisdoms.meta(lines) or {}
        if (not lines[0].startswith("### ") or meta.get("status") != "active"
                or not meta.get("scope", "").startswith("repo/")
                or any(sum(line.startswith(label) for line in lines) != 1 for label in ("meta: ", "by: "))
                or not set(wisdoms.supersedes(lines)) <= retired):
            continue
        case_id, errors, warnings = repo.check_repo_entry_text(text)
        if errors or warnings or case_id != eid or scrub_dnc_text(brain_dir, text, strict=True) != text:
            continue
        result[eid] = text
    return result


def _proposal(member: Path, source: Path, registry: dict, brain_dir: Path, *, existing=None, roots=None,
              snapshots=None):
    if roots is not None:
        if not roots:
            raise repo.RepoError("No active workspace roots.")
        for path in (member, source):
            repo.check_path_confined(path, roots)
    mid, mfs = _identity(member, registry)
    sid, sfs = _identity(source, registry)
    if mid == sid:
        raise repo.RepoError("Choose a separate source repository.")
    link = {"member": str(member), "member_id": mid, "member_fs": mfs, "member_marker": _marker(member),
            "source": str(source), "source_id": sid, "source_fs": sfs, "source_marker": _marker(source)}
    if existing is not None and (not link["member_marker"] or not link["source_marker"]
                                 or any(existing.get(k) != v for k, v in link.items())):
        raise repo.RepoError("The source or recipient changed. Review the link again.")
    if not repo.find_repo_khudi(member) or repo._manifest_schema_error(member / repo.REPO_DIRNAME):
        raise repo.RepoError("The recipient's .khudi/ directory is missing or invalid.")
    if snapshots is None:
        state = repo.inspect_repo_trust(source)
    else:
        if source not in snapshots:
            snapshots[source] = repo.inspect_repo_trust(source)
        state = snapshots[source]
    if not state or state.mode != "pinned" or state.repo_root != source or state.repo_id != sid:
        raise repo.RepoError("The source is unavailable or no longer trusted.")
    offered = _exports(state, repo.canonical_repo_name(member), brain_dir)
    pins = {f"cases/{eid}.md": repo._sha256_bytes(text.encode()) for eid, text in offered.items()}
    if any(registry[sid]["files"].get(path) != digest for path, digest in pins.items()):
        raise repo.RepoError("The source changed during review, or contains invalid UTF-8.")
    link["pins"] = pins
    if existing is not None:
        approved = {path for path, digest in pins.items() if existing["pins"].get(path) == digest}
        offered = {k: v for k, v in offered.items() if f"cases/{k}.md" in approved}
    return link, offered


def access_note(member: repo.RepoTrustState | None, roots: list[Path] | None) -> str:
    """Explain missing MCP access using only the local link and open workspace."""
    if not member or not member.trusted or member.mode != "pinned" or roots is None:
        return ""
    try:
        registry = repo._load_registry()
        link = registry.get(_LINKS, {}).get(str(member.repo_root))
        if not link or not link.get("pins") or link["member_id"] != member.repo_id:
            return ""
        if (_identity(member.repo_root, registry)[1] != link["member_fs"]
                or not link["member_marker"] or _marker(member.repo_root) != link["member_marker"]):
            return ""
        if not roots:
            return "[khudi] Pass `cwd` inside the receiving repository to look up linked cases."
        # Never open a closed source to discover whether its contents match.
        source = Path(link["source"])
        for root in roots:
            root = root.resolve()
            if root == source or root in source.parents or repo.find_repo_root(root) == source:
                return ""
        return ("[khudi] Linked cases are outside the active workspace. "
                "Open both repositories or their shared parent, then pass `cwd` inside the receiving repository.")
    except _ERRORS:
        return ""


def _unchanged(source: Path, pins: dict) -> bool:
    """Check the selected files again after a potentially long review or lookup."""
    found = repo.find_repo_khudi(source)
    if not found or found[0] != source or repo._manifest_schema_error(found[1]):
        return False
    files = repo.list_loadable_files(found[1])
    for rel, digest in pins.items():
        if rel not in files:
            return False
        raw = repo._read_bounded_bytes(files[rel], repo._max_bytes_for(rel))
        if raw is None or repo._sha256_bytes(raw) != digest:
            return False
    return True


def linked_cases(member: repo.RepoTrustState, *, brain_dir: Path, roots=None) -> tuple[str, dict[str, str]]:
    """Look up the immediate source only. A broken link never disrupts ordinary recall."""
    if not member or member.mode != "pinned" or not member.trusted:
        return "", {}
    try:
        registry = repo._load_registry()
        link = registry.get(_LINKS, {}).get(str(member.repo_root))
        if link and link["member_id"] == member.repo_id:
            source = Path(link["source"])
            _, cases = _proposal(member.repo_root, source, registry, brain_dir, existing=link, roots=roots)
            # An unlink or revocation during a slow source scan wins.
            active = {path: digest for path, digest in link["pins"].items() if Path(path).stem in cases}
            if (cases and _unchanged(source, active)
                    and _marker(member.repo_root) == link["member_marker"]
                    and _marker(source) == link["source_marker"]
                    and repo._load_registry().get(_LINKS, {}).get(str(member.repo_root)) == link):
                return repo.canonical_repo_name(source), cases
    except _ERRORS:
        pass
    return "", {}


def add_commands(parser: argparse.ArgumentParser) -> None:
    parser.set_defaults(func=_run)
    commands = parser.add_subparsers(dest="project_cmd", required=True)
    link = commands.add_parser("link", help="Preview the source cases offered to this repository")
    link.add_argument("source", type=Path, help="Git root containing the shared .khudi/cases/")
    link.add_argument("--confirm", metavar="TOKEN", help="Approve the exact preview, replacing any previous link")
    review = commands.add_parser("review", help="Review several project links together")
    review.add_argument("paths", nargs="*", metavar="PATH", help="Source Git root followed by receiving roots")
    review.add_argument("--file", type=Path, help="Read explicit groups and removals from a JSON file")
    review.add_argument("--remove", action="store_true", help="Remove workspace links for the given receiving roots")
    review.add_argument("--trust", action="store_true", help="Review initial pinned trust only, without linking")
    review.add_argument("--confirm", metavar="TOKEN", help="Apply precisely the changes shown in the preview")
    status = commands.add_parser("status", help="Show this worktree's source and available cases")
    unlink = commands.add_parser("unlink", help="Stop receiving shared cases in this worktree")
    for child in (link, review, status, unlink):
        child.add_argument("--json", action="store_true", help="Output structured JSON")


def _consent_state(link: dict, registry: dict) -> list:
    """Invalidate a preview after a trust change, unlink or worktree replacement."""
    state = [registry[link[key]]["trusted_at"] for key in ("member_id", "source_id")]
    state.append(registry[link["member_id"]].get("project_revision"))
    # Before the first confirmation there is no marker. Also check creation
    # metadata in case a replacement checkout reuses the old inode numbers.
    state.extend(Path(link[k]).stat().st_ctime_ns for k in ("member", "source") if not link[k + "_marker"])
    return state


def _command(args: argparse.Namespace) -> tuple[dict, str]:
    if args.project_cmd == "review":
        from .workspace import review
        return review(args)
    member = repo.find_repo_root(Path.cwd())
    if not member:
        raise repo.RepoError("Run this from the receiving Git repository.")
    root = str(member)
    registry = repo._load_registry()
    links = registry.setdefault(_LINKS, {})
    current = links.get(root)
    consent = registry.get(repo.repo_identity(member))
    if args.project_cmd == "unlink":
        links.pop(root, None)
        if consent is not None:
            consent["project_revision"] = secrets.token_hex(16)
        if current or consent is not None:
            repo._save_registry(registry)
        return {"linked": False, "member": root}, "No project linked to this worktree."

    brain_dir = resolve_paths()[1]
    if args.project_cmd == "status":
        if not current:
            return {"linked": False, "member": root}, "No project linked to this worktree."
        source = Path(current["source"])
        try:
            proposal, cases = _proposal(member, source, registry, brain_dir, existing=current)
            pending = proposal["pins"] != current["pins"] or bool(current.get("withdrawn")) or not cases
        except _ERRORS:
            cases, pending = {}, True
        message = f"Source: {source}\nActive cases: {', '.join(cases) or 'none'}"
        if pending:
            command = "khudi project review" if current.get("workspace") else "khudi project link"
            message += f"\nReview the source and run {command} again."
        return {"linked": True, "member": root, "source": str(source),
                "cases": list(cases), "pending": pending}, message

    source = args.source.expanduser().resolve(strict=True)
    proposal, cases = _proposal(member, source, registry, brain_dir)
    if not cases:
        raise repo.RepoError("No approved active cases name this repository in **Share with:**.")
    # Bind consent to the actual case revisions, both worktrees and the link being replaced.
    approvals = _consent_state(proposal, registry)
    token = hashlib.sha256(json.dumps([current, proposal, approvals], sort_keys=True).encode()).hexdigest()[:16]
    info = {"member": root, "source": str(source)}
    if args.confirm is None:
        message = f"Source: {source}\nRecipient: {root}"
        if current:
            message += f"\nReplaces the link to {current['source']}"
            info["replaces"] = current["source"]
        message += "\n\n" + "\n".join(cases.values())
        message += f"\nApprove these revisions locally with khudi project link {shlex.quote(str(source))} --confirm {token}"
        return dict(info, token=token, cases=cases), message
    if args.confirm != token:
        raise repo.RepoError("Preview changed or confirmation is invalid. Review the link again.")
    for field, path in (("member_marker", member), ("source_marker", source)):
        if not proposal[field]:
            proposal[field] = _marker(path, create=True)
    consent["project_revision"] = secrets.token_hex(16)
    links[root] = proposal
    repo._save_registry(registry)
    return dict(info, linked=True, cases=list(cases)), f"Linked {len(cases)} case(s) from {source} to {member}."


def _run(args: argparse.Namespace) -> int:
    try:
        if args.project_cmd == "unlink" or getattr(args, "confirm", None) is not None:
            with repo._registry_lock():
                info, message = _command(args)
        else:
            info, message = _command(args)
        print(json.dumps(info, indent=2) if args.json else repo.sanitize_terminal_text(message)[0])
        return 0
    except _ERRORS as exc:
        print(f"error: {repo.sanitize_terminal_text(str(exc))[0]}", file=sys.stderr)
        return 2
