"""khudi CLI implementation — local, portable, Markdown-first RSI memory CLI (stdlib Python 3 only, MPL-2.0)."""
from __future__ import annotations

import argparse
import contextlib
import errno
import io
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
from collections import Counter
from pathlib import Path
from textwrap import fill

from . import __version__, connections
from . import repo as repo_mod
from .append import KINDS, AppendError, append_entry, merge_inboxes, remember
from .people import (
    contact_names,
    hide_blocked,
    people_problem,
    scrub_dnc_text,
    PeopleError,
    add_edge,
    add_org,
    add_person,
    add_proof,
    add_room,
    confirm_stage,
    dnc_add,
    dnc_check,
    enrich_entity,
    find_gaps,
    forget_person,
    import_people_file,
    init_people,
    list_merge_queue,
    log_touch,
    merge_people,
    person_brief,
    set_stage,
    shortest_paths,
    snapshot_people,
    verify_proof,
)
from .config import ConfigError, active_brain, config_path, data_root, enabled_layers, khudi_home, resolve_paths, save_profile_config, split_choice
from .core import REALIGN, build_core, core_digest, topic_text
from . import evals as ev
from .curate import curate
from .doctor import run_doctor
from .apps import APPS, apps, clean, closed, pick_app
from .converge import converging, converging_lines, dream_cases
from .harnesses import refresh_memory, sync_skills_to_harnesses
from .importer import discover_local_histories, import_discovered_histories, import_history
from .layer_kit import check_layer, data_dir, files_to_share, find_layers, new_layer, run_command, skill_metadata
from .layers import (
    LayerError,
    add_layer,
    bundled_dir,
    collect_skills,
    install_layer_deps,
    layer_on,
    layer_tool_dirs,
    list_installed_layers,
    parse_layer_toml,
    remove_layer,
    resolve_layer,
    restore_layers,
    left_out,
    peek,
    skill_roots,
    skills_of,
    update_layers,
)
from .mcp import serve_stdio
from .migrate import UpgradePending, migrate_or_explain
from .names import BUNDLED_LAYERS
from .nudges import (
    cached_update_status,
    collect_nudges,
    dreaming_status,
    load_dream_state,
    mark_dream_done,
    mark_dream_handback,
)
from .server import serve_ui
from .recall import personal_reference, recall
from .session import build_turn_query, conversation, load_session, record_turn
from .starters import add_starters, starter_list
from .store import SQLiteFTSStore, detect_workspace_scope, sync_from_brain
from .updater import apply_update, check_update, upgrade_hint
from .wisdoms import accept_line, check_leaks_tree, lint as run_lint


def _copy_stubs(brain_dir: Path) -> list[str]:
    stubs_dir = data_root() / "stubs"
    created: list[str] = []
    brain_dir.mkdir(parents=True, exist_ok=True)
    (brain_dir / "skills").mkdir(exist_ok=True)
    (brain_dir / "tools").mkdir(exist_ok=True)
    for src in sorted(stubs_dir.glob("*.md")):
        dst = brain_dir / src.name
        if not dst.exists():
            shutil.copy2(src, dst)
            created.append(src.name)
    return created


def _off(prof_cfg: dict) -> set[str]:
    return {str(d).removeprefix("khudi-") for d in (prof_cfg.get("disabled_skills") or ())}


def _index(store: SQLiteFTSStore, brain_dir: Path, prof_cfg: dict) -> dict[str, int]:
    return sync_from_brain(store, brain_dir, skill_dirs=skill_roots(), tool_dirs=layer_tool_dirs(), disabled_skills=_off(prof_cfg) | left_out(brain_dir))


def _restore(brain_dir: Path) -> None:
    for note in restore_layers(brain_dir if brain_dir.is_dir() else None):
        print(note)


def _sync_all(args: argparse.Namespace, *, restored: bool = False) -> dict[str, dict]:
    """Make every AI app match khudi.toml and the brain, then refresh the search index."""
    _, brain_dir, db_path, prof_cfg = resolve_paths(getattr(args, "profile", None), getattr(args, "dir", None))
    if not restored:
        _restore(brain_dir)
    report = sync_skills_to_harnesses(
        brain_dir,
        force_all=getattr(args, "all_harnesses", False),
        install_hooks=not getattr(args, "no_hooks", False),
        disabled_skills=_off(prof_cfg),
    )
    if brain_dir.is_dir():
        store = SQLiteFTSStore(db_path)
        try:
            _index(store, brain_dir, prof_cfg)
        finally:
            store.close()
    return report


def _show_help() -> None:
    """Show what the active profile can use, without starting setup or syncing anything."""
    profile, brain, _, cfg = resolve_paths(None, None)
    print(f"Khudi · {profile}")
    if not brain.is_dir():
        print("Keep your preferences in local files you can read and edit.")
        print('Run `khudi init` once, then ask your AI “Set up Khudi with me”.')
        return
    print("Just ask in plain English. In Codex you can also pick a $skill.")
    active = {folder: skill_metadata(folder / "SKILL.md") for _, folder in collect_skills(brain, _off(cfg))}
    counts = Counter(meta.get("name") or folder.name for folder, meta in active.items())

    def shortcut(name: str) -> str:
        return "$" + name if counts[name] == 1 else name + " (shared name)"

    layers = list_installed_layers()
    if not layers:
        print("\nNo optional layers enabled.")
    for layer in layers:
        source = layer["kind"]
        if source == "git" and (match := re.fullmatch(r"[\w.-]+/[\w.-]+(?::[\w.-]+)?", layer["spec"].split("@")[0])):
            source = match[0]
        print(f"\n{layer['slug']} · {source}")
        if layer["error"]:
            print(f"  {layer['error']}. Check with `khudi doctor`.")
            continue
        for key, folder in skills_of(Path(layer["path"]), layer["spec"]).items():
            meta = active.pop(folder, None)
            if meta is not None:
                name = meta.get("name") or key
                about = meta.get("description", "").split(". ", 1)[0].rstrip(".")
                if len(layer["skills"]) == 1 and layer["description"] and len(about) > 120:
                    about = layer["description"]
                print(fill(f"  {shortcut(name)}  {about}".rstrip(), width=72, subsequent_indent="    "))
        if layer.get("includes"):
            print("  Includes " + ", ".join(x.rsplit(":", 1)[-1] for x in layer["includes"]))
        if layer["deps"]["missing"]:
            print("  Needs " + ", ".join(x["bin"] for x in layer["deps"]["missing"]))
    rest = [meta.get("name") or folder.name for folder, meta in active.items()]
    if rest:
        print("\nCore and personal skills")
        examples = {
            "remember": "Remember I prefer short replies.",
            "recall": "What did we decide about deadlines?",
            "setup": "Set up Khudi with me.",
            "khudi": "Khudi help",
            "mcp-profile": "Which apps have my MCP servers?",
            "distil": "Look for repeated corrections in these chats.",
            "dream": "What patterns have you noticed?",
            "improve": "Can we test this skill?",
            "migrate": "Bring my Cursor rules into Khudi.",
            "make-layer": "Turn this skill into a layer I can share.",
        }
        for name in sorted(rest, key=lambda n: list(examples).index(n) if n in examples else len(examples)):
            print(f"  {shortcut(name):<14} {examples.get(name, '')}".rstrip())
    if any(n > 1 for n in counts.values()):
        print("\nFor shared names, specify the layer in your request.")
    print("\nExplore   khudi layer list --all   ·   Check   khudi doctor")
    print("MCP       khudi mcp list   ·   khudi mcp profiles")
    connections.show()
    print("Commands  khudi --help")


def _print_sync(report: dict[str, dict]) -> None:
    found = [i for i in report.values() if i["detected"]]
    for info in found:
        extras = " + ".join(x for x, on in (("rule", info["rule_path"]), ("hooks", info["hook_installed"]), ("saving over MCP", info.get("saves"))) if on)
        print(f"  {info['label']}: {info['synced']} skills{' + ' + extras if extras else ''}")
        if info.get("rule_note"):
            print(f"    {info['rule_note']}")
        for name in info["kept"]:
            print(f"    kept your own skill '{name}' and left the layer's out")
    if not found:
        print("  no AI apps found yet. Run `khudi sync` after you install one, or add --all-harnesses")


def _ask_layers() -> list[str]:
    """Ask a person at a terminal what to turn on. Memory alone is the default."""
    names = list(BUNDLED_LAYERS)
    print("\nMemory is always on. These optional layers come in the box:\n")
    for i, name in enumerate(names, 1):
        print(f"  {i}. {name:<9} {parse_layer_toml(bundled_dir(name))['description']}")
    reply = input("\nPress Enter for memory only, or type numbers, names, or 'all': ").strip().lower()
    if reply == "all":
        return names
    picked = [names[int(x) - 1] if x.isdigit() and 1 <= int(x) <= len(names) else x for x in reply.replace(",", " ").split()]
    for x in [x for x in picked if x not in names]:
        print(f"  no layer called '{x}', skipped")
    return [x for x in names if x in picked]


def _connections(apply: bool, pick: str | None = None, review: str | None = None, project: Path | None = None) -> int:
    lines, failed, code = connections.reconcile(apply=apply, pick=pick, review=review, project=project)
    if lines:
        print("MCP settings · restart the app to load changes" if apply else "MCP settings · connections untested")
        for line in lines:
            print(f"  {line}")
    else:
        print("No AI apps detected.")
    if pick and not apply:
        scope_flag = f" --project {project}" if project and project != Path.cwd() else (" --here" if project else "")
        if sys.stdin.isatty() and sys.stdout.isatty():
            if input("Use this MCP profile? [y/N] ").strip().lower() in ("y", "yes"):
                return _connections(True, pick, code, project=project)
            print("No changes made.")
        else:
            print(f"Preview only. After review, run khudi mcp use {pick}{scope_flag} --apply {code}")
    return 2 if failed else 0


def cmd_init(args: argparse.Namespace) -> int:
    first = not config_path().exists()
    profile, brain_dir, db_path, _ = resolve_paths(args.profile, args.dir)
    _, existing_brain, _, _ = resolve_paths(profile, None, use_overrides=False)
    if (
        not args.replace_brain
        and (existing_brain / "log.md").is_file()
        and brain_dir.resolve() != existing_brain.resolve()
    ):
        env_hint = ""
        if not args.dir and (os.environ.get("KHUDI_DIR") or os.environ.get("WISDOMS_DIR")):
            env_hint = " (unset KHUDI_DIR/WISDOMS_DIR if you did not mean to override the directory)"
        raise ConfigError(
            f"Profile '{profile}' already has a brain at {existing_brain}{env_hint}.\n"
            f"To initialise a separate brain without touching '{profile}', pass --profile <name>.\n"
            f"To intentionally move '{profile}' to {brain_dir}, pass --replace-brain."
        )
    if args.dir:
        db_path = brain_dir.parent / "khudi.sqlite"
    if args.all:
        wanted = list(BUNDLED_LAYERS)
    elif args.with_layers:
        wanted = [x.strip() for x in args.with_layers.split(",") if x.strip()]
    else:
        wanted = _ask_layers() if first and sys.stdin.isatty() and sys.stdout.isatty() else []

    created = _copy_stubs(brain_dir)
    # A failed restore must leave the old profile and its app rules together.
    _restore(brain_dir)
    save_profile_config(profile, brain_dir, db_path, set_active=True)
    failed = False
    for spec in wanted:
        try:
            add_layer(spec, brain_dir)
        except LayerError as e:
            print(f"error: {e}", file=sys.stderr)
            failed = True
    if args.starters:
        try:
            add_starters(brain_dir, [x.strip() for x in args.starters.split(",") if x.strip()])
        except AppendError as e:
            print(f"error: {e}", file=sys.stderr)
            failed = True
    if not args.no_hooks:
        failed = bool(_connections(True)) or failed
    report = _sync_all(args, restored=True)

    on = [e["spec"] for e in list_installed_layers()]
    print(f"Khudi initialized (profile: {profile})")
    print(f"  your brain:  {brain_dir}{'' if created else ' (kept as it was)'}")
    print(f"  your setup:  {config_path()}")
    print(f"  layers:      {', '.join(on) if on else 'none, memory only'}")
    _print_sync(report)
    rest = [x for x in BUNDLED_LAYERS if x not in on]
    if rest:
        print(f"More when you want it: khudi layer add <{'|'.join(rest)}>")
    if not failed and not args.no_hooks:
        from .automatic import ask_at_setup
        ask_at_setup()
    print("Next: open your AI app and say \"Set up Khudi with me\".")
    return 2 if failed else 0


def _require_active_target(args: argparse.Namespace) -> None:
    """App folders are shared. Only init may switch the profile behind them."""
    profile, brain, *_ = resolve_paths(args.profile, args.dir)
    active, current, *_ = resolve_paths(use_overrides=False)
    if profile != active:
        raise ConfigError(f"To switch profiles, run khudi init --profile {profile} and start a fresh chat.")
    if brain != current:
        raise ConfigError("That directory is not the active brain. Remove --dir, KHUDI_DIR or WISDOMS_DIR to sync the active profile.")


def cmd_sync(args: argparse.Namespace) -> int:
    _require_active_target(args)
    result = 0 if args.no_hooks else _connections(True)
    print("synced:")
    _print_sync(_sync_all(args))
    return result


def cmd_starters(args: argparse.Namespace) -> int:
    _, brain_dir, _, _ = resolve_paths(args.profile, args.dir)
    if args.starters_cmd == "add":
        try:
            added = add_starters(brain_dir, args.names)
        except (AppendError, OSError) as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        print(f"added: {', '.join(added) if added else 'nothing new'}")
        return 0
    for name, title, why in starter_list():
        print(f"{name}\n  {title} {why}")
    print("\nAdd any you agree with: khudi starters add <name> ...  (or: all)")
    return 0


