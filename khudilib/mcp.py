"""Stdio JSON-RPC 2.0 MCP server exposing 6 khudi_<verb> lifecycle tools."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any

from . import __version__
from .append import AppendError, append_entry, supersede_entry
from .config import data_root, resolve_paths, save_profile_config
from .harnesses import collect_skill_folders, sync_skills_to_harnesses
from .layers import layer_skill_dirs, layer_tool_dirs, list_installed_layers
from .nudges import backup_status, collect_nudges, dreaming_status, onboarding_status
from .session import build_turn_query, load_session, record_turn
from .store import SQLiteFTSStore, detect_workspace_scope, format_context, sync_from_brain
from .wisdoms import lint as run_lint

TOOLS = [
    {
        "name": "khudi_init",
        "description": (
            "Initialise a sovereign Khudi brain directory with starter stubs (`WISDOM.md`, `playbooks.md`, "
            "`log.md`, `index.md`, `dreams.md`), write profile config, sync skills to detected local harnesses, "
            "and build the SQLite FTS5 index. Use when `khudi_status` or `khudi_hydrate` reports no brain yet, or "
            "when onboarding a new client such as a hosted MCP connector. Existing personal brain files are never "
            "overwritten (safe to re-run to refresh stubs and index). Do not use just to check status; call "
            "`khudi_status` instead."
        ),
        "annotations": {
            "title": "Initialise Khudi Brain",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "profile": {
                    "type": "string",
                    "description": "Profile name inside KHUDI_HOME/profiles/<profile>/brain (default: active profile or 'default').",
                },
                "sync_harnesses": {
                    "type": "boolean",
                    "description": "When true, also project skills/rules to detected local desktop harnesses; harmless no-op in headless containers (default: true).",
                    "default": True,
                },
            },
        },
    },
    {
        "name": "khudi_hydrate",
        "description": (
            "Retrieve compact (~1.5 KB) active wisdoms, playbooks, log entries, skills, community layers, and "
            "local tools relevant to a user's prompt or task from SQLite FTS5. Automatically excludes "
            "`status: superseded` entries, pins matching hard rules (`meta: rule`), rotates non-rule hits when "
            "`session_id` is supplied, badges cross-workspace hints, and appends cron-free Dreaming, Backup, or "
            "Update nudges when due. Use before planning, drafting, or recommending. Read-only against Markdown; "
            "refreshes derived FTS5 index rows if files changed on disk."
        ),
        "annotations": {
            "title": "Hydrate Khudi Context",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Natural-language prompt, topic, or question keywords to match against active memory and skills.",
                },
                "task": {
                    "type": "string",
                    "description": "Optional task category slug boost (e.g. 'drafting-comms', 'building-tools', 'research-intel').",
                },
                "scope": {
                    "type": "string",
                    "description": "Optional workspace scope (e.g. 'repo/my-app' or 'global'; auto-detected when omitted).",
                },
                "session_id": {
                    "type": "string",
                    "description": "Optional stable conversation ID for multi-turn query expansion and variety rotation across follow-ups.",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum context entries to return (1-20; default: 8).",
                    "default": 8,
                },
            },
            "required": ["query"],
        },
    },
    {
        "name": "khudi_append",
        "description": (
            "Atomically validate and append one new Two-Voice entry to `log.md` under an exclusive `flock` file "
            "lock. Use whenever the user states a preference, makes a decision, corrects your behaviour, or locks a "
            "rule. Preserves the user's exact quote separately from the labelled agent `**Read:**` interpretation. "
            "Do not use to retire or modify an existing entry; call `khudi_supersede` instead. Returns the accepted "
            "entry ID or exact validation errors; set `dry_run=true` to validate without writing."
        ),
        "annotations": {
            "title": "Append Two-Voice Entry",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "entry": {
                    "type": "string",
                    "description": (
                        "Complete Markdown block starting with '### YYYY-MM-DD-slug · headline', followed by "
                        "'meta: <decision|taste|rule|wisdom> · task: ... · lanes: ... · status: active', "
                        "'by: <agent> · source: <where> · supersedes: —', user quote '> \"...\" — User', "
                        "'**Call:**', and '**Read:** *...interpretation, not the user\\'s words.* ...'."
                    ),
                },
                "dry_run": {
                    "type": "boolean",
                    "description": "When true, validate Two-Voice schema and ID uniqueness without modifying log.md (default: false).",
                    "default": False,
                },
            },
            "required": ["entry"],
        },
    },
    {
        "name": "khudi_supersede",
        "description": (
            "Atomically mark an active `log.md` entry `status: superseded` under `flock` (and optionally append "
            "one validated replacement entry citing `supersedes: <target_id>` in the same lock). Use whenever the "
            "user changes their mind, narrows a rule, or retires an outdated starter default. Never deletes history "
            "from `log.md`; superseded entries remain readable on disk while disappearing from active `khudi_hydrate` "
            "retrieval. Set `dry_run=true` to check target resolution and replacement schema without writing."
        ),
        "annotations": {
            "title": "Supersede Two-Voice Entry",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "target_id": {
                    "type": "string",
                    "description": "Exact existing entry ID (YYYY-MM-DD-slug) in log.md to mark 'status: superseded'.",
                },
                "replacement_entry": {
                    "type": "string",
                    "description": "Optional full Two-Voice Markdown entry to append in the same atomic write; its 'by:' line must include 'supersedes: <target_id>'.",
                },
                "dry_run": {
                    "type": "boolean",
                    "description": "When true, validate target_id and optional replacement_entry without modifying log.md (default: false).",
                    "default": False,
                },
            },
            "required": ["target_id"],
        },
    },
    {
        "name": "khudi_lint",
        "description": (
            "Run read-only validation on the active Khudi brain directory: verifies Two-Voice syntax, unique IDs, "
            "`supersedes:` chains, valid citations in `WISDOM.md`/`playbooks.md`/`index.md`, L0 (<=15) and L1 "
            "(<=20/section) caps, immutable SHA-256 baseline integrity, and optional privacy `leak_check`. Use after "
            "editing Markdown files, after a Dreaming pass, or before sharing a custom layer. Returns clean status "
            "or a line-by-line list of warnings with zero modifications to disk."
        ),
        "annotations": {
            "title": "Lint Khudi Brain",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "leak_check": {
                    "type": "boolean",
                    "description": "When true, also scan brain files for accidental emails, phone numbers, card PANs, or API secrets (default: false).",
                    "default": False,
                },
            },
        },
    },
    {
        "name": "khudi_status",
        "description": (
            "Return a read-only diagnostic summary of the Khudi environment: initialisation state, active profile, "
            "active/custom skill counts, installed community layers and missing binary hints (Nix/brew/apt), "
            "Dreaming due status, weekly backup freshness, onboarding status, and the local Web Hub URL (`khudi ui`). "
            "Use at session start when unsure if a brain exists, before running onboarding, or to check what layers "
            "and tools are currently enabled."
        ),
        "annotations": {
            "title": "Inspect Khudi Status",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "profile": {
                    "type": "string",
                    "description": "Optional profile name to inspect (defaults to active profile).",
                },
            },
        },
    },
]


def _seed_brain_stubs(brain_dir: Path) -> list[str]:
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


def _resolved_skill_dirs(packs: list[str]) -> list[Path]:
    root = data_root()
    out: list[Path] = []
    for p in packs:
        ep = Path(p).expanduser()
        cand = ep.resolve() if (ep.is_absolute() and ep.is_dir()) else (root / p)
        if cand.is_dir():
            out.append(cand)
    return out + layer_skill_dirs()


def handle_tool_call(
    name: str,
    arguments: dict[str, Any],
    *,
    brain_dir: Path,
    db_path: Path,
    prof_cfg: dict,
) -> tuple[str, bool]:
    """Execute one MCP tool call and return (text, is_error)."""
    if name == "khudi_init":
        prof_arg = str(arguments.get("profile") or "").strip() or None
        sync_h = bool(arguments.get("sync_harnesses", True))
        if prof_arg:
            prof_name, bdir, dpath, pcfg = resolve_paths(prof_arg, None)
        else:
            prof_name = "default"
            bdir, dpath, pcfg = brain_dir, db_path, prof_cfg
        created = _seed_brain_stubs(bdir)
        packs = pcfg.get("skill_packs", ["agent", "packs"])
        disabled = list(pcfg.get("disabled_skills") or ())
        cfg_file = save_profile_config(prof_name, bdir, dpath, disabled_skills=disabled, set_active=True)
        synced_harnesses: list[str] = []
        if sync_h:
            rep = sync_skills_to_harnesses(
                packs,
                disabled_skills=disabled,
                layer_skill_dirs=layer_skill_dirs(),
                extra_skill_dirs=[bdir / "skills"],
            )
            synced_harnesses = [info["label"] for info in rep.values() if info.get("detected")]
        store = SQLiteFTSStore(dpath)
        try:
            idx = sync_from_brain(
                store,
                bdir,
                skill_dirs=_resolved_skill_dirs(packs),
                tool_dirs=layer_tool_dirs(),
            )
        finally:
            store.close()
        msg = [
            f"Initialised Khudi profile '{prof_name}' at {bdir}",
            f"Config: {cfg_file}",
            f"Stubs created: {', '.join(created) if created else 'existing files preserved'}",
            f"Indexed: {idx['objects_indexed']} object(s) in {dpath}",
            f"Harnesses synced: {', '.join(synced_harnesses) if synced_harnesses else 'none detected (local/headless MCP mode ready)'}",
            "Explore visually anytime with `khudi ui` (http://127.0.0.1:8420/).",
        ]
        return "\n".join(msg), False

    if name == "khudi_hydrate":
        query = str(arguments.get("query", "")).strip()
        if not query:
            return "error: 'query' is required", True
        task = arguments.get("task")
        limit = max(1, min(20, int(arguments.get("limit", 8))))
        scope = str(arguments.get("scope") or detect_workspace_scope())
        sess_key = str(arguments.get("session_id") or "")
        sess = load_session(sess_key) if sess_key else {"recent_ids": [], "seen_ids": [], "recent_queries": []}
        effective_q = build_turn_query(query, sess) if sess_key else query
        packs = prof_cfg.get("skill_packs", ["agent", "packs"])
        disabled = {d.removeprefix("khudi-") for d in (prof_cfg.get("disabled_skills") or ())}
        if not brain_dir.is_dir():
            nudges = collect_nudges(brain_dir)
            msg = f"No Khudi brain initialised yet at {brain_dir}. Call `khudi_init` or run `khudi init`.\n"
            if nudges:
                msg += "\n" + "\n".join(nudges) + "\n"
            return msg, False
        store = SQLiteFTSStore(db_path)
        try:
            sync_from_brain(
                store,
                brain_dir,
                skill_dirs=_resolved_skill_dirs(packs),
                tool_dirs=layer_tool_dirs(),
            )
            hits = store.search(
                effective_q,
                task=task,
                limit=limit,
                scope=scope,
                seen_ids=set(sess.get("seen_ids") or []) | {f"skill:khudi-{d}" for d in disabled},
                recent_ids=set(sess.get("recent_ids") or []) | {f"skill:khudi-{d}" for d in disabled},
            )
            if sess_key:
                record_turn(sess_key, query, [h.obj.id for h in hits])
            out = format_context(hits, query=query, scope=scope)
            nudges = collect_nudges(brain_dir)
            if nudges:
                out = out.rstrip() + "\n\n" + "\n".join(nudges) + "\n"
            return out, False
        finally:
            store.close()

    if name == "khudi_append":
        entry = str(arguments.get("entry", ""))
        dry_run = bool(arguments.get("dry_run", False))
        try:
            eid, warns, sups = append_entry(brain_dir, entry, dry_run=dry_run)
        except AppendError as e:
            return f"refused: {e}", True
        lines = [f"{'dry run ok' if dry_run else 'appended'}: {eid}"]
        for w in warns:
            lines.append(f"WARN: {w}")
        for s in sups:
            lines.append(f"note: cite '{s}' -> status: superseded (or call khudi_supersede)")
        return "\n".join(lines), False

    if name == "khudi_supersede":
        target_id = str(arguments.get("target_id", "")).strip()
        rep = arguments.get("replacement_entry")
        dry_run = bool(arguments.get("dry_run", False))
        try:
            res = supersede_entry(
                brain_dir,
                target_id,
                replacement_entry=str(rep) if rep is not None else None,
                dry_run=dry_run,
            )
        except AppendError as e:
            return f"refused: {e}", True
        verb = "dry run ok — would supersede" if dry_run else "superseded"
        lines = [f"{verb}: {res['superseded_id']}"]
        if res["replacement_id"]:
            lines.append(f"{'would append' if dry_run else 'appended'} replacement: {res['replacement_id']}")
        for w in res["warnings"]:
            lines.append(f"WARN: {w}")
        return "\n".join(lines), False

    if name == "khudi_lint":
        leak_check = bool(arguments.get("leak_check", False))
        warns, ids = run_lint(
            brain_dir,
            read_only=True,
            leak_check=leak_check,
            pronoun_name=prof_cfg.get("pronoun_name"),
            preferred_pronouns=prof_cfg.get("pronouns", "they/them"),
        )
        if not warns:
            return f"clean ({len(ids)} entries checked)", False
        return "\n".join(f"WARN khudi: {w}" for w in warns), True

    if name == "khudi_status":
        prof_arg = str(arguments.get("profile") or "").strip() or None
        if prof_arg:
            prof_name, bdir, dpath, pcfg = resolve_paths(prof_arg, None)
        else:
            prof_name = "khudi"
            bdir, dpath, pcfg = brain_dir, db_path, prof_cfg
        initialised = bdir.is_dir() and (bdir / "log.md").is_file()
        packs = pcfg.get("skill_packs", ["agent", "packs"])
        disabled = list(pcfg.get("disabled_skills") or ())
        ls_dirs = layer_skill_dirs()
        user_skills_dir = bdir / "skills"
        active_skills = collect_skill_folders(
            packs,
            disabled_skills=disabled,
            layer_skill_dirs=ls_dirs,
            extra_skill_dirs=[user_skills_dir],
        )
        layers = list_installed_layers()
        onb = onboarding_status(bdir)
        dream = dreaming_status(bdir) if initialised else {"due": False, "last_dream": None, "new_entries": 0}
        bk = backup_status(bdir) if initialised else {"due": False, "detail": "not initialised yet"}
        lines = [
            f"khudi_status (version {__version__}, profile '{prof_name}')",
            f"- initialised: {initialised} (brain: {bdir})",
            f"- skills active: {len(active_skills)} (layers: {len(layers)})",
            f"- onboarding: {onb['stage']} ({'due' if onb['due'] else 'complete'})",
            f"- dreaming: {'due' if dream['due'] else 'clean'} (last: {dream['last_dream'] or 'none'}, new: {dream['new_entries']}, handback: {dream['handed_back']['reason'] if isinstance(dream.get('handed_back'), dict) else 'none'})",
            f"- backup: {bk['detail']}",
            "- web hub: run `khudi ui` -> http://127.0.0.1:8420/",
        ]
        for l in layers:
            miss = (l.get("deps") or {}).get("missing") or []
            hint = f" | missing: {', '.join(m['bin'] + ' -> ' + m['hint'] for m in miss)}" if miss else ""
            ui_tag = f" | ui: /layers/{l['slug']}/" if l.get("ui_dir") else ""
            lines.append(f"- layer '{l['slug']}': {len(l['skills'])} skill(s){ui_tag}{hint}")
        return "\n".join(lines), False

    return f"unknown tool: {name}", True


def handle_request(
    req: dict[str, Any],
    *,
    brain_dir: Path,
    db_path: Path,
    prof_cfg: dict,
) -> dict[str, Any] | None:
    """Process one JSON-RPC 2.0 request and return a response dict (or None for notifications)."""
    method = req.get("method", "")
    req_id = req.get("id")

    if method == "notifications/initialized" or req_id is None:
        return None

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "serverInfo": {"name": "khudi", "version": __version__},
                "capabilities": {"tools": {}},
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}

    if method == "tools/call":
        params = req.get("params") or {}
        name = params.get("name", "")
        args = params.get("arguments") or {}
        text, is_err = handle_tool_call(name, args, brain_dir=brain_dir, db_path=db_path, prof_cfg=prof_cfg)
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "content": [{"type": "text", "text": text}],
                "isError": is_err,
            },
        }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def serve_stdio(profile: str | None = None, dir_override: str | None = None) -> int:
    """Run blocking stdio JSON-RPC MCP server loop."""
    _, brain_dir, db_path, prof_cfg = resolve_paths(profile, dir_override)
    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as e:
            resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {e}"}}
        else:
            resp = handle_request(req, brain_dir=brain_dir, db_path=db_path, prof_cfg=prof_cfg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
    return 0
