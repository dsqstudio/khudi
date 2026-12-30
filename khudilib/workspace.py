"""Review a finite set of local project links. A plan file never grants consent."""
from __future__ import annotations

import argparse
import json
import secrets
import shlex
from pathlib import Path

from . import project, repo
from .config import resolve_paths


def _unique(items: list) -> dict:
    result = dict(items)
    if len(items) != len(result):
        raise repo.RepoError("Duplicate key in workspace file.")
    return result


def _pairs(args: argparse.Namespace) -> dict[Path, Path | None]:
    """Resolve every endpoint before preview. No discovery, path patterns or implicit removals."""
    base = Path.cwd()
    if args.file:
        if args.paths or args.remove:
            raise repo.RepoError("Use either --file or paths on the command line.")
        path = args.file.resolve(strict=True)
        if not path.is_file() or path.stat().st_size > 1024 * 1024:
            raise repo.RepoError("Choose a regular workspace JSON file up to 1 MiB.")
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique)
        if not isinstance(data, dict) or data.keys() - {"groups", "remove"}:
            raise repo.RepoError("Expected a JSON object with groups or remove.")
        groups, remove = data.get("groups", []), data.get("remove", [])
        base = path.parent
    elif args.remove:
        groups, remove = [], args.paths
    elif len(args.paths) >= 2:
        groups, remove = [dict(source=args.paths[0], recipients=args.paths[1:])], []
    else:
        raise repo.RepoError("Give a source and at least one recipient, or use --file.")

    if not isinstance(groups, list) or not isinstance(remove, list) or (args.trust and remove):
        raise repo.RepoError("Use lists for groups and remove. Review removals separately from --trust.")

    def root(name: str) -> Path:
        if not isinstance(name, str) or not name.strip() or name != name.strip():
            raise repo.RepoError("Each path must be a non-empty string without surrounding spaces.")
        result = (base / name).resolve(strict=True)
        if (not result.is_dir() or repo.find_repo_root(result) != result or
                repo.sanitize_terminal_text(str(result))[1] or not str(result).isprintable()):
            raise repo.RepoError(f"Expected an exact, printable Git root: {result!r}")
        return result

    pairs = {}

    def add(name: str, source: Path | None) -> None:
        member = root(name)
        if member in pairs:
            raise repo.RepoError(f"List each receiving checkout only once: {member}")
        if source == member:
            raise repo.RepoError(f"A checkout cannot link to itself: {member}")
        pairs[member] = source

    for group in groups:
        if (not isinstance(group, dict) or group.keys() != {"source", "recipients"}
                or not isinstance(group["recipients"], list) or not group["recipients"]):
            raise repo.RepoError("Each group needs one source and a non-empty list of recipients.")
        source = root(group["source"])
        for name in group["recipients"]:
            add(name, source)
    for name in remove:
        add(name, None)
    if not pairs:
        raise repo.RepoError("Choose at least one recipient.")
    return pairs


def _publish(registry: dict, changes: dict) -> None:
    """All recipients become visible in the same atomic registry write."""
    links = registry[project._LINKS]
    markers, revisions = {}, {}
    for root, proposal in changes.items():
        if proposal is None:
            rid = links.pop(root)["member_id"]
        else:
            for key in ("member", "source"):
                path = Path(proposal[key])
                field = key + "_marker"
                if path not in markers:
                    markers[path] = project._marker(path, create=not proposal[field])
                if (proposal[field] and markers[path] != proposal[field]
                        or project._identity(path, registry) != (proposal[key + "_id"], proposal[key + "_fs"])):
                    raise repo.RepoError("A checkout changed. Review the workspace again.")
                proposal[field] = markers[path]
            revisions.setdefault(Path(proposal["source"]), {}).update(proposal["pins"])
            rid = proposal["member_id"]
            links[root] = proposal
        registry[rid]["project_revision"] = secrets.token_hex(16)
    if not all(project._unchanged(path, pins) for path, pins in revisions.items()):
        raise repo.RepoError("Source files changed during review. Review the workspace again.")
    repo._save_registry(registry)