def cmd_remember(args: argparse.Namespace) -> int:
    _, brain_dir, _, _ = resolve_paths(args.profile, args.dir)
    if (args.surface or args.share_with) and not args.repo:
        print("refused: --surface and --share-with require --repo", file=sys.stderr)
        return 2
    if args.repo:
        if args.inbox:
            print("refused: --inbox cannot be combined with --repo (commit shared cases via Git)", file=sys.stderr)
            return 2
        try:
            eid, target, warns, sups = repo_mod.remember_repo(
                args.repo_path or None,
                args.quote,
                args.call,
                kind=args.kind or "decision",
                topic=args.topic if args.topic != "global" else "general",
                read=args.read,
                source="" if args.source == "chat" else args.source,
                author=args.author,
                memo=args.memo,
                supersedes=args.supersedes,
                dry_run=args.dry_run,
                money=args.money,
                did=args.did,
                cause=args.cause,
                next_time=args.next_time,
                context=args.context,
                limits=args.limits,
                counterexample=args.counterexample,
                surface=args.surface,
                share_with=args.share_with,
                brain_dir=brain_dir if brain_dir.is_dir() else None,
            )
        except (AppendError, repo_mod.RepoError) as e:
            print(f"refused: {e}", file=sys.stderr)
            return 2
        for w in warns:
            print(f"WARN khudi: {w}", file=sys.stderr)
        print(f"{'would record in repo' if args.dry_run else 'recorded in repo'}: {eid} ({target})")
        for t in sups:
            print(f"replaces: {t}")
        return 0
    if not brain_dir.is_dir():
        print("error: no brain yet, run `khudi init` first", file=sys.stderr)
        return 1
    try:
        eid, warns, sups = remember(
            brain_dir,
            args.quote,
            args.call,
            kind=args.kind or "taste",
            topic=args.topic,
            read=args.read,
            scope=args.scope,
            by=args.by,
            source=args.source,
            supersedes=args.supersedes,
            dry_run=args.dry_run,
            inbox=args.inbox,
            money=args.money,
            did=args.did,
            cause=args.cause,
            next_time=args.next_time,
            app=args.app,
            model=args.model,
        )
    except AppendError as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    for w in warns:
        print(f"WARN khudi: {w}", file=sys.stderr)
    print(f"{'would remember' if args.dry_run else 'remembered'}: {eid}")
    for t in sups:
        print(f"replaces: {t}")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    _, brain_dir, _, _ = resolve_paths(None, None)
    cmd = run_command(args.layer, args.args)
    env = dict(os.environ)
    if brain_dir.is_dir():
        env["KHUDI_LAYER_DATA"] = str(data_dir(args.layer, brain_dir))
    return subprocess.run(cmd, env=env).returncode


def cmd_append(args: argparse.Namespace) -> int:
    _, brain_dir, _, _ = resolve_paths(args.profile, args.dir)
    text = Path(args.file).read_text(encoding="utf-8") if args.file else sys.stdin.read()
    try:
        eid, warns, sups = append_entry(
            brain_dir,
            text,
            dry_run=args.dry_run,
            inbox=args.inbox,
            require_read_label=not args.allow_unlabelled_read,
        )
    except AppendError as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2

    for w in warns:
        print(f"WARN khudi: {w}", file=sys.stderr)
    if args.dry_run:
        print(f"dry run: would append {eid} to {brain_dir / ('inbox-' + args.inbox + '.md' if args.inbox else 'log.md')}")
        return 0
    dest = brain_dir / (f"inbox-{args.inbox}.md" if args.inbox else "log.md")
    print(f"appended {eid} to {dest}")
    for t in sups:
        print(f"note: now set '{t}' status: superseded (the only edit allowed on an old entry)")
    return 0


def cmd_merge_inbox(args: argparse.Namespace) -> int:
    _, brain_dir, _, _ = resolve_paths(args.profile, args.dir)
    res = merge_inboxes(brain_dir, check_only=args.check)
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        for msg in res["messages"]:
            print(f"khudi merge-inbox: {msg}")
        prefix = "check: " if args.check else ""
        print(
            f"khudi merge-inbox: {prefix}merged={res['merged']} would_merge={res['would_merge']} "
            f"skipped={res['skipped']} errors={res['errors']}"
        )
    return 1 if res["errors"] else 0


def cmd_lint(args: argparse.Namespace) -> int:
    _, brain_dir, _, prof_cfg = resolve_paths(args.profile, args.dir)
    if args.repo:
        warns, _ = repo_mod.lint_repo(args.repo_path or None, brain_dir=brain_dir if brain_dir.is_dir() else None)
        for w in warns:
            safe_w, _ = repo_mod.sanitize_terminal_text(w)
            print(f"WARN khudi: {safe_w}")
        return 1 if warns else 0
    if args.leaks_only:
        warns = check_leaks_tree(brain_dir)
        for w in warns:
            print(f"WARN khudi: {w}")
        return 1 if warns else 0
    state_path = Path(args.state).expanduser() if args.state else None
    if args.accept_line is not None:
        r = accept_line(args.accept_line, args.reason or "", args.by or "", brain_dir, state_path=state_path)
        print(f"accepted log.md:{r['line']} by {r['by']} at {r['at']}: {r['reason']}")
        return 0
    try:
        warns, _ = run_lint(
            brain_dir,
            rebase=args.rebase,
            state_path=state_path,
            read_only=args.no_state,
            leak_check=args.leak_check,
            pronoun_name=prof_cfg.get("pronoun_name"),
            preferred_pronouns=prof_cfg.get("pronouns", "they/them"),
        )
    except FileNotFoundError as e:
        warns = [f"missing file: {e.filename}"]
    for w in warns:
        print(f"WARN khudi: {w}")
    return 1 if warns else 0


