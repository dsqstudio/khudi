"""khudi CLI implementation — local, portable, Markdown-first RSI memory CLI (stdlib Python 3 only, MPL-2.0)."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from . import __version__
from .append import AppendError, append_entry, merge_inboxes
from .codex import (
    CodexError,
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
    init_codex,
    list_merge_queue,
    log_touch,
    merge_people,
    person_brief,
    set_stage,
    shortest_paths,
    snapshot_codex,
    verify_proof,
)
from .config import FOCUS_DISABLED_SKILLS, data_root, resolve_paths, save_profile_config
from .core import STARTER_PREFIX, build_core, core_digest, playbook_text
from .doctor import run_doctor
from .harnesses import sync_skills_to_harnesses
from .importer import discover_local_histories, import_discovered_histories, import_history
from .layers import (
    LayerError,
    add_layer,
    install_layer_deps,
    layer_skill_dirs,
    layer_tool_dirs,
    list_installed_layers,
    remove_layer,
    resolve_layer,
    update_layers,
)
from .mcp import serve_stdio
from .nudges import (
    collect_nudges,
    dreaming_status,
    load_dream_state,
    mark_dream_done,
    mark_dream_handback,
)
from .server import serve_ui
from .session import build_turn_query, load_session, record_turn
from .store import SQLiteFTSStore, detect_workspace_scope, format_context, sync_from_brain
from .updater import apply_update, check_update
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


def _skill_dirs(packs: list[str]) -> list[Path]:
    root = data_root()
    out: list[Path] = []
    for p in packs:
        ep = Path(p).expanduser()
        cand = ep.resolve() if (ep.is_absolute() and ep.is_dir()) else (root / p)
        if cand.is_dir():
            out.append(cand)
    return out


def _sync_layers_and_store(
    brain_dir: Path,
    db_path: Path,
    packs: list[str],
    disabled: list[str] | set[str],
    *,
    force_all: bool = False,
    install_hooks: bool = True,
    remove_skills: list[str] | set[str] | None = None,
) -> tuple[dict[str, dict], dict[str, int] | None]:
    """Shared sync helper: project Layer 1 + community layers + brain/skills/, then refresh FTS5."""
    ls_dirs = layer_skill_dirs()
    lt_dirs = layer_tool_dirs()
    report = sync_skills_to_harnesses(
        packs,
        force_all=force_all,
        install_hooks=install_hooks,
        disabled_skills=disabled,
        layer_skill_dirs=ls_dirs,
        extra_skill_dirs=[brain_dir / "skills"],
        remove_skills=remove_skills,
    )
    idx_stats = None
    if brain_dir.is_dir():
        store = SQLiteFTSStore(db_path)
        try:
            idx_stats = sync_from_brain(
                store,
                brain_dir,
                skill_dirs=ls_dirs + _skill_dirs(packs),
                tool_dirs=lt_dirs,
                disabled_skills=disabled,
            )
        finally:
            store.close()
    return report, idx_stats


def cmd_init(args: argparse.Namespace) -> int:
    profile = args.profile or "default"
    _, brain_dir, db_path, prof_cfg = resolve_paths(profile, args.dir)
    if args.dir:
        brain_dir = Path(args.dir).expanduser().resolve()
        db_path = brain_dir.parent / "khudi.sqlite"

    created = _copy_stubs(brain_dir)
    focus = args.focus or prof_cfg.get("focus")
    disabled = (
        list(FOCUS_DISABLED_SKILLS[focus])
        if args.focus is not None
        else list(prof_cfg.get("disabled_skills") or ())
    )
    cfg_file = save_profile_config(
        profile,
        brain_dir,
        db_path,
        focus=focus,
        disabled_skills=disabled,
        set_active=True,
    )

    packs = prof_cfg.get("skill_packs", ["agent", "packs"])
    harness_report, idx_stats = _sync_layers_and_store(
        brain_dir,
        db_path,
        packs,
        disabled,
        force_all=args.all_harnesses,
        install_hooks=not args.no_hooks,
    )
    assert idx_stats is not None

    disabled_note = f", disabled skills: {', '.join(disabled)}" if disabled else ""
    print(f"Khudi initialized (profile: {profile}{disabled_note})")
    print(f"  config: {cfg_file}")
    print(f"  brain:  {brain_dir} ({len(created)} stub file(s) created)" if created else f"  brain:  {brain_dir} (existing files preserved)")
    print(f"  index:  {db_path} ({idx_stats['objects_indexed']} object(s) indexed)")
    synced_any = False
    for info in harness_report.values():
        if info["detected"]:
            synced_any = True
            extras = []
            if info.get("rule_path"):
                extras.append(f"rule -> {info['rule_path']}")
            if info.get("hook_installed"):
                extras.append("UserPromptSubmit hook")
            extra_str = f" [{', '.join(extras)}]" if extras else ""
            print(f"  skill sync -> {info['label']}: {info['synced']} skills ({info.get('mode', 'symlink')}) at {info['path']}{extra_str}")
    if not synced_any:
        print("  skill sync: no harness folders detected yet; pass --all-harnesses or run `khudi sync` later")
    return 0


def cmd_sync(args: argparse.Namespace) -> int:
    profile, brain_dir, db_path, prof_cfg = resolve_paths(args.profile, args.dir)
    packs = prof_cfg.get("skill_packs", ["agent", "packs"])
    if args.focus is not None:
        focus = args.focus
        disabled = list(FOCUS_DISABLED_SKILLS[focus])
        save_profile_config(profile, brain_dir, db_path, focus=focus, disabled_skills=disabled, set_active=False)
    else:
        disabled = list(prof_cfg.get("disabled_skills") or ())

    report, st = _sync_layers_and_store(
        brain_dir,
        db_path,
        packs,
        disabled,
        force_all=args.all_harnesses,
        install_hooks=not args.no_hooks,
    )
    synced = 0
    for info in report.values():
        if info["detected"]:
            synced += 1
            extras = []
            if info.get("rule_path"):
                extras.append("rule")
            if info.get("hook_installed"):
                extras.append("hook")
            extra_str = f" + {'/'.join(extras)}" if extras else ""
            print(f"synced {info['synced']} skills{extra_str} -> {info['label']} ({info['path']})")
    if synced == 0:
        print("no harness directories detected (use --all-harnesses to create them)")
    if st is not None:
        print(f"refreshed index for profile '{profile}' ({st['files_updated']} file(s) updated)")
    return 0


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


def cmd_hydrate(args: argparse.Namespace) -> int:
    _, brain_dir, db_path, prof_cfg = resolve_paths(args.profile, args.dir)
    if not brain_dir.is_dir():
        print(f"error: brain directory does not exist: {brain_dir}", file=sys.stderr)
        if not args.no_nudges:
            for nudge in collect_nudges(brain_dir, allow_network=False):
                print(nudge, file=sys.stderr)
        return 1
    packs = prof_cfg.get("skill_packs", ["agent", "packs"])
    disabled = {d.removeprefix("khudi-") for d in (prof_cfg.get("disabled_skills") or ())}
    raw_query = " ".join(args.query).strip()
    scope = args.scope or detect_workspace_scope()
    sess = load_session(args.session) if args.session else {"recent_ids": [], "seen_ids": [], "recent_queries": []}
    query = build_turn_query(raw_query, sess) if args.session else raw_query
    excl = {x.strip() for x in (args.exclude_ids or "").split(",") if x.strip()}
    seen_set = set(sess.get("seen_ids") or []) | excl
    recent_set = set(sess.get("recent_ids") or []) | excl

    store = SQLiteFTSStore(db_path)
    try:
        sync_from_brain(
            store,
            brain_dir,
            skill_dirs=layer_skill_dirs() + _skill_dirs(packs),
            tool_dirs=layer_tool_dirs(),
            disabled_skills=disabled,
        )
        hits = store.search(
            query,
            task=args.task,
            limit=args.limit,
            scope=scope,
            seen_ids=seen_set,
            recent_ids=recent_set,
            disabled_skills=disabled,
        )
    finally:
        store.close()

    if args.session:
        record_turn(args.session, raw_query, [h.obj.id for h in hits])

    if args.json:
        payload = [
            {
                "id": h.obj.id,
                "kind": h.obj.kind,
                "title": h.obj.title,
                "scope": h.obj.scope,
                "cross_scope": h.cross_scope,
                "status": h.obj.status,
                "tasks": h.obj.tasks,
                "tags": h.obj.tags,
                "citations": h.obj.citations,
                "score": round(h.score, 4),
                "body": h.obj.body,
            }
            for h in hits
        ]
        print(json.dumps(payload, indent=2))
    else:
        omitted = [x for x in (sess.get("recent_ids") or []) if x not in {h.obj.id for h in hits}]
        out = format_context(hits, query=raw_query, scope=scope, omitted_seen=omitted)
        if not args.no_core:
            core, _ = build_core(brain_dir, scope=scope)
            out = "\n\n".join(x for x in (core, playbook_text(brain_dir, args.task), out) if x)
        if not args.no_nudges:
            nudges = collect_nudges(brain_dir, allow_network=not args.offline)
            if nudges:
                out = out.rstrip() + "\n\n" + "\n".join(nudges) + "\n"
        print(out, end="")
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
    wrapped = f"<khudi-context>\n{body}\n</khudi-context>\n"
    print(json.dumps({"additionalContext": wrapped}) if as_json else wrapped, end="\n" if as_json else "")


def cmd_hook(args: argparse.Namespace) -> int:
    """Send the core block once per session (again if it changes), then only search hits it does not cover."""
    _, brain_dir, db_path, prof_cfg = resolve_paths(args.profile, args.dir)
    if not brain_dir.is_dir():
        _print_hook_context(["\n".join(collect_nudges(brain_dir, allow_network=False))], args.json)
        return 0
    raw_prompt, stdin_sid, stdin_cwd, event = _read_hook_meta(args.query)
    scope = args.scope or detect_workspace_scope(stdin_cwd or None)
    session_key = args.session or stdin_sid or f"scope:{scope}"
    sess = load_session(session_key)
    core, core_ids = build_core(brain_dir, scope=scope)
    digest = core_digest(core)
    starting = event == "SessionStart"  # also fires after compaction, when earlier context is gone
    send_core = starting or sess.get("core") != digest

    hits = []
    if not starting:
        packs = prof_cfg.get("skill_packs", ["agent", "packs"])
        disabled = {d.removeprefix("khudi-") for d in (prof_cfg.get("disabled_skills") or ())}
        store = SQLiteFTSStore(db_path)
        try:
            sync_from_brain(
                store,
                brain_dir,
                skill_dirs=layer_skill_dirs() + _skill_dirs(packs),
                tool_dirs=layer_tool_dirs(),
                disabled_skills=disabled,
            )
            hits = store.search(
                build_turn_query(raw_prompt, sess)[:400],
                limit=args.limit,
                scope=scope,
                seen_ids=set(sess.get("seen_ids") or []),
                recent_ids=set(sess.get("recent_ids") or []),
                disabled_skills=disabled,
                exclude_ids=core_ids,
                exclude_kinds={"skill"},  # the AI app already lists installed skills itself
            )
            hits = [h for h in hits if not h.obj.id.startswith(STARTER_PREFIX)]
        finally:
            store.close()

    record_turn(session_key, raw_prompt, [h.obj.id for h in hits], core=digest)
    _print_hook_context(
        [
            core if send_core else "",
            format_context(hits, query=raw_prompt[:120], scope=scope) if hits else "",
            "\n".join(collect_nudges(brain_dir, allow_network=not args.offline)) if send_core else "",
        ],
        args.json,
    )
    return 0


def cmd_mcp(args: argparse.Namespace) -> int:
    return serve_stdio(profile=args.profile, dir_override=args.dir)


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
    if args.auto:
        srcs = [s.strip() for s in args.sources.split(",") if s.strip()] if args.sources else None
        stats = import_discovered_histories(out, sources=srcs)
        print(f"imported into {out} (sources: {', '.join(stats['sources']) or 'none'})")
        print(
            f"  conversations: {stats['conversations']} · markdown files: {stats['markdown_files']} "
            f"· candidate cues: {stats['candidate_cues']}"
        )
        for label, n in stats["unreadable"].items():
            print(f"  WARN {label}: {n} file(s) held no readable conversation", file=sys.stderr)
        print("Next: run an immediate Day-0 Seed Dreaming pass (`khudi-dreaming-autonomous`) over that file.")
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
    print("Next: run a Seed Dreaming pass (`khudi-dreaming-autonomous`) over that file.")
    return 0


def cmd_ui(args: argparse.Namespace) -> int:
    _, brain_dir, _, prof_cfg = resolve_paths(args.profile, args.dir)
    if not brain_dir.is_dir():
        print(f"error: brain directory does not exist: {brain_dir} (run `khudi init` first)", file=sys.stderr)
        return 1
    return serve_ui(brain_dir, prof_cfg, host=args.host, port=args.port)


def cmd_doctor(args: argparse.Namespace) -> int:
    rc, lines = run_doctor(profile=args.profile, dir_override=args.dir)
    for l in lines:
        print(l)
    return rc


def cmd_update(args: argparse.Namespace) -> int:
    if args.apply:
        rc, msg = apply_update()
        print(msg)
        if rc != 0:
            return rc
        profile, brain_dir, db_path, prof_cfg = resolve_paths(args.profile, args.dir)
        packs = prof_cfg.get("skill_packs", ["agent", "packs"])
        disabled = list(prof_cfg.get("disabled_skills") or ())
        for lres in update_layers():
            print(f"layer '{lres['slug']}': {lres['status']}")
        report, _ = _sync_layers_and_store(brain_dir, db_path, packs, disabled)
        for info in report.values():
            if info["detected"]:
                print(f"synced {info['synced']} skills -> {info['label']} ({info['path']})")
        print("brain/ untouched. Restart or reload your AI session to pick up updated skills.")
        return 0

    info = check_update(fetch=not args.no_fetch)
    st = info["status"]
    if st == "update-available":
        print(f"UPDATE AVAILABLE: {info['detail']}")
        for c in info["commits"]:
            print(f"  - {c}")
        print("Ask the user whether to accept or deny updating. To apply (never touches brain/): khudi update --apply")
        return 2 if args.exit_code else 0
    print(f"khudi update: {st} ({info['detail']})")
    return 0


def cmd_layer(args: argparse.Namespace) -> int:
    _, brain_dir, db_path, prof_cfg = resolve_paths(getattr(args, "profile", None), getattr(args, "dir", None))
    packs = prof_cfg.get("skill_packs", ["agent", "packs"])
    disabled = list(prof_cfg.get("disabled_skills") or ())
    subcmd = args.layer_cmd
    try:
        if subcmd == "add":
            res = add_layer(args.spec, brain_dir if brain_dir.is_dir() else None, allow_override=args.override)
            _sync_layers_and_store(brain_dir, db_path, packs, disabled)
            print(f"Layer '{res['slug']}' added ({res['kind']}: {res['path']})")
            print(f"  skills ({len(res['skills'])}): {', '.join(res['skills']) or 'none'}")
            if res["stubs_created"]:
                print(f"  stubs seeded: {', '.join(res['stubs_created'])}")
            if res["has_ui"]:
                print(f"  Hub UI card ready: run `khudi ui` -> /layers/{res['slug']}/")
            for m in res["deps"]["missing"]:
                print(f"  [missing bin] '{m['bin']}' -> run: {m['hint']}")
            if res["deps"]["missing"]:
                print(f"  Approve install anytime via: khudi layer install-deps {res['spec']}")
            return 0

        if subcmd == "list":
            layers = list_installed_layers()
            if getattr(args, "json", False):
                out = []
                for l in layers:
                    clean = dict(l)
                    clean["ui_dir"] = str(l["ui_dir"]) if l.get("ui_dir") else None
                    clean["tools_dir"] = str(l["tools_dir"]) if l.get("tools_dir") else None
                    out.append(clean)
                print(json.dumps(out, indent=2))
                return 0
            if not layers:
                print("No community or local layers installed. Try: khudi layer add dsqstudio/khudi-layer-example")
                return 0
            for l in layers:
                ui_note = f" · ui: /layers/{l['slug']}/" if l.get("ui_dir") else ""
                miss = l.get("deps", {}).get("missing") or []
                dep_note = f" · missing bins: {', '.join(m['bin'] for m in miss)}" if miss else ""
                print(f"- {l['slug']} ({l['spec']}, {len(l['skills'])} skills{ui_note}{dep_note})")
            return 0

        if subcmd == "update":
            results = update_layers(getattr(args, "spec", None))
            _sync_layers_and_store(brain_dir, db_path, packs, disabled)
            if not results:
                print("No layers installed.")
                return 0
            for r in results:
                print(f"- {r['slug']}: {r['status']}")
            return 0

        if subcmd == "remove":
            removed, removed_skills = remove_layer(args.spec)
            _sync_layers_and_store(brain_dir, db_path, packs, disabled, remove_skills=removed_skills)
            print(f"Layer '{removed['slug']}' removed cleanly (brain/ untouched).")
            return 0

        if subcmd == "install-deps":
            layer = resolve_layer(args.spec)
            if layer is None:
                raise LayerError(f"layer not installed: {args.spec}")
            missing = (layer.get("deps") or {}).get("missing") or []
            if not missing:
                print(f"Layer '{layer['slug']}': all declared dependencies are already available on PATH.")
                return 0
            print(f"Missing dependencies for layer '{layer['slug']}':")
            for m in missing:
                print(f"  - {m['bin']}: {m['hint']}")
            if not args.yes:
                if not sys.stdin.isatty():
                    print("Pass --yes to confirm executing the commands above.")
                    return 2
                ans = input("Run these install commands now? [y/N] ").strip().lower()
                if ans not in ("y", "yes"):
                    print("Cancelled (nothing installed).")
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
        if args.mark_done:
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
        }
        if args.json:
            print(json.dumps(payload, indent=2, sort_keys=True))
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
        return 0
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


def cmd_codex(args: argparse.Namespace) -> int:
    _, brain_dir, _, _ = resolve_paths(getattr(args, "profile", None), getattr(args, "dir", None))
    subcmd = args.cx_cmd
    try:
        if subcmd == "init":
            db = init_codex(brain_dir)
            print(f"initialised codex at {db}")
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
            res = snapshot_codex(brain_dir, out_path=out_p)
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
            res = forget_person(brain_dir, args.person, reason=args.reason)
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
    except CodexError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="khudi", description="Khudi — sovereign, Markdown-first personal memory & skill system")
    p.add_argument("--version", action="version", version=f"khudi {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    def add_common(sp: argparse.ArgumentParser) -> None:
        sp.add_argument("--profile", help="Profile name (default: active profile in khudi.toml)")
        sp.add_argument("--dir", help="Explicit brain/wisdoms directory override")

    sp_init = sub.add_parser("init", help="Initialize a profile brain/ from stubs and project skills, rules, and hooks")
    add_common(sp_init)
    sp_init.add_argument("--focus", choices=("both", "work", "personal"), default=None, help=argparse.SUPPRESS)
    sp_init.add_argument("--all-harnesses", action="store_true", help="Create skill/rule links for all 8 supported harnesses")
    sp_init.add_argument("--no-hooks", action="store_true", help="Skip always-on rules and Claude Code hook installation")
    sp_init.set_defaults(func=cmd_init)

    sp_sync = sub.add_parser("sync", help="Refresh skill links, always-on rules, and hooks without touching brain/")
    add_common(sp_sync)
    sp_sync.add_argument("--focus", choices=("both", "work", "personal"), default=None, help=argparse.SUPPRESS)
    sp_sync.add_argument("--all-harnesses", action="store_true", help="Create skill/rule links for all 8 supported harnesses")
    sp_sync.add_argument("--no-hooks", action="store_true", help="Skip always-on rules and Claude Code hook installation")
    sp_sync.set_defaults(func=cmd_sync)

    sp_app = sub.add_parser("append", help="Atomically append one Two-Voice entry to log.md under flock")
    add_common(sp_app)
    sp_app.add_argument("--file", help="Markdown file containing the entry (default: stdin)")
    sp_app.add_argument("--dry-run", action="store_true", help="Validate without writing")
    sp_app.add_argument("--inbox", help="Append to inbox-<host>.md instead of log.md")
    sp_app.add_argument("--allow-unlabelled-read", action="store_true", help="Skip strict **Read:** interpretation check")
    sp_app.set_defaults(func=cmd_append)

    sp_mi = sub.add_parser("merge-inbox", help="Safely merge multi-host inbox-*.md entries into log.md")
    add_common(sp_mi)
    sp_mi.add_argument("--check", action="store_true", help="Dry run: report what would merge without changing files")
    sp_mi.add_argument("--json", action="store_true", help="Output structured JSON")
    sp_mi.set_defaults(func=cmd_merge_inbox)

    sp_lint = sub.add_parser("lint", help="Validate wisdoms entries, citations, caps, baseline, and optional leak scan")
    add_common(sp_lint)
    sp_lint.add_argument("--leak-check", action="store_true", help="Scan for accidental emails, phone numbers, PANs, or secrets")
    sp_lint.add_argument("--leaks-only", action="store_true", help="Scan any layer or folder tree for secrets/contacts without requiring log.md")
    sp_lint.add_argument("--rebase", action="store_true", help="Reset baseline against current brain files")
    sp_lint.add_argument("--no-state", action="store_true", help="Do not write or update host baseline state")
    sp_lint.add_argument("--state", help="Override baseline state JSON path")
    sp_lint.add_argument("--accept-line", type=int, help="Accept one reviewed edit on log.md line N")
    sp_lint.add_argument("--reason", help="Reason for --accept-line")
    sp_lint.add_argument("--by", help="Reviewer name for --accept-line")
    sp_lint.set_defaults(func=cmd_lint)

    sp_hyd = sub.add_parser("hydrate", help="Print Core Principles, standing rules, and matching memory for a topic")
    add_common(sp_hyd)
    sp_hyd.add_argument("query", nargs="+", help="Search query or question")
    sp_hyd.add_argument("--task", help="Task type boost (e.g. drafting-comms)")
    sp_hyd.add_argument("--scope", help="Workspace scope override (default: detect repo/dir)")
    sp_hyd.add_argument("--session", help="Rolling session id for query blending and variety damping")
    sp_hyd.add_argument("--exclude-ids", help="Comma-separated hit IDs to damp as already seen")
    sp_hyd.add_argument("--limit", type=int, default=8, help="Max results (default: 8)")
    sp_hyd.add_argument("--json", action="store_true", help="Output structured JSON")
    sp_hyd.add_argument("--no-core", action="store_true", help="Search hits only, without Core Principles and standing rules")
    sp_hyd.add_argument("--no-nudges", action="store_true", help="Suppress Dreaming and Update nudges")
    sp_hyd.add_argument("--offline", action="store_true", help="Do not fetch upstream updates on expired cache")
    sp_hyd.set_defaults(func=cmd_hydrate)

    sp_hook = sub.add_parser("hook", help="SessionStart and UserPromptSubmit hook: core memory once per session, then matching memory per prompt")
    add_common(sp_hook)
    sp_hook.add_argument("query", nargs="*", help="Optional prompt text (otherwise read from stdin / JSON prompt)")
    sp_hook.add_argument("--scope", help="Workspace scope override")
    sp_hook.add_argument("--session", help="Session key override")
    sp_hook.add_argument("--limit", type=int, default=6, help="Max results (default: 6)")
    sp_hook.add_argument("--json", action="store_true", help="Output JSON with additionalContext")
    sp_hook.add_argument("--offline", action="store_true", help="Do not fetch upstream updates on expired cache")
    sp_hook.set_defaults(func=cmd_hook)

    sp_mcp = sub.add_parser("mcp", help="Run stdio JSON-RPC MCP server (15 tools, resources, and prompts)")
    add_common(sp_mcp)
    sp_mcp.set_defaults(func=cmd_mcp)

    sp_imp = sub.add_parser("import", help="Discover or import local transcripts, JSON exports, or Markdown notes to staging")
    add_common(sp_imp)
    sp_imp.add_argument("path", nargs="?", help="Path to conversations.json, .jsonl, .txt, or Markdown folder")
    sp_imp.add_argument("--discover", action="store_true", help="List available local harness transcripts (metadata only)")
    sp_imp.add_argument("--auto", action="store_true", help="Import discovered local transcripts after user permission")
    sp_imp.add_argument("--sources", help="Comma-separated sources for --auto (e.g. antigravity,claude,codex)")
    sp_imp.add_argument("--json", action="store_true", help="JSON output for --discover")
    sp_imp.add_argument("--out", help="Output staging file (default: <brain>/import-staging.md)")
    sp_imp.set_defaults(func=cmd_import)

    sp_ui = sub.add_parser("ui", help="Serve the local Two-Voice Wisdoms Hub UI (read-only)")
    add_common(sp_ui)
    sp_ui.add_argument("--host", default="127.0.0.1", help="Bind address (default: 127.0.0.1)")
    sp_ui.add_argument("--port", type=int, default=8420, help="Port (default: 8420)")
    sp_ui.set_defaults(func=cmd_ui)

    sp_doc = sub.add_parser("doctor", help="Check Python, SQLite FTS5, harnesses, brain/ health, lint, and backups")
    add_common(sp_doc)
    sp_doc.set_defaults(func=cmd_doctor)

    sp_upd = sub.add_parser("update", help="Check for Khudi Shared updates (ask user before --apply; never touches brain/)")
    add_common(sp_upd)
    sp_upd.add_argument("--check", action="store_true", help="Check only and report incoming commits (default)")
    sp_upd.add_argument("--apply", action="store_true", help="Fast-forward repo files and re-sync skills (never touches brain/)")
    sp_upd.add_argument("--no-fetch", action="store_true", help="Compare against cached origin refs without network fetch")
    sp_upd.add_argument("--exit-code", action="store_true", help="Exit 2 when updates are available")
    sp_upd.set_defaults(func=cmd_update)

    def add_cx_common(sp: argparse.ArgumentParser) -> None:
        sp.add_argument("--profile", default=argparse.SUPPRESS, help="Profile name")
        sp.add_argument("--dir", default=argparse.SUPPRESS, help="Explicit brain directory override")

    sp_cx = sub.add_parser("codex", help="Local SQLite relationship, room, warm-intro path, and DNC CLI")
    add_common(sp_cx)
    cx_sub = sp_cx.add_subparsers(dest="cx_cmd", required=True)

    c_init = cx_sub.add_parser("init", help="Initialise brain/codex.sqlite from schema")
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
    c_touch.add_argument("--direction", choices=("one_way", "two_way"), default="two_way")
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
    c_snap.add_argument("--out", default=None, help="Output path (default: <brain>/snapshots/codex-latest.sqlite)")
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

    sp_cx.set_defaults(func=cmd_codex)

    def add_layer_common(sp: argparse.ArgumentParser) -> None:
        sp.add_argument("--profile", default=argparse.SUPPRESS, help="Profile name")
        sp.add_argument("--dir", default=argparse.SUPPRESS, help="Explicit brain directory override")

    sp_lay = sub.add_parser("layer", help="Spacemacs-inspired, Nix-empowered community layer manager")
    add_common(sp_lay)
    lay_sub = sp_lay.add_subparsers(dest="layer_cmd", required=True)

    l_add = lay_sub.add_parser("add", help="Install a layer (owner/repo, git URL, or local directory)")
    add_layer_common(l_add)
    l_add.add_argument("spec", help="Layer identifier: owner/repo, git URL, or local folder path")

    l_add.add_argument("--override", action="store_true", help="Allow this layer to replace skills you already have")

    l_list = lay_sub.add_parser("list", help="List installed layers, skills, Hub UI cards, and missing binary hints")
    add_layer_common(l_list)
    l_list.add_argument("--json", action="store_true", help="Output structured JSON")

    l_upd = lay_sub.add_parser("update", help="Update one or all git-backed layers without touching brain/")
    add_layer_common(l_upd)
    l_upd.add_argument("spec", nargs="?", default=None, help="Optional layer identifier (default: all)")

    l_rem = lay_sub.add_parser("remove", help="Symmetrically remove an installed layer without touching brain/")
    add_layer_common(l_rem)
    l_rem.add_argument("spec", help="Same owner/repo, URL, or slug used when adding")

    l_deps = lay_sub.add_parser("install-deps", help="Show or confirm Nix/brew/apt installs for missing layer binaries")
    add_layer_common(l_deps)
    l_deps.add_argument("spec", help="Layer identifier")
    l_deps.add_argument("--yes", "-y", action="store_true", help="Confirm executing the suggested package manager command")

    sp_lay.set_defaults(func=cmd_layer)

    sp_drm = sub.add_parser("dream", help="Inspect or record per-profile autonomous Dreaming state")
    add_common(sp_drm)
    drm_grp = sp_drm.add_mutually_exclusive_group()
    drm_grp.add_argument("--status", action="store_true", help="Show Dreaming state, cutoffs, and any handback")
    drm_grp.add_argument("--mark-done", action="store_true", help="Mark Dreaming pass complete and advance cutoffs")
    drm_grp.add_argument("--handback", metavar="REASON", help="Record failed/blocked run without advancing cutoffs")
    sp_drm.add_argument("--cutoff", default=None, help="Explicit cutoff timestamp or YYYY-MM-DD for --mark-done")
    sp_drm.add_argument("--summary", default="", help="Brief summary for --mark-done")
    sp_drm.add_argument("--json", action="store_true", help="Output structured JSON")
    sp_drm.set_defaults(func=cmd_dream)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))
