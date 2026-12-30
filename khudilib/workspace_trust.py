"""Local, one-time approval of pinned files for a set of fresh checkouts."""
from __future__ import annotations

import json
from pathlib import Path

from . import project, repo
from .config import resolve_paths


def _stamp(path: Path) -> tuple[int, int, int]:
    st = path.stat()
    return st.st_dev, st.st_ino, st.st_ctime_ns


def review(paths: list[Path], registry: dict, confirm: str | None) -> tuple[dict, str]:
    """The caller holds the registry lock from load through save on confirmation."""
    brain = resolve_paths()[1]
    added: dict[str, dict] = {}
    existing = set()
    groups: dict[str, dict] = {}
    rows = []
    identities = []
    paths = sorted(set(paths))
    for root in paths:
        if not str(root).isprintable() or root.resolve(strict=True) != root:
            raise repo.RepoError("Use exact, printable checkout paths.")
        found = repo.find_repo_khudi(root)
        if not found or found[0] != root:
            raise repo.RepoError(f"{root} needs a Git checkout with .khudi/. Run khudi repo init there first.")
        common = repo.git_common_dir(root)
        if common == root or not str(common).isprintable():
            raise repo.RepoError(f"Cannot verify the Git directory for {root}.")
        rid = repo.repo_identity(root)
        # The Git common directory grants file trust across worktrees. Project
        # links still require separate approval per receiving checkout.
        identities.append([_stamp(root), _stamp(root / ".git")[:2], repo._workspace_id(root), project._marker(root)])
        current = repo._current_trust(root, registry.get(rid))
        rows.append(dict(root=str(root), git_dir=str(common), status="existing" if current else "new"))
        if current:
            if registry[rid].get("mode") != "pinned":
                raise repo.RepoError(f"{root} needs pinned trust. Review it individually with khudi repo review.")
            existing.add(rid)
            continue

        issues, _, texts = repo._lint_snapshot(*found, brain_dir=brain)
        if issues:
            raise repo.RepoError(f"Cannot approve {root}. Run khudi lint --repo there and resolve the findings.")
        pins = {}
        for rel, text in texts.items():
            if (not rel.isprintable() or Path(rel).name.startswith(".")
                    or not text.translate(str.maketrans("", "", "\t\n\r")).isprintable()):
                raise repo.RepoError(f"Hidden file name or invisible characters in {root}/.khudi/.")
            digest = repo._sha256_bytes(text.encode())
            pins[rel] = digest
            group = groups.setdefault(digest, dict(sha256=digest, paths=[], content=text))
            group["paths"].append(str(found[1] / rel))
        if rid in added and added[rid]["files"] != pins:
            raise repo.RepoError(f"Worktrees of {common} have different files. Review one worktree at a time.")
        if rid not in added:
            added[rid] = repo._trust_record(root, repo.canonical_repo_name(root), pins)

    info = dict(new_count=len(added), existing_count=len(existing), repositories=rows)
    # Include the registry generation so that even trust followed by revocation
    # cannot make an earlier confirmation valid again.
    store = repo.trust_registry_path()
    payload = ["initial-trust", str(store), _stamp(store) if store.exists() else None,
               identities, rows, {rid: record["files"] for rid, record in added.items()}]
    token = repo._sha256_bytes(json.dumps(payload, sort_keys=True).encode())[:24]
    noun = "repository" if len(added) == 1 else "repositories"
    if confirm is not None:
        if not added or confirm != token:
            raise repo.RepoError("Approval changed or confirmation is invalid. Review trust again.")
        for root, identity, row in zip(paths, identities, rows):
            if row["status"] == "existing":
                continue
            record = added.get(repo.repo_identity(root))
            found = repo.find_repo_khudi(root)
            if (not record or not found or found[0] != root or repo._manifest_schema_error(found[1])
                    or _stamp(root) != identity[0] or _stamp(root / ".git")[:2] != identity[1]
                    or repo._workspace_id(root) != identity[2] or repo.file_hashes(found[1]) != record["files"]):
                raise repo.RepoError(f"Files or checkout changed during review: {root}. Review trust again.")
        for record in added.values():
            record["workspace_id"] = repo._workspace_id(Path(record["root"]), create=True)
        repo._save_registry({**registry, **added})
        return dict(info, applied=True), (
            f"Granted pinned trust to {len(added)} {noun}. No links changed. "
            "Run the review again without --trust or --confirm to preview sharing."
        )
    if not added:
        return info, "All repositories already have pinned trust. Run the review without --trust to preview sharing."

    lines = [
        f"Initial trust on this computer · {len(added)} new {noun} · {len(existing)} unchanged",
        "Allow Khudi to read these exact files in all worktrees of each Git repository.",
        "Future edits need review. This step never links repositories.",
    ]
    for row in rows:
        lines.append(f"  {row['status']}  {row['root']}  (Git directory {row['git_dir']})")
    for group in groups.values():
        lines.append(f"\nSHA-256 {group['sha256']}")
        lines.extend(f"  {path}" for path in group["paths"])
        lines.extend(f"  | {line}" for line in group["content"].split("\n"))
    return dict(info, token=token, files=list(groups.values())), "\n".join(lines)