def cmd_repo(args: argparse.Namespace) -> int:
    _, brain_dir, _, _ = resolve_paths(getattr(args, "profile", None), getattr(args, "dir", None))
    subcmd = args.repo_cmd
    target = getattr(args, "path", None) or None
    try:
        if subcmd == "init":
            res = repo_mod.init_repo(target)
            print(f"initialised repo case law in {res['khudi_dir']}")
            if res["created"]:
                print("  created: " + ", ".join(res["created"]))
            else:
                print("  kept existing files untouched")
            print("Next: share a personal case with `khudi repo share <id>` (or `--list`), or record one directly with `khudi remember \"...\" --repo`, then run `khudi lint --repo` and `khudi repo trust`.")
            return 0

        if subcmd == "status":
            if repo_mod.find_repo_root(target) is None:
                if args.json:
                    print(json.dumps({"present": False, "git_repo": False}, indent=2))
                else:
                    print("not inside a Git repository")
                return 0
            state = repo_mod.inspect_repo_trust(target)
            if state is None:
                if args.json:
                    print(json.dumps({"present": False, "git_repo": True}, indent=2))
                else:
                    print("no .khudi/ directory found in this Git repository")
                return 0
            db_file = repo_mod.repo_db_path(state.repo_id, state.repo_root)
            payload = {
                "present": True,
                "repo_name": state.repo_name,
                "repo_root": str(state.repo_root),
                "khudi_dir": str(state.khudi_dir),
                "repo_id": state.repo_id,
                "scope": state.scope,
                "trusted": state.trusted,
                "mode": state.mode,
                "cases_total": state.case_count,
                "cases_approved": state.approved_case_count,
                "approved_files": sorted(state.approved_contents),
                "pending_files": state.pending_files,
                "removed_files": state.removed_files,
                "index_path": str(db_file),
                "notice": state.notice,
            }
            if args.json:
                print(json.dumps(payload, indent=2))
            else:
                safe_name, _ = repo_mod.sanitize_terminal_text(state.repo_name)
                safe_kdir, _ = repo_mod.sanitize_terminal_text(str(state.khudi_dir))
                safe_db, _ = repo_mod.sanitize_terminal_text(str(db_file))
                print(f"repo/{safe_name} ({safe_kdir})")
                print(f"  trust:   {state.mode} ({'trusted' if state.trusted else 'untrusted'})")
                print(f"  cases:   {state.approved_case_count} approved / {state.case_count} total")
                if state.pending_files:
                    safe_pend = [repo_mod.sanitize_terminal_text(f)[0] for f in state.pending_files]
                    print(f"  pending: {', '.join(safe_pend)}")
                if state.removed_files:
                    safe_rem = [repo_mod.sanitize_terminal_text(f)[0] for f in state.removed_files]
                    print(f"  removed: {', '.join(safe_rem)}")
                print(f"  index:   {safe_db}")
                if state.notice:
                    safe_notice, _ = repo_mod.sanitize_terminal_text(state.notice)
                    print(f"  {safe_notice}")
            return 0

        if subcmd == "review":
            info = repo_mod.review_repo(target)
            if args.json:
                print(json.dumps(info, indent=2))
                return 0
            safe_rname, _ = repo_mod.sanitize_terminal_text(str(info["repo_name"]))
            print(f"repo/{safe_rname} — mode: {info['mode']} ({info['approved_count']} approved, {info['pending_count']} pending)")
            if not info["pending"]:
                print("Everything in .khudi/ is already approved.")
                return 0
            for item in info["pending"]:
                safe_path, path_hidden = repo_mod.sanitize_terminal_text(str(item["path"]))
                print(f"\n--- {safe_path} ({item['sha256']}) ---")
                if item.get("had_hidden_chars") or path_hidden:
                    print("WARNING: hidden control, escape, Bidi, or invisible Unicode characters were detected and escaped below!")
                print(str(item["content"]).rstrip())
            print("\nIf these look right, trust them on this computer with `khudi repo trust`.")
            return 0

        if subcmd == "trust":
            state = repo_mod.trust_repo(target, follow=args.follow)
            print(f"trusted repo/{state.repo_name} ({state.mode}): {len(state.approved_contents)} file(s) approved")
            if args.follow:
                print("note: --follow loads committed HEAD changes in .khudi/ automatically (uncommitted working-tree edits are ignored until committed). Repo case law still cannot override personal safety rules or add tools/MCP servers.")
            return 0

        if subcmd == "untrust":
            existed, root = repo_mod.untrust_repo(target)
            safe_rname, _ = repo_mod.sanitize_terminal_text(repo_mod.canonical_repo_name(root))
            print(f"{'revoked trust and removed local index for' if existed else 'was not trusted:'} repo/{safe_rname}")
            return 0

        if subcmd == "share":
            if args.list:
                info = repo_mod.list_shareable_entries(brain_dir, target)
                if args.json:
                    print(json.dumps(info, indent=2))
                    return 0
                cands = info["candidates"]
                if not cands:
                    print(f"no unshared personal cases scoped to {info['scope']}")
                    return 0
                print(f"Personal cases for {info['scope']} not yet in .khudi/cases/:")
                for c in cands:
                    print(f"  {c['id']}  ({c['kind']})  {c['call']}")
                print("\nShare one with: khudi repo share <id> --source \"PR #...\" [--dry-run]")
                return 0
            if not args.entry_id:
                print("error: give an entry ID to share, or pass --list to see personal cases for this repository", file=sys.stderr)
                return 2
            res = repo_mod.share_entry(
                brain_dir,
                args.entry_id,
                target,
                source=args.source,
                keep_quote=args.keep_quote,
                author=args.author,
                dry_run=args.dry_run,
            )
            for note in res["notes"]:
                print(f"note: {note}", file=sys.stderr)
            for w in res["warnings"]:
                print(f"WARN khudi: {w}", file=sys.stderr)
            if args.dry_run:
                print(f"dry run — would write {res['path']}:\n")
                print(res["content"], end="")
            else:
                print(f"shared {res['entry_id']} -> {res['path']}")
                print("Review with `git diff`, check with `khudi lint --repo`, and run `khudi repo trust` when ready.")
            return 0

        if subcmd == "supersede":
            if not args.call and any(
                getattr(args, attr, "")
                for attr in ("quote", "source", "author", "read", "did", "cause", "next_time", "context", "limits", "counterexample", "surface", "share_with")
            ):
                print("error: give --call when supplying replacement fields (or omit replacement flags to retire the case only)", file=sys.stderr)
                return 2
            if args.call:
                eid, _, warns, _ = repo_mod.remember_repo(
                    target,
                    args.quote or args.call,
                    args.call,
                    kind=args.kind,
                    topic=args.topic,
                    read=args.read,
                    source=args.source,
                    author=args.author,
                    supersedes=args.target_id,
                    dry_run=args.dry_run,
                    did=args.did,
                    cause=args.cause,
                    next_time=args.next_time,
                    context=args.context,
                    limits=args.limits,
                    counterexample=args.counterexample,
                    surface=args.surface,
                    share_with=args.share_with,
                    brain_dir=brain_dir if brain_dir.is_dir() else None,
                )
                for w in warns:
                    print(f"WARN khudi: {w}", file=sys.stderr)
                print(f"{'would supersede' if args.dry_run else 'superseded'}: {args.target_id} -> {eid}")
                return 0
            res = repo_mod.supersede_repo_case(
                target,
                args.target_id,
                replacement_entry=None,
                dry_run=args.dry_run,
                brain_dir=brain_dir if brain_dir.is_dir() else None,
            )
            for w in res["warnings"]:
                print(f"WARN khudi: {w}", file=sys.stderr)
            print(f"{'would supersede' if args.dry_run else 'superseded'}: {res['superseded_id']}")
            return 0
    except (repo_mod.RepoError, AppendError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 1


def cmd_hydrate(args: argparse.Namespace) -> int:
    _, brain_dir, db_path, prof_cfg = resolve_paths(args.profile, args.dir)
    if not brain_dir.is_dir():
        print(f"error: brain directory does not exist: {brain_dir}", file=sys.stderr)
        if not args.no_nudges:
            for nudge in collect_nudges(brain_dir, allow_network=False):
                print(nudge, file=sys.stderr)
        return 1
    disabled = _off(prof_cfg)
    raw_query = " ".join(args.query).strip()
    cwd_arg = repo_mod.resolve_workspace_cwd(getattr(args, "cwd", None) or None, scope=args.scope)
    repo_state = repo_mod.safe_inspect_repo(cwd_arg)
    scope = args.scope or (repo_state.scope if repo_state else detect_workspace_scope(cwd_arg))
    if repo_state and args.scope and args.scope != repo_state.scope:
        repo_state = None
    if args.ref is not None:
        if problem := people_problem(brain_dir):
            print(problem, file=sys.stderr)
            return 1
        excluded = repo_mod.scoped_personal_exclusions(brain_dir, repo_mod.repo_case_ids(repo_state), scope)
        result = personal_reference(brain_dir, args.ref, scope, excluded)
        if not result:
            print("Personal reference unavailable.", file=sys.stderr)
            return 1
        try:
            safe = scrub_dnc_text(brain_dir, result, strict=True)
            if args.ref.startswith("wisdom:"):
                header, *ids = safe.splitlines()
                # A redacted case ID would be impossible to open.
                safe = header + "\n" + ("\n".join(i for i in ids if "[REDACTED-DNC]" not in i) or "None available.")
            print(safe)
        except (PeopleError, sqlite3.Error):
            print("Cannot check blocked contacts. Reference withheld.", file=sys.stderr)
            return 1
        return 0
    thread = os.environ.get("CODEX_THREAD_ID") if not args.json else None
    key = conversation(brain_dir, scope, args.session or thread)
    sess = load_session(key)
    excl = {x.strip() for x in (args.exclude_ids or "").split(",") if x.strip()}
    if args.json or args.no_core:
        core = ""
        repo_ids = repo_mod.repo_case_ids(repo_state)
        personal_excl = repo_mod.scoped_personal_exclusions(brain_dir, repo_ids, repo_state.scope) if repo_state else set()
    else:
        core, _, personal_excl = repo_mod.combined_core(brain_dir, scope=scope, state=repo_state)
    store = SQLiteFTSStore(db_path)
    try:
        _index(store, brain_dir, prof_cfg)
        if args.json:
            q_eff = build_turn_query(raw_query, sess) if key else raw_query
            allow_fb = not SQLiteFTSStore._tokenize(q_eff)
            hits = store.search(
                q_eff,
                task=args.task, limit=args.limit, scope=scope, disabled_skills=disabled,
                seen_ids=set(sess["seen_ids"]) | excl, recent_ids=set(sess["recent_ids"]) | excl,
                exclude_ids=personal_excl or None,
                allow_fallback=allow_fb,
            )
            if repo_state and repo_state.trusted and repo_state.approved_contents:
                try:
                    rstore = repo_mod.open_repo_store(repo_state)
                    try:
                        rhits = rstore.search(
                            q_eff,
                            task=args.task, limit=args.limit, scope=repo_state.scope,
                            seen_ids=set(sess["seen_ids"]) | excl, recent_ids=set(sess["recent_ids"]) | excl,
                            allow_fallback=allow_fb and not hits,
                        )
                    finally:
                        rstore.close()
                    hits = sorted(
                        [*hits, *rhits],
                        key=lambda h: (-round(h.score, 6), -SQLiteFTSStore._date_tiebreak(h.obj.date), h.obj.id),
                    )[:args.limit]
                except Exception:  # noqa: BLE001
                    pass
            if len(hits) < args.limit:
                from .project_recall import examples
                # Raw JSON keeps the full local records. Cap the linked examples as one group.
                shared, _ = examples(repo_state, brain_dir, raw_query, task=args.task, exclude=excl,
                                     limit=args.limit - len(hits), budget=repo_mod.RECALL_TOTAL_BUDGET_BYTES)
                hits.extend(shared)
            shown, focus = [h.obj.id for h in hits], ""
        else:
            out, shown, focus = repo_mod.run_dual_recall(
                store, brain_dir, repo_state, raw_query, sess, scope=scope, limit=args.limit,
                task=args.task, disabled=disabled, damped=excl, personal_exclude_ids=personal_excl or None,
            )
    finally:
        store.close()

    # Only an explicit raw search expands a later query using the original words.
    r_notice_key = repo_state.notice_key if repo_state else ""
    record_turn(key, raw_query if args.json and args.session else "", shown, focus=focus, repo_notice=r_notice_key)
    if args.json:
        if problem := people_problem(brain_dir):
            print(problem, file=sys.stderr)
            return 1
        payload = [
            {
                "id": h.obj.id,
                "kind": h.obj.kind,
                "origin": h.obj.origin,
                "title": h.obj.title,
                "scope": h.obj.scope,
                "cross_scope": h.cross_scope,
                "status": h.obj.status,
                "tasks": h.obj.tasks,
                "tags": h.obj.tags,
                "citations": h.obj.citations,
                "score": round(h.score, 4),
                "body": hide_blocked(brain_dir, h.obj.body),
            }
            for h in hits
        ]
        print(hide_blocked(brain_dir, json.dumps(payload, indent=2, ensure_ascii=False)))
    else:
        p_prob = people_problem(brain_dir)
        if not args.no_core:
            p_topic = topic_text(brain_dir, args.task, scope=scope, exclude_ids=personal_excl or None)
            r_topic = (
                repo_mod.repo_topic_text(repo_state.approved_contents, repo_state.repo_name, args.task, khudi_dir=repo_state.khudi_dir)
                if repo_state and repo_state.trusted and repo_state.approved_contents and not p_prob
                else ""
            )
            out = "\n\n".join(x for x in (core or REALIGN, p_topic, r_topic, out) if x)
        if p_prob:
            out = (out.rstrip() + "\n\n" + p_prob + "\n") if out.strip() else (p_prob + "\n")
        if not args.no_nudges:
            # Where a hook is running, it gives the notices. An AI that looks something up must never be sent off to do something else.
            nudges = [] if os.environ.get("CLAUDECODE") else collect_nudges(brain_dir, allow_network=not args.offline, sparing=True, moment="start")
            if not os.environ.get("CLAUDECODE") and repo_state and repo_state.notice and (not key or sess.get("repo_notice") != r_notice_key):
                nudges = [*nudges, repo_state.notice]
            if nudges:
                out = out.rstrip() + "\n\n" + "\n".join(nudges) + "\n"
        print(hide_blocked(brain_dir, out), end="")
    return 0


def _read_hook_meta(cli_query: list[str]) -> tuple[str, str, str, str]:
    """Return (prompt, session id, cwd, hook event name) from CLI words, hook JSON, or raw stdin."""
    q = " ".join(cli_query).strip()
    if q:
        return q, "", "", ""
    if sys.stdin.isatty():
        return "", "", "", ""
    raw = sys.stdin.read().strip()
    if not raw:
        return "", "", "", ""
    try:
        data = json.loads(raw)
    except ValueError:
        return raw, "", "", ""
    if not isinstance(data, dict):
        return raw, "", "", ""
    prompt = ""
    for key in ("prompt", "user_prompt", "message", "input", "query"):
        val = data.get(key)
        if isinstance(val, str) and val.strip():
            prompt = val.strip()
            break
    return (
        prompt,
        str(data.get("session_id") or ""),
        str(data.get("cwd") or ""),
        str(data.get("hook_event_name") or ""),
    )


def _print_hook_context(parts: list[str], as_json: bool) -> None:
    body = "\n\n".join(p.strip() for p in parts if p and p.strip())
    if not body:
        return
    body = re.sub(r"</?\s*khudi-[a-z-]+\b[^>]*>", lambda m: f"({m.group(0)[1:-1]})", body, flags=re.I)
    wrapped = f"<khudi-context>\n{body}\n</khudi-context>\n"
    print(json.dumps({"additionalContext": wrapped}) if as_json else wrapped, end="\n" if as_json else "")


def _notices(brain_dir: Path, sess: dict, opening: bool, network: bool) -> list[str]:
    if os.environ.get("CLAUDE_CODE_ENTRYPOINT", "").startswith("sdk-"):
        return []  # a script asked one question, and nobody is there to read a notice
    if opening:
        return collect_nudges(brain_dir, allow_network=network, sparing=True, moment="start")
    if len(sess.get("turns") or []) >= 3:
        return collect_nudges(brain_dir, allow_network=False, sparing=True, moment="later")
    return []


def cmd_hook(args: argparse.Namespace) -> int:
    """Send the core block once per session (again if it changes), then only search hits it does not cover."""
    _, brain_dir, db_path, prof_cfg = resolve_paths(args.profile, args.dir)
    if not brain_dir.is_dir():
        _print_hook_context(["\n".join(collect_nudges(brain_dir, allow_network=False))], args.json)
        return 0
    raw_prompt, stdin_sid, stdin_cwd, event = _read_hook_meta(args.query)
    eff_cwd = repo_mod.resolve_workspace_cwd(stdin_cwd or None, scope=args.scope)
    repo_state = repo_mod.safe_inspect_repo(eff_cwd)
    scope = args.scope or (repo_state.scope if repo_state else detect_workspace_scope(eff_cwd))
    if repo_state and args.scope and args.scope != repo_state.scope:
        repo_state = None
    session_key = conversation(brain_dir, scope, args.session or stdin_sid)
    sess = load_session(session_key)
    core, _, personal_excl = repo_mod.combined_core(brain_dir, scope=scope, state=repo_state)
    digest = core_digest(core)
    starting = event == "SessionStart"  # also fires after compaction, when earlier context is gone
    if starting and brain_dir.resolve() == active_brain():
        _refresh_memory(quiet=True)  # an entry erased by hand, or another profile, reaches the apps without a hook too
    send_core = starting or sess.get("core") != digest

    out, shown, focus = "", [], ""
    if not starting:
        store = SQLiteFTSStore(db_path)
        try:
            _index(store, brain_dir, prof_cfg)
            out, shown, focus = repo_mod.run_dual_recall(
                store, brain_dir, repo_state, raw_prompt, sess, scope=scope, limit=args.limit,
                disabled=_off(prof_cfg), hook=True, personal_exclude_ids=personal_excl or None,
            )
        finally:
            store.close()

    r_notice_key = repo_state.notice_key if repo_state else ""
    show_repo_notice = bool(repo_state and repo_state.notice and (send_core or r_notice_key != sess.get("repo_notice")))
    record_turn(session_key, "", shown, core=digest, focus=focus, repo_notice=r_notice_key, restart=starting)
    notices = _notices(brain_dir, sess, send_core, not args.offline)
    if show_repo_notice and repo_state is not None:
        notices = [*notices, repo_state.notice]
    _print_hook_context(
        [
            hide_blocked(brain_dir, core) if send_core else "",
            hide_blocked(brain_dir, out) if shown else "",
            people_problem(brain_dir) if send_core else "",
            "\n".join(notices),
        ],
        args.json,
    )
    return 0


def cmd_mcp(args: argparse.Namespace) -> int:
    return serve_stdio(profile=args.profile, dir_override=args.dir, default_cwd=getattr(args, "cwd", None) or None)


def cmd_import(args: argparse.Namespace) -> int:
    _, brain_dir, _, _ = resolve_paths(args.profile, args.dir)
    if args.discover:
        found = discover_local_histories()
        if args.json:
            print(json.dumps(found, indent=2))
            return 0
        if not found:
            print("no local harness transcripts or Downloads exports found")
            return 0
        print("Discovered local chat histories (metadata only, ask user permission before --auto):")
        for item in found:
            print(f"  - {item['source']} ({item['label']}): {item['count']} file(s)")
        return 0

    out = Path(args.out).expanduser() if args.out else (brain_dir / "import-staging.md")
    if args.auto or args.sources:
        srcs = [s.strip() for s in args.sources.split(",") if s.strip()] if args.sources else None
        stats = import_discovered_histories(out, sources=srcs)
        print(f"imported into {out} (sources: {', '.join(stats['sources']) or 'none'})")
        print(
            f"  conversations: {stats['conversations']} · markdown files: {stats['markdown_files']} "
            f"· candidate cues: {stats['candidate_cues']}"
        )
        for label, n in stats["unreadable"].items():
            print(f"  WARN {label}: {n} file(s) held no readable conversation", file=sys.stderr)
        print("Next: ask your AI to read that file with `khudi-distil` and suggest what to keep.")
        return 0

    if not args.path:
        print("error: provide a path or pass --discover / --auto", file=sys.stderr)
        return 2
    stats = import_history(Path(args.path), out)
    print(f"imported into {out}")
    print(
        f"  conversations: {stats['conversations']} · markdown files: {stats['markdown_files']} "
        f"· candidate cues: {stats['candidate_cues']}"
    )
    print("Next: ask your AI to read that file with `khudi-distil` and suggest what to keep.")
    return 0


def cmd_ui(args: argparse.Namespace) -> int:
    _, brain_dir, _, prof_cfg = resolve_paths(args.profile, args.dir)
    if not brain_dir.is_dir():
        print(f"error: brain directory does not exist: {brain_dir} (run `khudi init` first)", file=sys.stderr)
        return 1
    try:
        return serve_ui(brain_dir, prof_cfg, host=args.host, port=args.port)
    except OSError as e:
        print(f"error: cannot use port {args.port} ({e.strerror or e}). Khudi may already be open there, or try --port {args.port + 1}", file=sys.stderr)
        return 1


def cmd_doctor(args: argparse.Namespace) -> int:
    rc, lines = run_doctor(profile=args.profile, dir_override=args.dir)
    for l in lines:
        print(l)
    return rc


def _print_yours(result: dict) -> None:
    for skill in result.get("yours") or []:
        print(f"  You have your own version of '{skill}', so you keep using that one. To compare the two: khudi test {skill}")


def _report_layer_updates(results: list[dict]) -> int:
    """Report every layer, but let scripts know if even one failed."""
    for result in results:
        print(f"{result['slug']}: {result['status']}")
        _print_yours(result)
    return 1 if any(r.get("failed") for r in results) else 0


def cmd_update(args: argparse.Namespace) -> int:
    if args.apply:
        _require_active_target(args)
        rc, msg = apply_update()
        print(msg)
        if rc != 0:
            return rc
        _print_sync(_sync_all(args))
        print("Community layers stay pinned. Check separately with khudi layer update --check.")
        return 0

    info = check_update(fetch=False) if args.no_fetch else cached_update_status(refresh=True, timeout=5)
    st = info["status"]
    if st == "update-available":
        print(f"UPDATE AVAILABLE: {info['detail']}")
        for c in info["commits"]:
            print(f"  - {c}")
        print("Ask before upgrading. " + upgrade_hint(info))
        return 2 if args.exit_code else 0
    print(f"khudi update: {st} ({info['detail']})")
    return 0


def _count(text: str) -> int:
    if not text.isdigit() or not 1 <= int(text) <= 20:
        raise argparse.ArgumentTypeError("use a number from 1 to 20")
    return int(text)


def cmd_test(args: argparse.Namespace) -> int:
    """`khudi test`: does a skill help? Looks and spends nothing, until --go."""
    _, brain_dir, _, _ = resolve_paths(getattr(args, "profile", None), getattr(args, "dir", None))
    try:
        return _test(args, ev.find_target(args.target, brain_dir), brain_dir)
    except LayerError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


def _test(args: argparse.Namespace, target: ev.Target, brain_dir: Path) -> int:
    log_attempt = bool(args.problem or args.what or args.predict or args.rationale or args.log_id or args.outcome != "pending")
    if args.matrix and (log_attempt or args.record):
        raise LayerError("a matrix has separate results for each target. Use a single app and model to log an attempt or record scores")
    if log_attempt and not (args.problem.strip() and args.what.strip()):
        raise LayerError("give both --problem and --what to log an attempt")
    if args.history and not args.go and not log_attempt and not args.record:
        print(ev.format_sim(ev.load_sim(target.tests)))
        return 0
    cases, own = ev.target_cases(target, brain_dir), target.own
    if not cases:
        raise LayerError(
            f"{args.target} has no tests yet. Ask your AI: \"Test whether my {target.skill or Path(args.target).resolve().name if '/' in args.target else args.target} skill helps, and make it better.\"\n"
            f"Or write them yourself in {target.tests / 'evals.json'}. Copy the example in https://dsqstudio.github.io/khudi/05-better-skills.html#do-it-yourself"
        )
    every = len(cases)
    if args.split != "all":
        cases = [c for c in cases if c.split == args.split]
        if not cases:
            raise LayerError(f"no request is in the '{args.split}' split")
    if args.case:
        cases = [c for c in cases if c.name in args.case]
        if not cases:
            raise LayerError(f"no request is called {', '.join(args.case)}")
    if log_attempt and {c.skill for c in cases} != {target.tests.parent.name}:
        raise LayerError("log an attempt for one skill at a time. Give its name or folder")
    if args.record and not target.author:
        raise LayerError("only a layer's author can record results in it. Give the folder of your own layer, for example ./meal-plan. To put a skill of yours in one: khudi layer new <name> --from <skill>")
    thing = "layer" if not target.skill else "skill"

    bench = None
    matrix_out = None
    if args.go and args.matrix:
        specs = []
        for raw in args.matrix.split(","):
            raw = raw.strip()
            if not raw:
                continue
            a_name, _, m_name = raw.partition(":")
            picked = pick_app(a_name.strip())
            if not closed(picked) and not args.open:
                raise LayerError(f"{OPEN_ROOM} To go ahead anyway, add --open")
            specs.append((picked, m_name.strip()))
        if not specs:
            raise LayerError("give at least one app[:model] in --matrix")
        print(f"Running unified matrix across {len(specs)} target(s).")
        side = {"without": f"without the {thing}", "with": f"with the {thing}", "mine": "with your version"}
        show = lambda r: print(f"  {r['case']}, {side[r['arm']]}, run {r['run']}: {r.get('error') or ev.of([r['passed'], r['total']])}", flush=True)  # noqa: E731
        matrix_out = ev.run_matrix(target.layer, cases, specs, judge_model=args.judge_model, runs=args.runs, own=own, complete=len(cases) == every, jobs=args.jobs, brain_dir=brain_dir, progress=show)
        for b in matrix_out["runs"]:
            _print_test(b, thing)
        if matrix_out["shared_failures"]:
            print("\nPooled failures across models:")
            for line in matrix_out["shared_failures"][:10]:
                print(f"  {line}")
    elif args.go:
        app = pick_app(args.app)
        if not closed(app) and not args.open:
            raise LayerError(f"{OPEN_ROOM} To go ahead anyway, add --open")
        print(f"Asking {apps()[app].name}. This takes a few minutes.")
        side = {"without": f"without the {thing}", "with": f"with the {thing}", "mine": "with your version"}
        show = lambda r: print(f"  {r['case']}, {side[r['arm']]}, run {r['run']}: {r.get('error') or ev.of([r['passed'], r['total']])}", flush=True)  # noqa: E731
        bench = ev.run_evals(target.layer, cases, app=app, model=args.model, judge_model=args.judge_model, runs=args.runs, own=own, complete=len(cases) == every, jobs=args.jobs, brain_dir=brain_dir, progress=show)
        _print_test(bench, thing)
    if log_attempt:
        pid, attempt = ev.record_sim_attempt(
            target.tests,
            problem=args.problem,
            what=args.what,
            rationale=args.rationale,
            predicted=args.predict,
            outcome=args.outcome,
            bench=bench,
            log_id=args.log_id,
            brain_dir=brain_dir if brain_dir.is_dir() else None,
        )
        print(f"\nrecorded attempt in {ev.sim_path(target.tests)} under {pid} ({attempt['outcome']}).")
        if attempt["predicted"]:
            print(f"  {ev.format_predictions(attempt)}")
    if args.history and (args.go or log_attempt):
        print("\n" + ev.format_sim(ev.load_sim(target.tests)))
    if args.record:
        bench = bench or ev.last_run(target.layer)
        if not bench:
            raise LayerError("nothing to record yet. Run it with --go first")
        readme, every_run = ev.record(target.layer, bench), ev.all_runs(target.layer, bench["record"])
        print(f"\nrecorded in {readme}. Only scores were written.")
        if len(every_run) > 1:
            print(f"It joins all {len(every_run)} full runs of this version, so that nobody can pick the best one: {ev.join(every_run)['verdict']}.")
    elif bench and bench["complete"] and target.author:
        print(f"To show this result in the README: khudi test {args.target} --record")
    if not args.go and not args.record and not log_attempt:
        app = pick_app(args.app)
        n = args.runs * (2 * len(cases) + sum(c.skill in own for c in cases))
        print(f"{len(cases)} request(s), {args.runs} time(s) each without the {thing} and with it{', and with your own version' if own else ''}:")
        for c in cases:
            split_tag = " [held_out]" if c.split == "held_out" else ""
            print(f"  {c.name}{split_tag}: {''.join(x for x in ' '.join(c.prompt.split()) if x.isprintable())[:90]}")
        last = ev.last_run(target.layer)
        paid = [r for r in [*ev.load_results(target.layer), *([last["record"]] if last else [])] if r.get("cost_usd")]
        cost = f" The last run, with {paid[-1]['model']}, cost ${paid[-1]['cost_usd']:.2f} at list price." if paid else ""
        print(f"\nThat is {n} answers, and up to {2 * n} short gradings, from {apps()[app].name} on your own account.{cost}")
        if not args.model:
            print("A smaller model costs less: --model <name>")
        if not closed(app):
            print(f"{OPEN_ROOM} If you trust this skill, add --open as well.")
        elif not clean(app):
            print("This app also brings rules from your online account, on both sides, so the result will say so.")
        print("The AI works in a temporary folder, and can run the programs this skill brings. Read them first if they are not yours.")
        print("Add --go to start, or --go --runs 1 for a quick look.")
    if matrix_out:
        return 1 if any(b["errors"] for b in matrix_out["runs"]) else 0
    return 1 if bench and bench["errors"] else 0


OPEN_ROOM = "Khudi can't close the room for this app on this computer, so the AI and the skill's programs could see your own files, rules, and skills."


def _print_test(bench: dict, thing: str) -> None:
    rec = bench["record"]
    mine = "mine" in rec
    arms = [a for a in ("without", "with", "mine") if a in rec]
    print(f"\n{'checks passed':<32}" + "".join(f"{x:>12}" for x in ("without", "original" if mine else "with", "yours")[: len(arms)]))
    for c in rec["cases"]:
        print(f"{c['name'][:31]:<32}" + "".join(f"{ev.of([sum(c[a]), c['checks'] * len(c[a])]):>12}" for a in arms))
    print(f"{'all':<32}" + "".join(f"{ev.of(rec[a]):>12}" for a in arms))
    print(f"\n{'Your version' if mine else 'With the ' + thing}, against without: {rec['verdict']}.")
    if mine:
        print(f"Your version, against the original: {bench['mine_or_original']}.")
    if rec["verdict"] == ev.SAME:
        print("  Either the AI does this well already, or the requests are too easy to show it. Try a harder, real one. If that changes nothing, you may not need this skill.")
    if rec["verdict"] == ev.WORSE:
        print("  The skill is in the way. Read the answers below, and cut.")
    if bench["since"]:
        x = bench["since"]
        print(f"Now, against your last run ({x['date']}): {x['verdict']}. It was {ev.of(x['before'])} and is {ev.of(x['now'])} on the same requests.")
    if bench.get("cross_model"):
        cm = bench["cross_model"]
        tag = "same version" if cm["same_version"] else "earlier version"
        print(f"Cross-model check ({cm['other_app']}, {cm['other_model']}, {tag}): {ev.of(cm['other'])} there vs {ev.of(cm['now'])} here ({cm['verdict']}). Read --history before revising inherited rules.")
    if ev.FEW in (rec["verdict"], bench.get("mine_or_original")):
        print("Ask each request at least 3 times, and have at least 2 requests, before you trust a result.")
    if rec["opened"][1]:
        print(f"Used the skill when it should: {ev.of(rec['opened'])}.")
    if bench["not_opened"]:
        print(f"  Look at: {', '.join(bench['not_opened'])}. If the AI never opens the skill, its score says nothing about it. Make the description say when to use it, in words a user would say.")
    if rec["rules"][1]:
        print(f"Kept to the {thing}'s own rules: {ev.of(rec['rules'])}.")
    for arm, title in (("without", f"Without the {thing}"), ("with", "With the original" if mine else f"With the {thing}"), ("mine", "With your version")):
        if bench["missed"].get(arm):
            print(f"\n{title}, these failed:")
            for line in bench["missed"][arm][:8]:
                print(f"  {line}")
    if bench["errors"]:
        print(f"\n{len(bench['errors'])} did not finish, so this run cannot be recorded:")
        for line in bench["errors"][:5]:
            print(f"  {line}")
    cost = f" Cost at list price: ${rec['cost_usd']:.2f}." if rec["cost_usd"] is not None else ""
    print(f"\nRead the answers, not only the score: {bench['folder']}{cost and '.' + cost}")


def cmd_layer(args: argparse.Namespace) -> int:
    _, brain_dir, _, _ = resolve_paths(getattr(args, "profile", None), getattr(args, "dir", None))
    subcmd = args.layer_cmd
    if subcmd in ("update", "remove") or (subcmd == "add" and not args.list):
        _require_active_target(args)
    try:
        if subcmd == "add":
            words = [w for w in args.spec if w not in ("npx", "skills", "skills@latest", "add", "khudi", "layer")] if len(args.spec) > 1 else args.spec
            if len(words) != 1:
                raise LayerError(f"add one layer at a time. For several skills of one repository: khudi layer add {words[0] if words else 'owner/repo'}@skill,skill")
            if args.layer and not re.fullmatch(r"[a-z][a-z0-9_-]*", args.layer):
                raise LayerError("use the folder name shown by --list")
            if args.layer and args.skill:
                raise LayerError("choose a layer or individual skills")
            args.spec = words[0] + (":" + args.layer if args.layer else "")
            spec = args.spec + (f"@{','.join(args.skill)}" if args.skill else "")
            if args.list:
                choices = peek(spec)
                for name, about in choices.items():
                    print(f"  {name}: {about[:150]}")
                if any(name.startswith("--layer ") for name in choices):
                    print(f"Nothing was added. Choose one: khudi layer add {args.spec} --layer <name>")
                    return 0
                print("Nothing was added.")
                return 0
            res = add_layer(spec, brain_dir if brain_dir.is_dir() else None, allow_override=args.override)
            _sync_all(args)
            print(f"layer '{res['slug']}' is on{': ' + res['description'] if res['description'] else ''}")
            if res["skills"]:
                print(f"  skills: {', '.join(res['skills'])}")
            if res.get("includes"):
                print("  includes: " + ", ".join(res["includes"]))
            if res["now_off"]:
                print(f"  all of them were on before. Now off: {', '.join(res['now_off'])}. To have all again: khudi layer add {split_choice(res['spec'])[0]}")
            if found := ev.tested(Path(res["path"])):
                print(f"  {found}. Try it on your own AI: khudi test {args.spec}")
            if res["stubs_created"]:
                print(f"  new files in your brain: {', '.join(res['stubs_created'])}")
            if res["has_ui"]:
                print(f"  page in `khudi ui`: /layers/{res['slug']}/")
            for m in res["deps"]["missing"]:
                fetched = " (or let `khudi run` fetch it with Nix)" if shutil.which("nix") else ""
                print(f"  needs '{m['bin']}': {m['hint']}{fetched}")
            return 0

        if subcmd == "list":
            layers = list_installed_layers()
            if args.json:
                print(json.dumps([{k: str(v) if isinstance(v, Path) else v for k, v in l.items()} for l in layers], indent=2))
                return 0
            for l in layers:
                notes = [f"needs {m['bin']}" for m in l["deps"]["missing"]] + ([l["error"]] if l["error"] else [])
                if l["spec"] not in enabled_layers():
                    notes.append("included by " + ", ".join(p["slug"] for p in layers if l["spec"] in p.get("includes", [])))
                where = "" if l["kind"] == "bundled" else f" ({l['spec']})"
                mine = [s for s in l["skills"] if (brain_dir / "skills" / s / "SKILL.md").is_file()]
                notes += [f"you use your own {', '.join(mine)}"] if mine else []
                notes += [x for x in [ev.tested(Path(l["path"])) if l["exists"] else ""] if x]
                content = ", ".join(l["skills"])
                if l.get("includes"):
                    children = [c["slug"] for c in layers if c["spec"] in l["includes"]]
                    content += (" · " if content else "") + "includes " + ", ".join(children)
                print(f"{l['slug']}{where}: {content}{' · ' + ', '.join(notes) if notes else ''}")
            if not layers:
                print("no layers on, memory only")
            off = [x for x in BUNDLED_LAYERS if x not in {l["spec"] for l in layers}]
            if args.all and off:
                print("\nIn the box, not on:")
                for x in off:
                    print(f"  {x:<9} {parse_layer_toml(bundled_dir(x))['description']}")
                print("Turn one on: khudi layer add <name>. Find more: khudi layer find")
            return 0

        if subcmd == "update":
            approved = None
            if not args.apply:
                preview = update_layers(args.spec, check=True)
                rc = _report_layer_updates(preview)
                approved = {r["checkout"]: r["change"] for r in preview if r.get("change")}
                if not approved or rc:
                    return rc
                if args.check or not sys.stdin.isatty():
                    print("No changes made. Ask before applying with khudi layer update"
                          + (f" {args.spec}" if args.spec else "") + " --apply")
                    return 0 if args.check else 2
                if input("Apply the changes above? [y/N] ").strip().lower() not in ("y", "yes"):
                    print("No changes made.")
                    return 0
            results = update_layers(args.spec, brain_dir, approved=approved)
            if any(r.get("updated") for r in results):
                _sync_all(args)
            return _report_layer_updates(results)

        if subcmd == "remove":
            removed = remove_layer(args.spec)
            _sync_all(args)
            state = "still included by another layer" if removed["still_on"] else "off"
            print(f"layer '{removed['slug']}' is {state}. Your brain was not touched.")
            if removed["kept"]:
                print(f"  {removed['kept']}")
            return 0

        if subcmd == "new":
            start = ev.find_target(args.skill, brain_dir) if args.skill else None
            if start and not start.skill:
                raise LayerError(f"{args.skill} is already a layer")
            dest = new_layer(args.name, Path(args.into), skill=(start.own.get(start.skill) or start.layer / "skills" / start.skill) if start else None)
            print(f"made {dest}")
            if start and list(start.tests.glob("evals.json")):
                print(f"Your tests stayed behind, in {start.tests}, because they may hold your own words. Copy them in if they hold nothing private.")
            print("Fill in each TODO, then:" if start else "It works already. Fill in each TODO, then:")
            print(f"  khudi layer check {dest}   # what is left to do")
            print(f"  khudi test {dest}          # does it really help?")
            print(f"  khudi layer add {dest}     # use it")
            return 0

        if subcmd == "data":
            if not brain_dir.is_dir():
                raise LayerError("no brain yet, run `khudi init` first")
            print(data_dir(args.spec, brain_dir))
            return 0

        if subcmd == "check":
            results_ok = True
            folder = Path(args.path).expanduser().resolve()
            for ok, msg in check_layer(folder, run_tests=not args.no_tests, known_names=contact_names(brain_dir)):
                print(f"[{'note' if ok is None else 'ok' if ok else 'fix'}] {msg}")
                results_ok = results_ok and ok is not False
            print("\nEveryone you share it with gets these files:")
            for f in files_to_share(folder):
                print(f"  {f}")
            who = subprocess.run(["git", "-C", str(folder), "config", "user.name"], capture_output=True, text=True).stdout.strip()
            mail = subprocess.run(["git", "-C", str(folder), "config", "user.email"], capture_output=True, text=True).stdout.strip()
            if who or mail:
                print(f"and the name on your commits: {who} <{mail}>")
            print("\nKhudi cannot know every private detail. Read the files for names, places, and stories before you publish.")
            print("The checks pass." if results_ok else "Not ready to share yet.")
            return 0 if results_ok else 1

        if subcmd == "find":
            found = find_layers(args.words)
            for r in found:
                print(f"{r['spec']} ({r['stars']} stars): {r['description']}")
            print("Read a layer before you add it: its skills steer your AI and its tools run on your computer." if found else "nothing found")
            return 0

        if subcmd == "install-deps":
            layer = resolve_layer(args.spec)
            if layer is None:
                raise LayerError(f"layer not installed: {args.spec}")
            missing = layer["deps"]["missing"]
            if not missing:
                print(f"'{layer['slug']}' has everything it needs")
                return 0
            for m in missing:
                print(f"  {m['bin']}: {m['hint']}")
            if not args.yes:
                if not sys.stdin.isatty():
                    print("Add --yes to run these commands.")
                    return 2
                if input("Run these now? [y/N] ").strip().lower() not in ("y", "yes"):
                    print("Nothing installed.")
                    return 0
            for item in install_layer_deps(args.spec):
                print(f"  {item['bin']}: {item['status']} ({item['detail']})")
            return 0
    except LayerError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 1


def cmd_dream(args: argparse.Namespace) -> int:
    _, brain_dir, _, _ = resolve_paths(getattr(args, "profile", None), getattr(args, "dir", None))
    try:
        if args.withdraw is not None:
            data = curate(brain_dir, "withdraw", topic=args.withdraw, line_id=args.line, expected=args.expected,
                          user_confirmed=args.confirm)
            if args.json:
                print(data)
            else:
                result = json.loads(data)
                if "withdrawn" in result:
                    print(f"Withdrew {result['withdrawn']} from {result['topic']}. {result['effect']}")
                else:
                    print("Preview only. " + result["effect"])
                    for row in result["lines"]:
                        print(f"  {row['line_id']}  {row['text']}")
                    if result["lines"]:
                        print(f"To withdraw one, repeat with --line ID --expected {result['expected']} --confirm")
                    else:
                        print("No eligible lines in this topic.")
                    for location in result["review_manually"]:
                        print(f"Review {location} directly. Only cited bullets can be withdrawn here.")
            return 0
        if args.try_playbook is not None:
            if not args.check:
                raise AppendError("Give --check for a likely request and again for an exception.")
            print(curate(brain_dir, "playbook", topic=args.try_playbook, text=args.text, sources=args.source,
                         dry_run=True, checks=args.check))
            return 0
        if args.cases:
            print(dream_cases(brain_dir, as_json=args.json))
            return 0
        if args.index:
            print(curate(brain_dir, "index"))
            return 0
        if args.mark_done:
            if not (brain_dir / "log.md").is_file():
                raise ValueError("No log.md to verify. Check the active profile.")
            state = mark_dream_done(cutoff=args.cutoff, summary=args.summary, brain_dir=brain_dir)
            if args.json:
                print(json.dumps(state, indent=2, sort_keys=True))
            else:
                print(f"Dreaming marked done: last_success={state['last_success']} cutoffs={json.dumps(state['cutoffs'])}")
            return 0
        if args.handback is not None:
            state = mark_dream_handback(args.handback, brain_dir=brain_dir)
            if args.json:
                print(json.dumps(state, indent=2, sort_keys=True))
            else:
                hb = state["handed_back"]
                print(f"Dreaming handed back ({hb['at']}): {hb['reason']} (cutoffs unchanged)")
            return 0
        # Default / --status
        state = load_dream_state(brain_dir=brain_dir)
        dr = (
            dreaming_status(brain_dir)
            if brain_dir.is_dir()
            else {"due": False, "last_dream": None, "new_entries": 0, "days_since": 0, "uncovered_evenings": 0}
        )
        payload = {
            **state,
            "due": dr["due"],
            "last_dream": dr["last_dream"],
            "new_entries": dr["new_entries"],
            "days_since": dr["days_since"],
            "uncovered_evenings": dr.get("uncovered_evenings", 0),
            "converging": converging(brain_dir),
        }
        if args.json:
            print(hide_blocked(brain_dir, json.dumps(payload, indent=2, sort_keys=True)))
        else:
            print(
                f"Dreaming: {'due' if payload['due'] else 'clean'} "
                f"(last_dream={payload['last_dream'] or 'none'}, new_entries={payload['new_entries']}, "
                f"uncovered_evenings={payload['uncovered_evenings']})"
            )
            print(f"  last_attempt: {payload['last_attempt'] or 'none'}")
            print(f"  last_success: {payload['last_success'] or 'none'}")
            print(f"  cutoffs:      {json.dumps(payload['cutoffs'])}")
            hb = payload.get("handed_back")
            if isinstance(hb, dict):
                print(f"  handed_back:  {hb.get('at')} — {hb.get('reason')}")
            else:
                print("  handed_back:  none")
            for line in converging_lines(payload["converging"]):
                print(hide_blocked(brain_dir, line))
        return 0
    except (ValueError, AppendError, FileNotFoundError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


def cmd_people(args: argparse.Namespace) -> int:
    _, brain_dir, _, _ = resolve_paths(getattr(args, "profile", None), getattr(args, "dir", None))
    subcmd = args.cx_cmd
    if not layer_on("people") and not args.dir:
        print("The people layer is off. Turn it on with: khudi layer add people", file=sys.stderr)
        return 2
    try:
        if subcmd == "init":
            db = init_people(brain_dir)
            print(f"ready: {db}")
            return 0
        if subcmd == "person-add":
            pid = add_person(
                brain_dir,
                name=args.name,
                source=args.source,
                headline=args.headline,
                location=args.location,
                org=args.org,
                title=args.title,
                tier=args.tier,
                warmth=args.warmth,
                warmth_evidence=args.warmth_evidence,
                approachability=args.approachability,
                verify_status=args.verify_status,
                profile_url=args.profile_url,
                email=args.email,
                notes=args.notes,
            )
            print(pid)
            return 0
        if subcmd == "org-add":
            oid = add_org(brain_dir, name=args.name, source=args.source, sector=args.sector, website=args.website, notes=args.notes)
            print(oid)
            return 0
        if subcmd == "room-add":
            rid = add_room(
                brain_dir,
                name=args.name,
                source=args.source,
                starts_at=args.starts_at,
                location=args.location,
                room_kind=args.kind,
                door_status=args.door_status,
                url=args.url,
                notes=args.notes,
            )
            print(rid)
            return 0
        if subcmd == "edge-add":
            sid, did = add_edge(
                brain_dir,
                src=args.src,
                dst=args.dst,
                edge_type=args.type,
                source=args.source,
                degree=args.degree,
                confidence=args.confidence,
            )
            print(f"{sid} --[{args.type}]--> {did}")
            return 0
        if subcmd == "touch":
            tid = log_touch(
                brain_dir,
                person=args.person,
                channel=args.channel,
                summary=args.summary,
                source=args.source,
                direction=args.direction,
                touched_at=args.at,
                next_step=args.next_step,
            )
            print(f"touch:{tid}")
            return 0
        if subcmd == "proof-add":
            pid = add_proof(
                brain_dir,
                title=args.title,
                evidence_ref=args.evidence_ref,
                source=args.source,
                proof_kind=args.kind,
                entity=args.entity,
                verified=args.verified,
                verified_by=args.verified_by,
                notes=args.notes,
            )
            if args.json:
                print(json.dumps({"id": pid, "verified": bool(args.verified)}))
            else:
                print(f"proof:{pid}")
            return 0
        if subcmd == "proof-verify":
            res = verify_proof(brain_dir, args.proof_id, source=args.source, verified_by=args.verified_by)
            print(json.dumps(res))
            return 0
        if subcmd == "snapshot":
            out_p = Path(args.out).expanduser() if args.out else None
            res = snapshot_people(brain_dir, out_path=out_p)
            if args.json:
                print(json.dumps(res))
            else:
                print(f"snapshot: {res['snapshot']} ({res['size_bytes']} bytes, quick_check={res['quick_check']})")
            return 0
        if subcmd == "stage-set":
            res = set_stage(
                brain_dir,
                person=args.person,
                stage=args.stage,
                source=args.source,
                next_step=args.next_step,
                due_date=args.due,
                confirm=args.confirm,
            )
            print(json.dumps(res))
            return 0
        if subcmd == "stage-confirm":
            res = confirm_stage(brain_dir, args.hist_id, source=args.source)
            print(json.dumps(res))
            return 0
        if subcmd == "brief":
            data = person_brief(brain_dir, args.person)
            if args.json:
                print(json.dumps(data, indent=2))
            else:
                p = data["person"]
                print(f"{p['name']} ({p['id']}) · warmth {p['warmth']}/3 · {p['verify_status']}")
                if p.get("headline"):
                    print(f"  {p['headline']}")
                if data["roles"]:
                    print("Roles: " + "; ".join(f"{r['title']} @ {r['org_name']} [{r['source_url']}]" for r in data["roles"]))
                if data["intro_paths"]:
                    for i, path in enumerate(data["intro_paths"], 1):
                        hops = " -> ".join(f"{h['from_name']} -[{h['edge_type']}]-> {h['to_name']}" for h in path["hops"])
                        print(f"Intro {i} (cost {path['cost']}): {hops}")
                else:
                    print("Intro: no warm path from Self yet")
                for t in data["touches"][:5]:
                    print(f"Touch {t['touched_at']} ({t['channel']}): {t['summary']} [{t['source_ref']}]")
            return 0
        if subcmd == "intro":
            paths = shortest_paths(brain_dir, args.target, start=args.start, max_depth=args.max_depth)
            if args.json:
                print(json.dumps(paths, indent=2))
            elif not paths:
                print(f"no warm path found to {args.target}")
            else:
                for i, path in enumerate(paths, 1):
                    chain = " -> ".join(
                        f"{h['from_name']} -[{h['edge_type']} | {h['source_url']}]-> {h['to_name']}" for h in path["hops"]
                    )
                    print(f"Path {i} (cost {path['cost']}): {chain}")
            return 0
        if subcmd == "gaps":
            gaps = find_gaps(brain_dir, max_depth=args.max_depth)
            if args.json:
                print(json.dumps(gaps, indent=2))
            else:
                for g in gaps:
                    print(f"{g['name']} ({g['id']}) · {g['missing']}")
            return 0
        if subcmd == "dnc-add":
            h = dnc_add(brain_dir, kind=args.kind, value=args.value, reason=args.reason)
            print(f"dnc:{h[:12]}")
            return 0
        if subcmd == "dnc-check":
            blocked = dnc_check(brain_dir, name=args.name, email=args.email, profile_url=args.profile_url)
            print("BLOCKED" if blocked else "ok")
            return 1 if blocked else 0
        if subcmd == "forget":
            res = forget_person(brain_dir, args.person, reason=args.reason, index=resolve_paths(getattr(args, "profile", None), getattr(args, "dir", None))[2])
            print(json.dumps(res))
            return 0
        if subcmd == "enrich":
            res = enrich_entity(brain_dir, args.entity, adapter=args.adapter, url=args.url, dry_run=args.dry_run)
            if args.json:
                print(json.dumps(res, indent=2))
            else:
                print(f"enriched {res['name']} via {res['adapter']} ({len(res['facts'])} fact(s))")
                for f in res["facts"]:
                    print(f"  {f['field']}: {f['value']} [{f['source_url']}]")
            return 0
        if subcmd == "import":
            res = import_people_file(brain_dir, Path(args.path))
            if args.json:
                print(json.dumps(res, indent=2))
            else:
                print(f"imported={res['imported']} rejected={res['rejected']} merge_queued={res['merge_queued']}")
                if res.get("rejects_file"):
                    print(f"  rejects: {res['rejects_file']}")
            return 0
        if subcmd == "merge-queue":
            rows = list_merge_queue(brain_dir)
            if args.json:
                print(json.dumps(rows, indent=2))
            elif not rows:
                print("merge-queue: empty")
            else:
                for r in rows:
                    print(f"#{r['id']} {r['left_name']} ({r['left_id']}) <-> {r['right_name']} ({r['right_id']}) · score {r['score']} · {r['reason']}")
            return 0
        if subcmd == "merge":
            res = merge_people(brain_dir, args.keep, args.drop, source=args.source)
            print(json.dumps(res))
            return 0
    except PeopleError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="khudi", description="Khudi: your AI learns how you like things done, in your own words. Use `khudi help` for your skills and examples. Start with `khudi init`.")
    p.add_argument("--version", action="version", version=f"khudi {__version__}")
    sub = p.add_subparsers(dest="cmd")

    def add_common(sp: argparse.ArgumentParser) -> None:
        sp.add_argument("--profile", help="Profile name (default: active profile in khudi.toml)")
        sp.add_argument("--dir", help="Explicit brain/wisdoms directory override")

    sub.add_parser("help", help="Show your layers and how to ask for their skills")
    sp_init = sub.add_parser("init", help="Create your memory and connect your AI apps")
    add_common(sp_init)
    sp_init.add_argument("--all-harnesses", action="store_true", help="Create skill/rule links for all supported harnesses")
    sp_init.add_argument("--no-hooks", action="store_true", help="Sync skills only, skipping rules, hooks and MCP")
    sp_init.add_argument("--with", dest="with_layers", metavar="LAYERS", help="Turn on these layers too, for example people,day")
    sp_init.add_argument("--all", action="store_true", help="Turn on every bundled layer")
    sp_init.add_argument("--replace-brain", action="store_true", help="Allow moving an existing profile to a different brain directory")
    sp_init.add_argument("--starters", nargs="?", const="all", metavar="NAMES", help="Start with Khudi's eight suggested principles, or only the ones named")
    sp_init.set_defaults(func=cmd_init)

    sp_rem = sub.add_parser("remember", help="Log a correction or preference: the user's exact words, and what to do from now on")
    add_common(sp_rem)
    sp_rem.add_argument("quote", help="The user's exact words (or team decision summary with --repo)")
    sp_rem.add_argument("--call", default="", help="What was settled. Omit with --did to keep a case without a standing instruction")
    sp_rem.add_argument("--kind", choices=KINDS, default=None, help="rule = never break, taste = preference, decision = settled choice (default: taste, or decision with --repo)")
    sp_rem.add_argument("--topic", default="global", help="Topic, for example writing or money (comma-separated for several)")
    sp_rem.add_argument("--read", default="", help="Your interpretation, stored apart from their words")
    sp_rem.add_argument("--did", default="", help="After a correction: what was asked, and what you handed over")
    sp_rem.add_argument("--cause", default="", help="Why you did it that way: the habit, the skill, or the wrong guess")
    sp_rem.add_argument("--next", dest="next_time", default="", help="What you will do before the next such task, so that it does not happen again")
    sp_rem.add_argument("--scope", default="global", help="Limit it to one project, for example repo/my-app")
    sp_rem.add_argument("--supersedes", default="", metavar="ID", help="Entry this replaces")
    sp_rem.add_argument("--money", default="", metavar="WHY", help="Allow an amount of money in this entry, and say why it matters")
    sp_rem.add_argument("--by", default="agent", help="Who is writing this")
    sp_rem.add_argument("--source", default="chat", help="Where it was said (with --repo, cite a PR, issue, commit, doc, or dated team decision)")
    sp_rem.add_argument("--app", default="", help="Optional AI app where this happened (for example Claude Code or Codex)")
    sp_rem.add_argument("--model", default="", help="Optional model name, so Dreaming can separate timeless tastes from single-model quirks")
    sp_rem.add_argument("--inbox", help="Write to inbox-<host>.md, for a second computer")
    sp_rem.add_argument("--repo", action="store_true", help="Write a voice-safe shared case file into this Git repository's .khudi/cases/ instead of personal log.md")
    sp_rem.add_argument("--repo-path", default="", metavar="DIR", help="Repository directory override for --repo (default: current directory)")
    sp_rem.add_argument("--author", default="", help="With --repo: optional named team/PR attribution for an explicit quote (never 'User'); omit for house text")
    sp_rem.add_argument("--memo", default="", help="With --repo: optional clean record text (when using quote: house text)")
    sp_rem.add_argument("--context", default="", help="With --repo: where this case applies")
    sp_rem.add_argument("--limits", default="", help="With --repo: where this rule stops applying")
    sp_rem.add_argument("--counterexample", default="", help="With --repo: a real case where breaking it was right")
    sp_rem.add_argument("--dry-run", action="store_true", help="Check without writing")
    sp_rem.set_defaults(func=cmd_remember)

    sp_run = sub.add_parser("run", help="Run a layer's tool, wherever the layer is installed")
    sp_run.add_argument("layer", help="Layer name")
    sp_run.add_argument("args", nargs=argparse.REMAINDER, help="Tool name if the layer has several, then the tool's own options")
    sp_run.set_defaults(func=cmd_run)

    sp_st = sub.add_parser("starters", help="Show Khudi's eight suggested principles, or add the ones you agree with")
    add_common(sp_st)
    st_sub = sp_st.add_subparsers(dest="starters_cmd")
    st_add = st_sub.add_parser("add", help="Add some by name, or 'all'")
    st_add.add_argument("names", nargs="+")
    sp_st.set_defaults(func=cmd_starters)

    sp_sync = sub.add_parser("sync", help="Make every AI app match khudi.toml")
    add_common(sp_sync)
    sp_sync.add_argument("--all-harnesses", action="store_true", help="Create skill/rule links for all supported harnesses")
    sp_sync.add_argument("--no-hooks", action="store_true", help="Sync skills only, skipping rules, hooks and MCP")
    sp_sync.set_defaults(func=cmd_sync)

    sp_app = sub.add_parser("append", help="Add a full log entry from a file. For everyday use, see remember")
    add_common(sp_app)
    sp_app.add_argument("--file", help="Markdown file containing the entry (default: stdin)")
    sp_app.add_argument("--dry-run", action="store_true", help="Validate without writing")
    sp_app.add_argument("--inbox", help="Append to inbox-<host>.md instead of log.md")
    sp_app.add_argument("--allow-unlabelled-read", action="store_true", help="Skip strict **Read:** interpretation check")
    sp_app.set_defaults(func=cmd_append)

    sp_mi = sub.add_parser("merge-inbox", help="Bring in entries written on your other computers")
    add_common(sp_mi)
    sp_mi.add_argument("--check", action="store_true", help="Dry run: report what would merge without changing files")
    sp_mi.add_argument("--json", action="store_true", help="Output structured JSON")
    sp_mi.set_defaults(func=cmd_merge_inbox)

    sp_lint = sub.add_parser("lint", help="Check that your memory files are consistent")
    add_common(sp_lint)
    sp_lint.add_argument("--repo", action="store_true", help="Validate this Git repository's shared .khudi/ case law (works standalone in CI)")
    sp_lint.add_argument("--repo-path", default="", metavar="DIR", help="Repository directory override for --repo (default: current directory)")
    sp_lint.add_argument("--leak-check", action="store_true", help="Scan for accidental emails, phone numbers, PANs, or secrets")
    sp_lint.add_argument("--leaks-only", action="store_true", help="Scan any layer or folder tree for secrets/contacts without requiring log.md")
    sp_lint.add_argument("--rebase", action="store_true", help="Reset baseline against current brain files")
    sp_lint.add_argument("--no-state", action="store_true", help="Do not write or update host baseline state")
    sp_lint.add_argument("--state", help="Override baseline state JSON path")
    sp_lint.add_argument("--accept-line", type=int, help="Accept one reviewed edit on log.md line N")
    sp_lint.add_argument("--reason", help="Reason for --accept-line")
    sp_lint.add_argument("--by", help="Reviewer name for --accept-line")
    sp_lint.set_defaults(func=cmd_lint)

    sp_hyd = sub.add_parser("hydrate", help="Show what your AI is given before it answers")
    add_common(sp_hyd)
    sp_hyd.add_argument("query", nargs="*", help="Search query or question")
    sp_hyd.add_argument("--ref", help="List sources for wisdom:N or read an exact personal case ID offline")
    sp_hyd.add_argument("--task", help="Task type boost (e.g. drafting-comms)")
    sp_hyd.add_argument("--scope", help="Workspace scope override (default: detect repo/dir)")
    sp_hyd.add_argument("--cwd", help="Workspace or repository directory to inspect for scope and trusted .khudi/ case law")
    sp_hyd.add_argument("--session", help="Rolling session id for query blending and variety damping")
    sp_hyd.add_argument("--exclude-ids", help="Comma-separated hit IDs to damp as already seen")
    sp_hyd.add_argument("--limit", type=int, default=8, help="Max results (default: 8)")
    sp_hyd.add_argument("--json", action="store_true", help="Output structured JSON")
    sp_hyd.add_argument("--no-core", action="store_true", help="Search hits only, without Core Principles and standing rules")
    sp_hyd.add_argument("--no-nudges", action="store_true", help="Suppress Dreaming and Update nudges")
    sp_hyd.add_argument("--offline", action="store_true", help="Do not fetch upstream updates on expired cache")
    sp_hyd.set_defaults(func=cmd_hydrate)

    def add_repo_common(sp: argparse.ArgumentParser) -> None:
        sp.add_argument("--profile", default=argparse.SUPPRESS, help="Profile name")
        sp.add_argument("--dir", default=argparse.SUPPRESS, help="Explicit brain directory override")

    from . import project
    project.add_commands(sub.add_parser("project", help="Link reviewed cases across trusted repositories on this computer"))
    sp_repo = sub.add_parser("repo", help="Manage shared per-repo case law (.khudi/) in a Git repository")
    add_common(sp_repo)
    repo_sub = sp_repo.add_subparsers(dest="repo_cmd", required=True)

    r_init = repo_sub.add_parser("init", help="Create .khudi/cases/ and repo.toml inside this Git repository")
    add_repo_common(r_init)
    r_init.add_argument("path", nargs="?", default=None, help="Repository path (default: current directory)")

    r_status = repo_sub.add_parser("status", help="Show per-repo .khudi/ trust state, case counts, and pending files")
    add_repo_common(r_status)
    r_status.add_argument("path", nargs="?", default=None, help="Repository path (default: current directory)")
    r_status.add_argument("--json", action="store_true", help="Output structured JSON")

    r_rev = repo_sub.add_parser("review", help="Print untrusted or changed .khudi/ files before trusting them")
    add_repo_common(r_rev)
    r_rev.add_argument("path", nargs="?", default=None, help="Repository path (default: current directory)")
    r_rev.add_argument("--json", action="store_true", help="Output structured JSON")

    r_trust = repo_sub.add_parser("trust", help="Trust this repository's reviewed .khudi/ files on this computer")
    add_repo_common(r_trust)
    r_trust.add_argument("path", nargs="?", default=None, help="Repository path (default: current directory)")
    r_trust.add_argument("--follow", action="store_true", help="Automatically trust future committed .khudi/ changes in this private team repository")

    r_untrust = repo_sub.add_parser("untrust", help="Revoke trust for this repository and delete its local index")
    add_repo_common(r_untrust)
    r_untrust.add_argument("path", nargs="?", default=None, help="Repository path (default: current directory)")

    r_share = repo_sub.add_parser("share", help="Share one personal log entry into .khudi/cases/ with personal voice stripped by default")
    add_repo_common(r_share)
    r_share.add_argument("entry_id", nargs="?", default=None, help="Personal log.md entry ID (YYYY-MM-DD-slug); omit with --list")
    r_share.add_argument("--list", action="store_true", help="List personal cases scoped to this repository that are not shared yet")
    r_share.add_argument("--json", action="store_true", help="Output structured JSON for --list")
    r_share.add_argument("--path", default=None, help="Repository path (default: current directory)")
    r_share.add_argument("--source", default="", help="Shared source reference (e.g. PR #412 or docs/adr/004.md)")
    r_share.add_argument("--keep-quote", action="store_true", help="Keep the quote text instead of switching to house text (requires --author)")
    r_share.add_argument("--author", default="", help="Attribution label when using --keep-quote (never 'User')")
    r_share.add_argument("--dry-run", action="store_true", help="Preview the sanitized repo case without writing")

    r_sup = repo_sub.add_parser("supersede", help="Mark a repo case status: superseded, optionally creating its replacement")
    add_repo_common(r_sup)
    r_sup.add_argument("target_id", help="Existing repo case ID in .khudi/cases/")
    r_sup.add_argument("--path", default=None, help="Repository path (default: current directory)")
    r_sup.add_argument("--call", default="", help="Optional replacement call to create a superseding case file")
    r_sup.add_argument("--quote", default="", help="Optional replacement summary or quote text")
    r_sup.add_argument("--kind", choices=KINDS, default="decision", help="Kind for replacement case (default: decision)")
    r_sup.add_argument("--topic", default="general", help="Topic for replacement case")
    r_sup.add_argument("--source", default="", help="Shared source for replacement case")
    r_sup.add_argument("--author", default="", help="Optional non-User attribution for replacement quote")
    r_sup.add_argument("--read", default="", help="Agent interpretation for replacement case")
    r_sup.add_argument("--did", default="", help="Incident detail for replacement case")
    r_sup.add_argument("--cause", default="", help="Cause for replacement case")
    r_sup.add_argument("--next", dest="next_time", default="", help="Next-time check for replacement case")
    r_sup.add_argument("--context", default="", help="Context for replacement case")
    r_sup.add_argument("--limits", default="", help="Limits for replacement case")
    r_sup.add_argument("--counterexample", default="", help="Counterexample for replacement case")
    for command in (sp_rem, r_sup):
        command.add_argument("--surface", default="", help="Repository case: affected path or interface, e.g. events/feed")
        command.add_argument("--share-with", action="append", metavar="REPO", help="Offer a case to this repository for local review. Repeat for each recipient.")
    r_sup.add_argument("--dry-run", action="store_true", help="Validate without changing files")

    sp_repo.set_defaults(func=cmd_repo)

    sp_hook = sub.add_parser("hook", help="Used by AI apps that run a command when a chat opens")
    add_common(sp_hook)
    sp_hook.add_argument("query", nargs="*", help="Optional prompt text (otherwise read from stdin / JSON prompt)")
    sp_hook.add_argument("--scope", help="Workspace scope override")
    sp_hook.add_argument("--session", help="Session key override")
    sp_hook.add_argument("--limit", type=int, default=6, help="Max results (default: 6)")
    sp_hook.add_argument("--json", action="store_true", help="Output JSON with additionalContext")
    sp_hook.add_argument("--offline", action="store_true", help="Do not fetch upstream updates on expired cache")
    sp_hook.set_defaults(func=cmd_hook)

    sp_mcp = sub.add_parser("mcp", help="Serve Khudi over MCP or inspect local connection profiles")
    add_common(sp_mcp)
    sp_mcp.add_argument("--cwd", default=None, metavar="DIR", help="Default workspace or Git repository path for this MCP server")
    sp_mcp.set_defaults(func=cmd_mcp)
    actions = sp_mcp.add_subparsers(dest="mcp_action")

    def _add_scope(p: argparse.ArgumentParser) -> None:
        p.add_argument("--here", action="store_true", help="Target workspace-scoped MCP configs in the current folder")
        p.add_argument("--project", metavar="DIR", help="Target workspace-scoped MCP configs in DIR")

    t3 = actions.add_parser("t3", help="Inspect T3 Code memory connections and preview sharing without changing settings")
    scope = t3.add_mutually_exclusive_group()
    scope.add_argument("--project-id", metavar="ID", help="Preview one T3 project, including its agents")
    scope.add_argument("--environment", action="store_true", help="Preview all projects on this T3 environment")
    t3.add_argument("--json", action="store_true", help="Show the proposed T3 tool arguments when available")
    p_list = actions.add_parser("list", help="Check portable servers against detected apps without connecting")
    _add_scope(p_list)
    p_sync = actions.add_parser("sync", help="Apply your MCP settings without changing hooks or rules")
    _add_scope(p_sync)
    connect = actions.add_parser("add", help="Save an HTTPS service in a local profile for review")
    connect.add_argument("name")
    connect.add_argument("--url", help="Public provider URL, without credentials")
    connect.add_argument("--url-env", metavar="VAR", help="Host-local secret variable name for a signed HTTPS URL (never stored in mcp.toml)")
    connect.add_argument("--header-env", action="append", default=[], metavar="HEADER=VAR", help="Map an HTTP header to a host-local secret variable (repeatable)")
    connect.add_argument("--apps", required=True, nargs="+", choices=sorted(connections.paths()))
    connect.add_argument("--profile", dest="mcp_profile", metavar="PROFILE", default="default", help="MCP profile to add to (default: default)")
    p_prof = actions.add_parser("profiles", help="List your private MCP profiles")
    _add_scope(p_prof)
    use = actions.add_parser("use", help="Preview a profile switch, or choose off to disconnect managed services")
    use.add_argument("name")
    use.add_argument("--apply", metavar="REVIEW", help="Apply the exact profile shown by the preview")
    _add_scope(use)
    legacy = actions.add_parser("legacy", help="Inspect old mcp-fleet groups without importing them")
    legacy.add_argument("name", nargs="?")
    imp_leg = actions.add_parser("import-legacy", help="Preview or import server/profile definitions from mcp-fleet into mcp.toml (zero secrets copied)")
    imp_leg.add_argument("--apps", nargs="+", choices=sorted(connections.paths()), help="Default apps for unrestricted servers")
    imp_leg.add_argument("--apply", action="store_true", help="Write the previewed definitions into mcp.toml")
    sec = actions.add_parser("secret", help="Manage host-local MCP secrets (0600, never synced inside ~/.khudi)")
    sec_act = sec.add_subparsers(dest="secret_action", required=True)
    sec_act.add_parser("list", help="List stored secret variable names (never values)")
    sec_set = sec_act.add_parser("set", help="Store a secret value from prompt or stdin (never as a CLI argument)")
    sec_set.add_argument("key")
    sec_unset = sec_act.add_parser("unset", help="Remove a stored secret variable")
    sec_unset.add_argument("key")
    sec_imp = sec_act.add_parser("import-env", help="Import secret variables from a local .env file into host-local 0600 storage")
    sec_imp.add_argument("env_file", help="Path to local .env file (e.g. ~/.cursor/mcp-fleet/urls.env)")
    sec_imp.add_argument("--all", dest="import_all", action="store_true", help="Import all valid keys, not only those referenced in mcp.toml")

    sp_imp = sub.add_parser("import", help="Learn from past chats, after asking you")
    add_common(sp_imp)
    sp_imp.add_argument("path", nargs="?", help="Path to conversations.json, .jsonl, .txt, or Markdown folder")
    sp_imp.add_argument("--discover", action="store_true", help="List available local harness transcripts (metadata only)")
    sp_imp.add_argument("--auto", action="store_true", help="Import discovered local transcripts after user permission")
    sp_imp.add_argument("--sources", help="Comma-separated sources for --auto (e.g. antigravity,claude,codex)")
    sp_imp.add_argument("--json", action="store_true", help="JSON output for --discover")
    sp_imp.add_argument("--out", help="Output staging file (default: <brain>/import-staging.md)")
    sp_imp.set_defaults(func=cmd_import)

    sp_ui = sub.add_parser("ui", help="See your memory in the browser")
    add_common(sp_ui)
    sp_ui.add_argument("--host", default="127.0.0.1", help="Bind address (default: 127.0.0.1)")
    sp_ui.add_argument("--port", type=int, default=8420, help="Port (default: 8420)")
    sp_ui.set_defaults(func=cmd_ui)

    sp_doc = sub.add_parser("doctor", help="Check that everything is connected")
    add_common(sp_doc)
    sp_doc.set_defaults(func=cmd_doctor)

    sp_upd = sub.add_parser("update", help="Check for a new version")
    add_common(sp_upd)
    mode = sp_upd.add_mutually_exclusive_group()
    mode.add_argument("--auto", choices=("on", "off", "status"), help="Daily stable upgrades for a standard uv tool install")
    mode.add_argument("--scheduled", action="store_true", help=argparse.SUPPRESS)
    mode.add_argument("--check", action="store_true", help="Check only and report incoming commits (default)")
    mode.add_argument("--apply", action="store_true", help="Upgrade a standard uv tool or fast-forward a Git checkout, then sync")
    sp_upd.add_argument("--no-fetch", action="store_true", help="Compare against cached origin refs without network fetch")
    sp_upd.add_argument("--exit-code", action="store_true", help="Exit 2 when updates are available")
    sp_upd.set_defaults(func=cmd_update)

    def add_cx_common(sp: argparse.ArgumentParser) -> None:
        sp.add_argument("--profile", default=argparse.SUPPRESS, help="Profile name")
        sp.add_argument("--dir", default=argparse.SUPPRESS, help="Explicit brain directory override")

    sp_cx = sub.add_parser("people", aliases=["codex"], help="People you know, events, and warm introductions (needs the people layer)")
    add_common(sp_cx)
    cx_sub = sp_cx.add_subparsers(dest="cx_cmd", required=True)

    c_init = cx_sub.add_parser("init", help="Initialise brain/people.sqlite from schema")
    add_cx_common(c_init)

    c_padd = cx_sub.add_parser("person-add", help="Add or update a source-cited person")
    add_cx_common(c_padd)
    c_padd.add_argument("--name", required=True)
    c_padd.add_argument("--source", required=True)
    c_padd.add_argument("--headline", default="")
    c_padd.add_argument("--location", default="")
    c_padd.add_argument("--org", default="")
    c_padd.add_argument("--title", default="")
    c_padd.add_argument("--tier", default="")
    c_padd.add_argument("--warmth", type=int, default=0)
    c_padd.add_argument("--warmth-evidence", default="", help="Explicit sourced evidence when setting warmth >= 2")
    c_padd.add_argument("--approachability", choices=("high", "med", "low"), default=None)
    c_padd.add_argument("--verify-status", choices=("VERIFIED", "UNVERIFIED", "STALE"), default=None)
    c_padd.add_argument("--profile-url", default="")
    c_padd.add_argument("--email", default="")
    c_padd.add_argument("--notes", default="")

    c_oadd = cx_sub.add_parser("org-add", help="Add or update a source-cited organisation")
    add_cx_common(c_oadd)
    c_oadd.add_argument("--name", required=True)
    c_oadd.add_argument("--source", required=True)
    c_oadd.add_argument("--sector", default="")
    c_oadd.add_argument("--website", default="")
    c_oadd.add_argument("--notes", default="")

    c_radd = cx_sub.add_parser("room-add", help="Add or update an event room or gathering")
    add_cx_common(c_radd)
    c_radd.add_argument("--name", required=True)
    c_radd.add_argument("--source", required=True)
    c_radd.add_argument("--starts-at", default="")
    c_radd.add_argument("--location", default="")
    c_radd.add_argument("--kind", choices=("professional", "culture", "social", "academic"), default=None)
    c_radd.add_argument("--door-status", choices=("spotted", "invited", "tentative", "booked", "passed", "declined", "done"), default=None)
    c_radd.add_argument("--url", default="")
    c_radd.add_argument("--notes", default="")

    c_eadd = cx_sub.add_parser("edge-add", help="Add a weighted relationship edge between entities")
    add_cx_common(c_eadd)
    c_eadd.add_argument("--src", required=True, help="Source entity id, name, or 'self'")
    c_eadd.add_argument("--dst", required=True, help="Target entity id or name")
    c_eadd.add_argument("--type", required=True, help="Edge type (knows, intro_path, colleague, role_at, attended, ...)")
    c_eadd.add_argument("--source", required=True)
    c_eadd.add_argument("--degree", type=int, default=1)
    c_eadd.add_argument("--confidence", choices=("confirmed", "inferred", "candidate"), default="confirmed")

    c_touch = cx_sub.add_parser("touch", help="Log an interaction with a person")
    add_cx_common(c_touch)
    c_touch.add_argument("person")
    c_touch.add_argument("--channel", required=True)
    c_touch.add_argument("--summary", required=True)
    c_touch.add_argument("--source", required=True)
    c_touch.add_argument("--direction", choices=("one_way", "two_way"), default="one_way", help="two_way only if they answered or you met. It raises warmth")
    c_touch.add_argument("--at", default=None)
    c_touch.add_argument("--next-step", default="")

    c_pradd = cx_sub.add_parser("proof-add", help="Record a Proof artifact (link, screenshot, citation, artifact)")
    add_cx_common(c_pradd)
    c_pradd.add_argument("--title", required=True)
    c_pradd.add_argument("--evidence-ref", required=True, help="URL, screenshot path, or citation")
    c_pradd.add_argument("--kind", choices=("link", "screenshot", "citation", "artifact"), default="link")
    c_pradd.add_argument("--entity", default="", help="Optional linked person/org/room")
    c_pradd.add_argument("--verified", action="store_true")
    c_pradd.add_argument("--verified-by", default="")
    c_pradd.add_argument("--notes", default="")
    c_pradd.add_argument("--source", required=True)
    c_pradd.add_argument("--json", action="store_true")

    c_prv = cx_sub.add_parser("proof-verify", help="Verify an existing Proof artifact by id")
    add_cx_common(c_prv)
    c_prv.add_argument("proof_id", type=int)
    c_prv.add_argument("--verified-by", default="user")
    c_prv.add_argument("--source", required=True)

    c_snap = cx_sub.add_parser("snapshot", help="Create a verified atomic SQLite backup snapshot for safe syncing")
    add_cx_common(c_snap)
    c_snap.add_argument("--out", default=None, help="Output path (default: <brain>/snapshots/people-latest.sqlite)")
    c_snap.add_argument("--json", action="store_true")

    c_sset = cx_sub.add_parser("stage-set", help="Propose or set a pipeline stage (met/active/outcome land as candidate)")
    add_cx_common(c_sset)
    c_sset.add_argument("person")
    c_sset.add_argument("--stage", required=True, choices=("catalogued", "warm", "met", "active", "paused", "outcome"))
    c_sset.add_argument("--source", required=True)
    c_sset.add_argument("--next-step", default="")
    c_sset.add_argument("--due", default="")
    c_sset.add_argument("--confirm", action="store_true")

    c_sconf = cx_sub.add_parser("stage-confirm", help="Confirm a pending candidate stage row by id")
    add_cx_common(c_sconf)
    c_sconf.add_argument("hist_id", type=int)
    c_sconf.add_argument("--source", required=True)

    c_brief = cx_sub.add_parser("brief", help="Print a cited one-page brief + top warm-intro paths")
    add_cx_common(c_brief)
    c_brief.add_argument("person")
    c_brief.add_argument("--json", action="store_true")

    c_intro = cx_sub.add_parser("intro", help="Find shortest weighted warm-intro paths from Self")
    add_cx_common(c_intro)
    c_intro.add_argument("target")
    c_intro.add_argument("--start", default="e_self")
    c_intro.add_argument("--max-depth", type=int, default=4)
    c_intro.add_argument("--json", action="store_true")

    c_gaps = cx_sub.add_parser("gaps", help="List contacts with no warm-intro path from Self")
    add_cx_common(c_gaps)
    c_gaps.add_argument("--max-depth", type=int, default=4)
    c_gaps.add_argument("--json", action="store_true")

    c_dadd = cx_sub.add_parser("dnc-add", help="Add a hashed do-not-contact identifier")
    add_cx_common(c_dadd)
    c_dadd.add_argument("--kind", required=True, choices=("name", "email", "profile_url"))
    c_dadd.add_argument("--value", required=True)
    c_dadd.add_argument("--reason", default="request")

    c_dchk = cx_sub.add_parser("dnc-check", help="Check whether a name/email/url is suppressed (exit 1 if blocked)")
    add_cx_common(c_dchk)
    c_dchk.add_argument("--name", default="")
    c_dchk.add_argument("--email", default="")
    c_dchk.add_argument("--profile-url", default="")

    c_forget = cx_sub.add_parser("forget", help="Hard-delete a person and record a fail-closed DNC hash")
    add_cx_common(c_forget)
    c_forget.add_argument("person")
    c_forget.add_argument("--reason", default="request")

    c_enr = cx_sub.add_parser("enrich", help="Enrich an entity via polite webfetch (robots.txt aware) or wayback CDX")
    add_cx_common(c_enr)
    c_enr.add_argument("entity")
    c_enr.add_argument("--adapter", required=True, choices=("webfetch", "wayback"))
    c_enr.add_argument("--url", default="")
    c_enr.add_argument("--dry-run", action="store_true")
    c_enr.add_argument("--json", action="store_true")

    c_imp = cx_sub.add_parser("import", help="Bulk-import CSV or JSONL people with mandatory source_url and .rejects.csv")
    add_cx_common(c_imp)
    c_imp.add_argument("path")
    c_imp.add_argument("--json", action="store_true")

    c_mq = cx_sub.add_parser("merge-queue", help="List open fuzzy duplicate candidates awaiting explicit review")
    add_cx_common(c_mq)
    c_mq.add_argument("--json", action="store_true")

    c_mrg = cx_sub.add_parser("merge", help="Explicitly merge DROP person into KEEP person")
    add_cx_common(c_mrg)
    c_mrg.add_argument("keep")
    c_mrg.add_argument("drop")
    c_mrg.add_argument("--source", required=True)

    sp_cx.set_defaults(func=cmd_people)

    def add_layer_common(sp: argparse.ArgumentParser) -> None:
        sp.add_argument("--profile", default=argparse.SUPPRESS, help="Profile name")
        sp.add_argument("--dir", default=argparse.SUPPRESS, help="Explicit brain directory override")

    sp_lay = sub.add_parser("layer", help="Add, make, check, and share layers: skills together with the tools they need")
    add_common(sp_lay)
    lay_sub = sp_lay.add_subparsers(dest="layer_cmd", required=True)

    l_add = lay_sub.add_parser("add", help="Turn on a layer: a bundled name, owner/repo, git URL, or folder")
    add_layer_common(l_add)
    l_add.add_argument("spec", nargs="+", metavar="layer", help="A bundled name, owner/repo, owner/repo@skill,skill, a web address, or ./folder. A whole `npx skills add ...` line works too")
    l_add.add_argument("--skill", action="append", default=[], metavar="NAME", help="Only this skill from a collection (can be repeated). The same as owner/repo@name")
    l_add.add_argument("--layer", help="Choose a layer from the repository's layers/ directory")
    l_add.add_argument("--list", action="store_true", help="Show which skills are in it, and add nothing")
    l_add.add_argument("--override", action="store_true", help="Allow this layer to replace skills you already have")

    l_list = lay_sub.add_parser("list", help="Show the layers that are on")
    add_layer_common(l_list)
    l_list.add_argument("--all", action="store_true", help="Also show bundled layers that are off")
    l_list.add_argument("--json", action="store_true", help="Output structured JSON")

    l_upd = lay_sub.add_parser("update", help="Update one layer, or all of them")
    add_layer_common(l_upd)
    mode = l_upd.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Compare Git revisions without fetching or changing files")
    mode.add_argument("--apply", action="store_true", help="Approve updating the selected layers without prompting")
    l_upd.add_argument("--no-hooks", action="store_true", help="Sync skills only after updating")
    l_upd.add_argument("spec", nargs="?", default=None, help="Optional layer identifier (default: all)")

    l_rem = lay_sub.add_parser("remove", help="Turn a layer off. Your brain is never touched")
    add_layer_common(l_rem)
    l_rem.add_argument("spec", help="The name you added it with")

    l_deps = lay_sub.add_parser("install-deps", help="Install the programs a layer needs, after asking")
    add_layer_common(l_deps)
    l_deps.add_argument("spec", help="Layer identifier")
    l_deps.add_argument("--yes", "-y", action="store_true", help="Confirm executing the suggested package manager command")

    l_new = lay_sub.add_parser("new", help="Start your own layer from a small working example")
    add_layer_common(l_new)
    l_new.add_argument("name", help="Lowercase name, for example meal-plan")
    l_new.add_argument("--from", dest="skill", default="", metavar="SKILL", help="Start from a skill you already have, by name or folder")
    l_new.add_argument("--into", default=".", help="Folder to make it in (default: here)")

    l_data = lay_sub.add_parser("data", help="Print the private folder where a layer keeps what it makes for you")
    add_layer_common(l_data)
    l_data.add_argument("spec", help="Layer name")

    l_chk = lay_sub.add_parser("check", help="Check that a layer is safe and ready to share")
    add_layer_common(l_chk)
    l_chk.add_argument("path", nargs="?", default=".", help="Layer folder (default: here)")
    l_chk.add_argument("--no-tests", action="store_true", help="Do not run the layer's tests")

    l_find = lay_sub.add_parser("find", help="Search GitHub for shared layers. Sends only the words you type")
    add_layer_common(l_find)
    l_find.add_argument("words", nargs="*")

    sp_lay.set_defaults(func=cmd_layer)

    sp_test = sub.add_parser("test", help="Find out whether a skill really helps: ask an AI the same things with it and without it")
    add_common(sp_test)
    sp_test.add_argument("target", nargs="?", default=".", help="A skill or layer by name, or its folder (default: here)")
    sp_test.add_argument("--open", action="store_true", help="Go ahead even if Khudi can't keep your own files out of reach. Only for skills you trust")
    sp_test.add_argument("--go", action="store_true", help="Run it, on your own AI account. Without this it only shows what it would ask")
    sp_test.add_argument("--record", action="store_true", help="Show the last full run in your layer's README. Only scores are written")
    sp_test.add_argument("--case", action="append", default=[], metavar="NAME", help="Only this request (can be repeated)")
    sp_test.add_argument("--split", choices=("all", "evolve", "held_out"), default="all", help="Which split to run: evolve, held_out, or all (default: all)")
    sp_test.add_argument("--runs", type=_count, default=3, help="How often to ask each request (default: 3)")
    sp_test.add_argument("--app", default="", help=f"Which AI app: {', '.join(APPS)}, or one you describe in khudi.toml")
    sp_test.add_argument("--model", default="", help="Model for the answers (default: the app's own)")
    sp_test.add_argument("--matrix", default="", metavar="SPECS", help="Comma-separated app[:model] list for pooled multi-model testing, e.g. claude:haiku,codex")
    sp_test.add_argument("--judge-model", default="", help="Model for the grading (default: the app's own choice)")
    sp_test.add_argument("--jobs", type=_count, default=3, help="How many to run at once (default: 3)")
    sp_test.add_argument("--history", action="store_true", help="Show the skill's improvement memory (sim.json) and spend nothing")
    sp_test.add_argument("--problem", default="", help="Root-cause problem ID (e.g. P1) or new problem description to log in sim.json")
    sp_test.add_argument("--what", default="", help="What edit was made or tried for this problem")
    sp_test.add_argument("--rationale", default="", help="Why this edit was expected to solve the root cause")
    sp_test.add_argument("--predict", action="append", default=[], metavar="CASE", help="Case name predicted to be fixed before evaluation (repeatable)")
    sp_test.add_argument("--outcome", choices=ev.SIM_OUTCOMES, default="pending", help="Your decision about this edit (default: pending). Does not install or undo it")
    sp_test.add_argument("--log-id", default="", metavar="ID", help="Optional log.md entry ID that motivated this skill change")
    sp_test.set_defaults(func=cmd_test)

    sp_drm = sub.add_parser("dream", help="When your AI last looked for patterns")
    add_common(sp_drm)
    drm_grp = sp_drm.add_mutually_exclusive_group()
    drm_grp.add_argument("--cases", action="store_true", help="Read recent cases before seeing earlier interpretations")
    drm_grp.add_argument("--status", action="store_true", help="Show Dreaming state, cutoffs, and any handback")
    drm_grp.add_argument("--mark-done", action="store_true", help="Mark Dreaming pass complete and advance cutoffs")
    drm_grp.add_argument("--handback", metavar="REASON", help="Record failed/blocked run without advancing cutoffs")
    drm_grp.add_argument("--withdraw", metavar="TOPIC", help="Preview withdrawing one playbook line. Other guidance stays intact")
    sp_drm.add_argument("--line", default="", metavar="ID", help="Exact line from the --withdraw preview")
    sp_drm.add_argument("--expected", default="", metavar="REV", help="Revision from the preview")
    sp_drm.add_argument("--confirm", action="store_true", help="Withdraw the reviewed line and remember the objection")
    drm_grp.add_argument("--try-playbook", metavar="TOPIC", help="Check a proposed global line locally. Writes nothing to memory")
    sp_drm.add_argument("--text", default="", help="Proposed playbook line")
    sp_drm.add_argument("--source", action="append", metavar="ID", help="An existing global case. Repeat for each source")
    sp_drm.add_argument("--check", action="append", metavar="REQUEST", help="Trial request. Include an exception")
    drm_grp.add_argument("--index", action="store_true", help="File every new log entry in index.md, by tag and topic")
    sp_drm.add_argument("--cutoff", default=None, help="Explicit cutoff timestamp or YYYY-MM-DD for --mark-done")
    sp_drm.add_argument("--summary", default="", help="Brief summary for --mark-done")
    sp_drm.add_argument("--json", action="store_true", help="Output structured JSON")
    sp_drm.set_defaults(func=cmd_dream)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    words = sys.argv[1:] if argv is None else argv
    try:
        args = parser.parse_args(words)
    except SystemExit as e:
        if words[:1] == ["hook"]:
            return 0  # even a mistyped hook must not block the user's message
        raise e
    if args.cmd == "update" and (args.auto or args.scheduled or args.apply):
        from . import automatic
        if args.no_fetch or args.exit_code:
            parser.error("--no-fetch and --exit-code are for checks only")
        if args.auto or args.scheduled or automatic.uv_launcher():
            if args.profile or args.dir:
                parser.error("Updates apply to this installation. Omit --profile and --dir.")
            code, message = automatic.update(args.auto or ("scheduled" if args.scheduled else "apply"))
            print(message, file=sys.stderr if code else sys.stdout)
            return code
    if args.cmd == "hydrate":
        if bool(args.query) == (args.ref is not None):
            parser.error("hydrate needs either a query or --ref ID")
        if args.ref is not None and (args.json or args.task or args.scope):
            parser.error("--ref uses text and the current workspace. Omit --json, --task and --scope.")
    # These previews must not trigger migrations, hook installation or a sync.
    inspect_mcp = args.cmd == "mcp" and args.mcp_action is not None
    preview_layers = args.cmd == "layer" and args.layer_cmd == "update" and not args.apply
    lookup = args.cmd == "hydrate" and args.ref is not None
    inspect_dream = args.cmd == "dream" and (args.withdraw is not None or args.try_playbook is not None)
    if args.cmd == "dream":
        if (args.line or args.expected or args.confirm) and args.withdraw is None:
            parser.error("--line, --expected and --confirm require --withdraw")
        if (args.source or args.text or args.check) and args.try_playbook is None:
            parser.error("--source, --text and --check require --try-playbook")
    if args.cmd == "help" or inspect_mcp or preview_layers or lookup or inspect_dream:
        try:
            if inspect_dream:
                code = cmd_dream(args)
                if code == 0 and args.confirm and resolve_paths(args.profile, args.dir)[1].resolve() == active_brain():
                    _refresh_memory()
                return code
            if lookup:
                return cmd_hydrate(args)
            if inspect_mcp:
                if args.profile or args.dir:
                    raise ConfigError("Memory options do not select tools. Use khudi mcp add NAME --profile PROFILE or khudi mcp use PROFILE.")
                ws = Path(args.project) if getattr(args, "project", None) else (Path.cwd() if getattr(args, "here", False) else None)
                if args.mcp_action == "t3":
                    connections.show_t3(args.project_id, args.environment, args.json)
                    return 0
                if args.mcp_action == "profiles":
                    connections.show(project=ws)
                    return 0
                if args.mcp_action == "use":
                    return _connections(args.apply is not None, args.name, args.apply, project=ws)
                if args.mcp_action == "legacy":
                    connections.show_legacy(args.name)
                    return 0
                if args.mcp_action == "import-legacy":
                    for line in connections.import_legacy(apps=args.apps, apply=args.apply):
                        print(line)
                    return 0
                if args.mcp_action == "secret":
                    if args.secret_action == "list":
                        names = connections.secret_list()
                        print("Host-local MCP secrets (names only): " + (", ".join(names) if names else "none"))
                        return 0
                    if args.secret_action == "set":
                        import getpass
                        val = getpass.getpass(f"Value for {args.key}: ") if sys.stdin.isatty() else sys.stdin.read()
                        connections.secret_set(args.key, val)
                        return 0
                    if args.secret_action == "unset":
                        connections.secret_unset(args.key)
                        return 0
                    if args.secret_action == "import-env":
                        connections.secret_import_env(Path(args.env_file), only_referenced=not args.import_all)
                        return 0
                if args.mcp_action == "add":
                    hdrs: dict[str, str] = {}
                    for raw in args.header_env or []:
                        if "=" not in raw:
                            raise ConfigError("Use --header-env HeaderName=SECRET_VAR.")
                        hk, sk = raw.split("=", 1)
                        hdrs[hk.strip()] = sk.strip()
                    connections.add(args.name, args.url, args.apps, args.mcp_profile, url_env=args.url_env, headers_env=hdrs or None)
                    return 0
                return _connections(args.mcp_action == "sync", project=ws)
            if preview_layers:
                return cmd_layer(args)
            _show_help()
        except (ConfigError, LayerError, OSError) as exc:
            print(f"Could not read your setup: {exc}", file=sys.stderr)
            return 2
        return 0
    if args.cmd is None:
        started = resolve_paths(None, None)[1].is_dir()
        print("Khudi: your memory, skills and tools. At home in any AI.\n")
        print("  Say this in your AI app:  \"What do you know about how I like things done?\"" if started else "  khudi init       set it up (about a minute)")
        print("  khudi help       your layers and how to use them")
        print("  khudi ui         see your memory in the browser\n  khudi doctor     check that every app is connected\n  khudi layer list --all   skills you can add\n  khudi --help     everything else")
        return 0
    if args.cmd == "hook":
        return _run_hook(args)
    if args.cmd == "project":
        return args.func(args)  # Only the local link may change. Never run a migration or sync.
    # These only read the brain or add to it, so they keep working while an upgrade waits for the user.
    safe = {"hydrate", "mcp", "remember", "append", "lint", "doctor", "ui", "dream", "merge-inbox", "repo"}
    try:
        _upgrade_if_due(sync=args.cmd not in ("init", "sync", "update"))
    except UpgradePending as e:
        print(f"khudi: {e}", file=sys.stderr)
        if args.cmd not in safe:
            return 2
    try:
        code = int(args.func(args))
        # A command aimed at another directory must never repoint the user's installed apps.
        if args.cmd in _TOUCHES_MEMORY and not (args.cmd == "dream" and args.cases) and not getattr(args, "repo", False):
            target = resolve_paths(getattr(args, "profile", None), getattr(args, "dir", None))[1]
            if target.resolve() == active_brain():
                _refresh_memory(quiet=args.cmd == "hydrate")
        return code
    except (PeopleError, LayerError, ConfigError, repo_mod.RepoError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except OSError as e:
        if e.errno not in (errno.EROFS, errno.EACCES, errno.EPERM):
            raise
        print(
            f"NOT SAVED: this app does not let commands write to {khudi_home()}. Use the MCP tool khudi_append if you have it. "
            "Otherwise ask the user to let this one command run outside the sandbox. To settle it for good, the user can run `khudi sync` in a terminal.",
            file=sys.stderr,
        )
        return 2


_TOUCHES_MEMORY = {"remember", "append", "merge-inbox", "starters", "dream", "hydrate", "people", "codex", "lint"}


def _refresh_memory(quiet: bool = False) -> None:
    """Every app that reads a rule file starts its next chat with what was just settled."""
    with contextlib.suppress(Exception):  # the memory itself is saved, and the next command tries again
        brain = active_brain()
        failed = refresh_memory(brain) if brain else []
        if failed and not quiet:
            print(f"WARN khudi: these still start with an older copy of your memory, because the file cannot be written: {', '.join(failed)}", file=sys.stderr)


def _upgrade_if_due(*, sync: bool) -> None:
    if migrate_or_explain() and sync:
        said = io.StringIO()
        try:
            with contextlib.redirect_stdout(said):
                _sync_all(argparse.Namespace(profile=None, dir=None))
        except LayerError as exc:
            note = config_path().parent / "upgrade-note.txt"
            if note.is_file():
                with note.open("a", encoding="utf-8") as f:
                    f.write(f"\n{exc}\n")
            raise UpgradePending(str(exc)) from exc
        finally:
            print(said.getvalue(), end="", file=sys.stderr)


def _run_hook(args: argparse.Namespace) -> int:
    """Always exit 0: a failing hook can block the user's message, and a memory problem must never do that."""
    problem = ""
    try:
        _upgrade_if_due(sync=True)
    except Exception as e:  # noqa: BLE001
        problem = str(e)
    try:
        args.func(args)
    except Exception as e:  # noqa: BLE001
        problem = problem or f"{type(e).__name__}: {e}"
    if problem:
        _print_hook_context([f"[khudi] Memory needs attention. Tell the user once, briefly: {problem}"], args.json)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
