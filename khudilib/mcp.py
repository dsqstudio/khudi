"""Stdio JSON-RPC 2.0 MCP server exposing khudi_hydrate, khudi_append, and khudi_lint."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from . import __version__
from .append import AppendError, append_entry
from .config import data_root, resolve_paths
from .nudges import collect_nudges
from .session import build_turn_query, load_session, record_turn
from .store import SQLiteFTSStore, detect_workspace_scope, format_context, sync_from_brain
from .wisdoms import lint as run_lint

TOOLS = [
    {
        "name": "khudi_hydrate",
        "description": (
            "Retrieve compact (~1.5 KB) active wisdoms, playbooks, log entries, skills, and tools "
            "relevant to a query or task from the local Khudi brain (automatically skipping superseded entries)."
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
                "query": {"type": "string", "description": "Natural-language query or topic keywords"},
                "task": {"type": "string", "description": "Optional task type boost (e.g. drafting-comms, building-tools)"},
                "scope": {"type": "string", "description": "Optional workspace scope (e.g. repo/my-app or global)"},
                "session_id": {"type": "string", "description": "Optional session key for multi-turn query expansion and variety rotation"},
                "limit": {"type": "integer", "description": "Max hits to return (default 8)", "default": 8},
            },
            "required": ["query"],
        },
    },
    {
        "name": "khudi_append",
        "description": (
            "Atomically append one Two-Voice entry to log.md under flock. "
            "Requires '### YYYY-MM-DD-slug · headline', meta:, by: ... · source: ..., quote line, and **Call:**."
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
                "entry": {"type": "string", "description": "Full Markdown entry block starting with ### YYYY-MM-DD-slug · headline"},
                "dry_run": {"type": "boolean", "description": "Validate without writing", "default": False},
            },
            "required": ["entry"],
        },
    },
    {
        "name": "khudi_lint",
        "description": "Validate the active Khudi brain directory (entry format, citations, L0/L1 caps, baseline integrity, optional leak check).",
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
                "leak_check": {"type": "boolean", "description": "Also scan for emails, phone numbers, PANs, or secrets", "default": False},
            },
        },
    },
]


def handle_tool_call(
    name: str,
    arguments: dict[str, Any],
    *,
    brain_dir: Path,
    db_path: Path,
    prof_cfg: dict,
) -> tuple[str, bool]:
    """Execute one MCP tool call and return (text, is_error)."""
    if name == "khudi_hydrate":
        query = str(arguments.get("query", "")).strip()
        if not query:
            return "error: 'query' is required", True
        task = arguments.get("task")
        limit = int(arguments.get("limit", 8))
        scope = str(arguments.get("scope") or detect_workspace_scope())
        sess_key = str(arguments.get("session_id") or "")
        sess = load_session(sess_key) if sess_key else {"recent_ids": [], "seen_ids": [], "recent_queries": []}
        effective_q = build_turn_query(query, sess) if sess_key else query
        disabled = {d.removeprefix("khudi-") for d in (prof_cfg.get("disabled_skills") or ())}
        skill_dirs = [data_root() / p for p in prof_cfg.get("skill_packs", ["agent", "packs"]) if (data_root() / p).is_dir()]
        if not brain_dir.is_dir():
            nudges = collect_nudges(brain_dir)
            msg = f"No Khudi brain initialised yet at {brain_dir}.\n"
            if nudges:
                msg += "\n" + "\n".join(nudges) + "\n"
            return msg, False
        store = SQLiteFTSStore(db_path)
        try:
            sync_from_brain(store, brain_dir, skill_dirs=skill_dirs)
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
            lines.append(f"note: set '{s}' status: superseded in log.md")
        return "\n".join(lines), False

    if name == "khudi_lint":
        leak_check = bool(arguments.get("leak_check", False))
        warns, ids = run_lint(
            brain_dir,
            leak_check=leak_check,
            pronoun_name=prof_cfg.get("pronoun_name"),
            preferred_pronouns=prof_cfg.get("pronouns", "they/them"),
        )
        if not warns:
            return f"clean ({len(ids)} entries checked)", False
        return "\n".join(f"WARN khudi: {w}" for w in warns), True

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