def _links(pairs: dict, registry: dict, confirm: str | None) -> tuple[dict, str]:
    links = registry.setdefault(project._LINKS, {})
    brain = resolve_paths()[1]
    snapshots, changes, cases = {}, {}, {}
    consent, rows, lines = [], [], []
    for member, source in pairs.items():
        root = str(member)
        current = links.get(root)
        if current and not current.get("workspace"):
            if source is None or current["source"] != str(source):
                raise repo.RepoError(f"{member} has an individual link. Exclude it or run khudi project unlink there.")
            rows.append(dict(member=root, source=str(source), action="individual"))
            lines.append(f"Keep individual link unchanged  {source} → {member}")
            consent.append(current)
            continue
        if source is None:
            if not current:
                raise repo.RepoError(f"No workspace link to remove in {member}.")
            rows.append(dict(member=root, source=current["source"], action="remove"))
            lines.append(f"Remove  {current['source']} → {member}")
            consent.append([current, registry[current["member_id"]].get("project_revision")])
            changes[root] = None
            continue
        if current and current["source"] != str(source):
            raise repo.RepoError(f"{member} already has another source. Unlink it before switching.")
        try:
            proposal, offered = project._proposal(member, source, registry, brain, snapshots=snapshots)
        except repo.RepoError as exc:
            raise repo.RepoError(f"{source} → {member}: {exc}") from exc
        if current and any(current.get(k) != v for k, v in proposal.items() if k != "pins"):
            raise repo.RepoError(f"A checkout changed. Run khudi project unlink in {member} and review again.")
        if not offered:
            raise repo.RepoError(f"No approved cases in {source} name {member}. Check Share with and pinned trust,"
                                 " or use --remove to withdraw a workspace link.")
        pins = proposal["pins"]
        previous = current["pins"] if current else {}
        before = {**current.get("withdrawn", {}), **previous} if current else {}
        consent.append([current, proposal, project._consent_state(proposal, registry)])
        action = "add" if not current else "update" if previous != pins or before != pins else "keep"
        if action != "keep":
            changes[root] = dict(proposal, workspace=True)
        diff = {}
        lines.append(f"{action.capitalize()}  {source} → {member}")
        for path in sorted(before.keys() | pins.keys()):
            old, new = before.get(path), pins.get(path)
            kind = ("remove" if not new else "add" if not old else "change" if old != new
                    else "restore" if path not in previous else "keep")
            diff[path] = dict(action=kind, before=old, after=new)
            if new:
                cases[new] = offered[Path(path).stem]
            hashes = " → ".join(d[:12] for d in (old, new) if d) if kind == "change" else (old or new)[:12]
            lines.append(f"  {kind}  {path}  [{hashes}]")
        rows.append(dict(member=root, source=str(source), action=action, cases=diff))

    count = len(changes)
    summary = f"{count} link change" + ("" if count == 1 else "s")
    info = dict(links=rows, cases=cases, changes=count)
    token = repo._sha256_bytes(json.dumps(["links", consent, rows], sort_keys=True).encode())[:24]
    if confirm is not None:
        if not changes or confirm != token:
            raise repo.RepoError("The preview changed or the token is invalid. Review the workspace again.")
        _publish(registry, changes)
        return dict(info, applied=True), f"Applied {summary}."
    if changes:
        info["token"] = token
        for digest, body in cases.items():
            lines.append(f"\n[{digest[:12]}]  Case text")
            lines.extend("  | " + line for line in body.splitlines())
    lines.append(f"\n{summary}. Nothing applied.")
    return info, "\n".join(lines)


def review(args: argparse.Namespace) -> tuple[dict, str]:
    pairs = _pairs(args)
    registry = repo._load_registry()
    paths = sorted(set(pairs) | (set(pairs.values()) - {None}))
    if args.trust:
        from . import workspace_trust
        info, message = workspace_trust.review(paths, registry, args.confirm)
    else:
        missing = [p for p in paths
                   if repo._current_trust(p, registry.get(repo.repo_identity(p))).get("mode") != "pinned"]
        if missing:
            raise repo.RepoError("Pinned trust required. Review new repositories with --trust first."
                                 "\n" + "\n".join(map(str, missing)))
        info, message = _links(pairs, registry, args.confirm)
    if args.confirm is None and info.get("token"):
        command = ["khudi", "project", "review"]
        if args.trust:
            command.append("--trust")
        if args.remove:
            command.append("--remove")
        if args.file:
            command.extend(["--file", str(args.file.resolve()), "--confirm", info["token"]])
        elif any(item.startswith("-") for item in args.paths):
            command.extend(["--confirm", info["token"], "--", *args.paths])
        else:
            command.extend([*args.paths, "--confirm", info["token"]])
        message += "\nIf you approve, run\n" + shlex.join(command)
    return info, message
