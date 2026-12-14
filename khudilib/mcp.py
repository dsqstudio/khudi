"""Stdio JSON-RPC 2.0 MCP server exposing 15 khudi_<verb> tools, Resources, and Prompts."""
from __future__ import annotations

import datetime
import fcntl
import inspect
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any

from . import __version__
from . import people as people_mod
from . import doctor as doctor_mod
from . import nudges as nudges_mod
from . import wisdoms as wisdoms_mod
from .append import KINDS, AppendError, append_entry, remember, supersede_entry
from .config import data_root, resolve_paths, save_profile_config
from .harnesses import sync_skills_to_harnesses
from .layers import LayerError, add_layer, collect_skills, layer_on, layer_tool_dirs, list_installed_layers, skill_roots
from .migrate import needs_migration
from .names import BUNDLED_LAYERS
from .nudges import backup_status, collect_nudges, dreaming_status, onboarding_status
from .session import build_turn_query, load_session, record_turn
from .core import build_core, core_digest, topic_text
from .store import SQLiteFTSStore, detect_workspace_scope, format_context, sync_from_brain
from .wisdoms import lint as run_lint

SUPPORTED_PROTOCOL_VERSIONS = ("2024-11-05", "2025-03-26")

SERVER_INSTRUCTIONS = (
    "Khudi is the user's own memory, kept in plain files on their computer. "
    "1) Call khudi_hydrate before planning, drafting, or recommending. It returns their Core Principles, standing "
    "rules, and matching memory. Pass session_id on later turns, and task=<topic> to load a whole topic playbook. "
    "2) When the user corrects you or states a lasting preference, call khudi_append with their exact words and what "
    "to do from now on. When they change their mind, call khudi_supersede. "
    "3) Never change WISDOM.md without their yes. "
    "4) If there is no brain yet, offer khudi_init. "
    "Extra tools appear when an optional layer is on (khudi_layers shows which)."
)

ALLOWED_BRAIN_FILES = (
    "WISDOM.md",
    "playbooks.md",
    "log.md",
    "index.md",
    "dreams.md",
    "open-loops.md",
    "week-ahead.md",
    "people.md",
)

OPEN_LOOP_STATUSES = (
    "TICKETS",
    "HUNT",
    "SHOOT",
    "BUY",
    "DIARY",
    "SEND",
    "WAIT",
    "DONE",
    "QUALIFIED OUT",
)

RESOURCES = [
    {
        "uri": "khudi://status",
        "name": "Khudi Status",
        "description": "Live read-only JSON snapshot of the active Khudi profile, skills, layers, onboarding, dreaming, and backup freshness.",
        "mimeType": "application/json",
    },
    {
        "uri": "khudi://brain/wisdom",
        "name": "WISDOM.md (L0)",
        "description": "Distilled L0 hard rules and durable wisdoms (<=15 bullets).",
        "mimeType": "text/markdown",
    },
    {
        "uri": "khudi://brain/playbooks",
        "name": "playbooks.md (L1)",
        "description": "L1 task-specific playbooks and checklists.",
        "mimeType": "text/markdown",
    },
    {
        "uri": "khudi://brain/open-loops",
        "name": "open-loops.md (Live Tasks)",
        "description": "Live tasks and open loops keep-up board.",
        "mimeType": "text/markdown",
    },
    {
        "uri": "khudi://brain/index",
        "name": "index.md (Topic Map)",
        "description": "Cross-lane topic index and see-also clusters.",
        "mimeType": "text/markdown",
    },
    {
        "uri": "khudi://brain/dreams",
        "name": "dreams.md (Dreaming Log)",
        "description": "Autonomous self-reflection Dreaming synthesis log.",
        "mimeType": "text/markdown",
    },
]

_RESOURCE_BRAIN_MAP = {
    "khudi://brain/wisdom": "WISDOM.md",
    "khudi://brain/playbooks": "playbooks.md",
    "khudi://brain/open-loops": "open-loops.md",
    "khudi://brain/index": "index.md",
    "khudi://brain/dreams": "dreams.md",
}

PROMPTS = [
    {
        "name": "khudi_onboarding",
        "description": "Set up Khudi with the user: three questions, optional layers, and optional import of past chats.",
        "arguments": [],
    },
    {
        "name": "khudi_morning_brief",
        "description": "Generate a grounded morning brief from active wisdoms, open-loops.md live tasks, week-ahead.md pivots, and Dreaming/People status.",
        "arguments": [],
    },
    {
        "name": "khudi_dreaming_pass",
        "description": "Run an autonomous, separate self-reflective Dreaming pass over recent log entries since the last cutoff and record completion or handback.",
        "arguments": [],
    },
    {
        "name": "khudi_people_pre_room",
        "description": "Prepare a 60-second source-cited pre-room brief and warm-intro path check for a person.",
        "arguments": [
            {
                "name": "target",
                "description": "Person name, slug, or entity ID to brief.",
                "required": True,
            }
        ],
    },
]

TOOLS = [
    {
        "name": "khudi_init",
        "title": "Initialise Khudi Brain",
        "description": (
            "Create the user's Khudi brain: empty files for principles, topic playbooks, the log, its index, and "
            "dreams. Can also turn on optional bundled layers, install skills into AI apps found on this computer, "
            "and build the search index. Ask the user which layers they want; memory alone is the default. "
            "Use when `khudi_status` or `khudi_hydrate` reports no brain yet, or when onboarding a new client. "
            "Existing personal brain files are never overwritten (safe to re-run to refresh stubs and index). "
            "Do not use just to check status; call `khudi_status` instead. Strictly local; makes zero network calls."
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
            "additionalProperties": False,
            "properties": {
                "profile": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Profile name inside KHUDI_HOME/profiles/<profile>/brain (default: active server profile).",
                },
                "sync_harnesses": {
                    "type": "boolean",
                    "description": "When true, also project skills/rules to detected local desktop harnesses; harmless no-op in headless containers (default: true).",
                    "default": True,
                },
                "layers": {
                    "type": "array",
                    "items": {"type": "string", "enum": list(BUNDLED_LAYERS)},
                    "description": "Optional bundled layers the user chose. Leave out for memory only.",
                },
            },
        },
    },
    {
        "name": "khudi_hydrate",
        "title": "Hydrate Khudi Context",
        "description": (
            "Return the user's Core Principles, standing rules, and topic names, the full playbook for `task`, and "
            "matching log entries, skills, and tools from the local index. Automatically "
            "excludes `status: superseded` entries, pins matching hard rules (`meta: rule`), rotates non-rule hits "
            "when `session_id` is supplied, badges cross-workspace hints, and appends offline Onboarding, Dreaming, "
            "and Backup nudges when due. Use before planning, drafting, or recommending. Do not use to read an "
            "entire brain file verbatim; call `khudi_brain_read` instead. Read-only against Markdown, offline "
            "(`allow_network=False`), and refreshes derived FTS5 index rows if files changed on disk."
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
            "additionalProperties": False,
            "properties": {
                "query": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Natural-language prompt, topic, or question keywords to match against active memory and skills.",
                },
                "task": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Optional task category slug boost (e.g. 'drafting-comms', 'building-tools', 'research-intel').",
                },
                "scope": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Optional workspace scope (e.g. 'repo/my-app' or 'global'; auto-detected when omitted).",
                },
                "session_id": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Optional stable conversation ID for multi-turn query expansion and variety rotation across follow-ups.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 20,
                    "description": "Maximum context entries to return (1-20; default: 8).",
                    "default": 8,
                },
            },
            "required": ["query"],
        },
    },
    {
        "name": "khudi_append",
        "title": "Append Two-Voice Entry",
        "description": (
            "Add one entry to the user's log. Give `quote` (their exact words) and `call` (what to do from now on), "
            "or a complete Markdown `entry`. Use whenever the user states a preference, makes a decision, corrects your behaviour, or locks a "
            "rule. Preserves the user's exact quote separately from the labelled agent `**Read:**` interpretation. "
            "Do not use to retire or modify an existing entry; call `khudi_supersede` instead. Do not use for "
            "short-lived tasks or errands; call `khudi_open_loops` instead. Returns the accepted entry ID or exact "
            "validation errors; set `dry_run=true` to validate without writing. Strictly local; never deletes history."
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
            "additionalProperties": False,
            "properties": {
                "quote": {"type": "string", "minLength": 1, "description": "The user's exact words."},
                "call": {"type": "string", "minLength": 1, "description": "What to do from now on, in one sentence."},
                "kind": {
                    "type": "string",
                    "enum": list(KINDS),
                    "description": "rule = never break, taste = preference, decision = settled choice (default: taste).",
                },
                "topic": {"type": "string", "description": "Topic such as writing or money, comma-separated for several (default: global)."},
                "read": {"type": "string", "description": "Your interpretation, stored apart from the user's words."},
                "scope": {"type": "string", "description": "Limit the entry to one project, for example repo/my-app (default: global)."},
                "entry": {
                    "type": "string",
                    "minLength": 1,
                    "description": (
                        "Instead of quote and call: complete Markdown block starting with '### YYYY-MM-DD-slug · headline', followed by "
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
        },
    },
    {
        "name": "khudi_supersede",
        "title": "Supersede Two-Voice Entry",
        "description": (
            "Atomically mark an active `log.md` entry `status: superseded` under `flock` (and optionally append "
            "one validated replacement entry citing `supersedes: <target_id>` in the same lock). Use whenever the "
            "user changes their mind, narrows a rule, or retires an outdated starter default. Do not use for brand "
            "new entries with no predecessor; call `khudi_append` instead. Never deletes history from `log.md`; "
            "superseded entries remain readable on disk while disappearing from active `khudi_hydrate` retrieval. "
            "Set `dry_run=true` to check target resolution and replacement schema without writing."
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
            "additionalProperties": False,
            "properties": {
                "target_id": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Exact existing entry ID (YYYY-MM-DD-slug) in log.md to mark 'status: superseded'.",
                },
                "replacement_entry": {
                    "type": "string",
                    "minLength": 1,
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
        "title": "Lint Khudi Brain",
        "description": (
            "Run read-only validation on the active Khudi brain directory: verifies Two-Voice syntax, unique IDs, "
            "`supersedes:` chains, valid citations in `WISDOM.md`/`playbooks.md`/`index.md`, L0 (<=15) and L1 "
            "(<=20/section) caps, immutable SHA-256 baseline integrity, and optional privacy `leak_check`. Use after "
            "editing Markdown files, after a Dreaming pass, or before sharing a custom layer. Do not use on an "
            "uninitialised brain; call `khudi_init` first. Returns clean status or structured warnings with count "
            "(`isError: false` for lint warnings, `isError: true` if uninitialised) with zero disk modifications."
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
            "additionalProperties": False,
            "properties": {
                "leak_check": {
                    "type": "boolean",
                    "description": "When true, also scan brain files for accidental emails, phone numbers, card PANs, API secrets, or DNC hits (default: false).",
                    "default": False,
                },
            },
        },
    },
    {
        "name": "khudi_status",
        "title": "Inspect Khudi Status",
        "description": (
            "Return a read-only diagnostic summary of the Khudi environment: initialisation state, active profile, "
            "active/custom skill counts, installed community layers and missing binary hints (Nix/brew/apt), "
            "Dreaming due status, weekly backup freshness, onboarding status, and the local Web Hub URL (`khudi ui`). "
            "Use at session start when unsure if a brain exists, before running onboarding, or to check what layers "
            "and tools are currently enabled. Do not use for full system diagnostics (Python/FTS5/harnesses); call "
            "`khudi_doctor` instead. Strictly local and offline."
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
            "additionalProperties": False,
            "properties": {
                "profile": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Optional profile name to inspect (defaults to active server profile).",
                },
            },
        },
    },
    {
        "name": "khudi_brain_read",
        "title": "Read Khudi Brain File",
        "description": (
            "Read one allowlisted Markdown file from the active Khudi brain (`WISDOM.md`, `playbooks.md`, `log.md`, "
            "`index.md`, `dreams.md`, `open-loops.md`, `week-ahead.md`, `people.md`), with optional `tail_lines` "
            "slicing or exact `entry_id` lookup in `log.md`. Use when you need verbatim file contents, recent lines, "
            "or a specific log entry during Dreaming, auditing, or morning brief prep. Do not use for broad topic "
            "search; call `khudi_hydrate` instead. Strictly read-only, offline, and blocks path traversal."
        ),
        "annotations": {
            "title": "Read Khudi Brain File",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "file": {
                    "type": "string",
                    "enum": list(ALLOWED_BRAIN_FILES),
                    "description": "Allowlisted Markdown filename inside the active brain directory.",
                },
                "tail_lines": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "description": "Optional number of trailing lines to return (1-500).",
                },
                "entry_id": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Optional exact entry ID (YYYY-MM-DD-slug) to extract from log.md.",
                },
            },
            "required": ["file"],
        },
    },
    {
        "name": "khudi_open_loops",
        "title": "Manage Open Loops Board",
        "description": (
            "List, add, update, or close active tasks on the `open-loops.md` keep-up board under an exclusive "
            "`flock` file lock with atomic writes. Use to park named buys, tickets, hunts, diary holds, sends, "
            "and waits the same turn they appear, update their status/next action, or close completed loops into "
            "`## Done (recent)`. Do not use for durable wisdoms or rules; call `khudi_append` instead. Strictly "
            "local and offline; preserves existing Markdown structure."
        ),
        "annotations": {
            "title": "Manage Open Loops Board",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["list", "add", "update", "close"],
                    "description": "Board operation: 'list' active loops, 'add' a new row, 'update' an existing row, or 'close' a row into Done (recent).",
                },
                "status": {
                    "type": "string",
                    "enum": list(OPEN_LOOP_STATUSES),
                    "description": "Loop status (required for 'add', optional for 'update').",
                },
                "what": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Short task/item title (required for 'add', and case-insensitive matcher for 'update'/'close').",
                },
                "who_qty": {
                    "type": "string",
                    "description": "Optional 'Who / Qty' column value.",
                },
                "budget_note": {
                    "type": "string",
                    "description": "Optional 'Budget / Note' column value.",
                },
                "next_action": {
                    "type": "string",
                    "description": "Optional 'Next action' column value.",
                },
                "named": {
                    "type": "string",
                    "description": "Optional 'Named' date/context (defaults to today's ISO date on 'add').",
                },
                "outcome": {
                    "type": "string",
                    "description": "Optional outcome summary recorded in '## Done (recent)' when action='close'.",
                },
                "include_done": {
                    "type": "boolean",
                    "description": "When true with action='list', also include rows from '## Done (recent)' (default: false).",
                    "default": False,
                },
            },
            "required": ["action"],
        },
    },
    {
        "name": "khudi_dream",
        "title": "Manage Autonomous Dreaming State",
        "description": (
            "Inspect per-profile Dreaming status (`status`), record a completed autonomous Dreaming pass "
            "(`mark_done`, advancing cutoffs and clearing handback), or record a blocked/failed run (`handback`, "
            "preserving prior cutoffs without advancing `last_success`). Use in a separate self-reflective Dreaming "
            "session or to check whether Dreaming is due. Do not run Dreaming synthesis inline during live user "
            "tasks. Strictly local and offline."
        ),
        "annotations": {
            "title": "Manage Autonomous Dreaming State",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["status", "mark_done", "handback"],
                    "description": "Dreaming state operation: 'status', 'mark_done', or 'handback'.",
                },
                "cutoff": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Optional ISO date or timestamp cutoff to record on 'mark_done'.",
                },
                "cutoffs": {
                    "type": "object",
                    "additionalProperties": {"type": "string"},
                    "description": "Optional map of source-name -> ISO cutoff string for 'mark_done'.",
                },
                "summary": {
                    "type": "string",
                    "description": "Optional concise summary of what the Dreaming pass consolidated (for 'mark_done').",
                },
                "reason": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Required explanation of why the Dreaming pass was handed back (for 'handback').",
                },
            },
            "required": ["action"],
        },
    },
    {
        "name": "khudi_people_query",
        "title": "Query People",
        "description": (
            "Run read-only queries against the local people database (`people.sqlite`): one-page source-cited person "
            "brief (`brief`), weighted warm-intro shortest paths (`intro`), isolated contacts with no warm path "
            "(`gaps`), salted Do-Not-Contact suppression check (`dnc_check`), open duplicate candidates "
            "(`merge_queue`), or aggregate counts and Social Capital Loop stage summary (`summary`). Use before "
            "meetings, intros, or outreach. Do not use to mutate records; call `khudi_people_record` instead. "
            "Strictly read-only, offline, and never exposes raw email addresses or DNC hashes."
        ),
        "annotations": {
            "title": "Query People",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["brief", "intro", "gaps", "dnc_check", "merge_queue", "summary"],
                    "description": "Read-only People query to execute.",
                },
                "target": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Person name, slug, or entity ID (required for 'brief' and 'intro').",
                },
                "start": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Optional start entity for 'intro' pathfinding (default: 'e_self').",
                },
                "max_depth": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 6,
                    "description": "Maximum graph hops for 'intro' or 'gaps' (1-6; default: 4).",
                    "default": 4,
                },
                "max_paths": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10,
                    "description": "Maximum warm-intro paths to return for 'intro' (1-10; default: 3).",
                    "default": 3,
                },
                "name": {
                    "type": "string",
                    "description": "Person name to check against dnc_hash when action='dnc_check'.",
                },
                "email": {
                    "type": "string",
                    "description": "Email address to check against dnc_hash when action='dnc_check'.",
                },
                "profile_url": {
                    "type": "string",
                    "description": "Profile URL to check against dnc_hash when action='dnc_check'.",
                },
            },
            "required": ["action"],
        },
    },
    {
        "name": "khudi_people_record",
        "title": "Record People Entity",
        "description": (
            "Initialise `people.sqlite` (`init`) or record/update a source-cited `person`, `org`, `room`, `edge`, "
            "or `touch` in the local people database under exclusive `flock`. Every mutation requires a non-empty "
            "`source` provenance string (URL or `'user-said'`), and `person` writes enforce fail-closed `dnc_hash` "
            "suppression checks. Use when logging new contacts, organisations, events, introductions, or touchpoints. "
            "Do not use for proof artifacts, pipeline stages, or snapshots (`khudi_people_proof_stage`) or destructive "
            "privacy/merge operations (`khudi_people_privacy`). Strictly local and offline."
        ),
        "annotations": {
            "title": "Record People Entity",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["init", "person", "org", "room", "edge", "touch"],
                    "description": "Entity action to perform.",
                },
                "source": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Provenance URL or 'user-said' (required for all actions except 'init').",
                },
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Entity name (required for 'person', 'org', 'room').",
                },
                "headline": {"type": "string", "description": "Short person headline/role summary (for 'person')."},
                "location": {"type": "string", "description": "City or venue location (for 'person' or 'room')."},
                "org": {"type": "string", "description": "Organisation name to link (for 'person')."},
                "title": {"type": "string", "description": "Role title at organisation (for 'person')."},
                "tier": {"type": "string", "description": "Optional priority tier label (for 'person')."},
                "warmth": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 3,
                    "description": "Warmth score 0..3 (for 'person'; warmth >= 2 logs sourced warmth evidence).",
                },
                "warmth_evidence": {"type": "string", "description": "Optional explicit warmth evidence source (for 'person')."},
                "approachability": {
                    "type": "string",
                    "enum": ["high", "med", "low"],
                    "description": "Approachability rating (for 'person').",
                },
                "verify_status": {
                    "type": "string",
                    "enum": ["VERIFIED", "UNVERIFIED", "STALE"],
                    "description": "Verification status (for 'person'; never downgrades VERIFIED to UNVERIFIED).",
                },
                "profile_url": {"type": "string", "description": "Public profile URL (for 'person')."},
                "email": {"type": "string", "description": "Optional email stored privately in SQLite, never exported in UI/briefs (for 'person')."},
                "notes": {"type": "string", "description": "Free-text notes (for 'person', 'org', 'room')."},
                "sector": {"type": "string", "description": "Industry/sector label (for 'org')."},
                "website": {"type": "string", "description": "Organisation website URL (for 'org')."},
                "starts_at": {"type": "string", "description": "ISO date/datetime of room/event (for 'room')."},
                "room_kind": {
                    "type": "string",
                    "enum": ["professional", "culture", "social", "academic"],
                    "description": "Event room category (for 'room').",
                },
                "door_status": {
                    "type": "string",
                    "enum": ["spotted", "invited", "tentative", "booked", "passed", "declined", "done"],
                    "description": "Qualification state of the room/door (for 'room').",
                },
                "url": {"type": "string", "description": "Event page URL (for 'room')."},
                "src": {"type": "string", "minLength": 1, "description": "Source entity name/ID (for 'edge'; e.g. 'self')."},
                "dst": {"type": "string", "minLength": 1, "description": "Destination entity name/ID (for 'edge')."},
                "edge_type": {"type": "string", "minLength": 1, "description": "Edge type from the People schema (e.g. 'knows', 'intro_path', 'colleague', 'attended', 'role_at')."},
                "degree": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 6,
                    "description": "Connection degree 1..6 (for 'edge'; default: 1).",
                },
                "confidence": {
                    "type": "string",
                    "enum": ["confirmed", "inferred", "candidate"],
                    "description": "Edge confidence level (for 'edge'; default: 'confirmed').",
                },
                "person": {"type": "string", "minLength": 1, "description": "Target person name/ID (for 'touch')."},
                "channel": {"type": "string", "minLength": 1, "description": "Interaction channel, e.g. 'room', 'email', 'intro', 'coffee' (for 'touch')."},
                "summary": {"type": "string", "minLength": 1, "description": "Concise factual summary of the touchpoint (for 'touch')."},
                "direction": {
                    "type": "string",
                    "enum": ["one_way", "two_way"],
                    "description": "Touch direction: 'two_way' (reciprocal) or 'one_way' (outreach/engagement only; default: 'two_way').",
                },
                "touched_at": {"type": "string", "description": "Optional ISO date of touch (defaults to today)."},
                "next_step": {"type": "string", "description": "Optional follow-up action (for 'touch')."},
            },
            "required": ["action"],
        },
    },
    {
        "name": "khudi_people_proof_stage",
        "title": "Manage People Proof, Stages & Snapshots",
        "description": (
            "Manage Social Capital Loop proof artifacts (`proof_add`, `proof_verify`), relationship pipeline stages "
            "(`stage_set`, `stage_confirm`), and verified atomic SQLite backup snapshots (`snapshot`) in "
            "`people.sqlite`. Use to record/verify proof evidence, advance or confirm pipeline stages, or create a "
            "Syncthing-safe snapshot. Do not use for creating people/orgs/edges (`khudi_people_record`) or privacy "
            "deletions (`khudi_people_privacy`). Strictly local and offline."
        ),
        "annotations": {
            "title": "Manage People Proof, Stages & Snapshots",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["proof_add", "proof_verify", "stage_set", "stage_confirm", "snapshot"],
                    "description": "Proof, stage, or snapshot operation.",
                },
                "source": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Provenance URL or 'user-said' (required for all actions except 'snapshot').",
                },
                "title": {"type": "string", "minLength": 1, "description": "Proof artifact title (for 'proof_add')."},
                "evidence_ref": {"type": "string", "minLength": 1, "description": "Link, screenshot path, or citation reference (for 'proof_add')."},
                "proof_kind": {
                    "type": "string",
                    "enum": ["link", "screenshot", "citation", "artifact"],
                    "description": "Proof artifact category (for 'proof_add'; default: 'link').",
                },
                "entity": {"type": "string", "description": "Optional entity name/ID to associate with the proof (for 'proof_add')."},
                "verified": {"type": "boolean", "description": "Whether the proof is already verified (for 'proof_add'; default: false)."},
                "verified_by": {"type": "string", "description": "Verifier label, e.g. 'user' (for 'proof_add' or 'proof_verify')."},
                "notes": {"type": "string", "description": "Optional proof notes (for 'proof_add')."},
                "proof_id": {"type": "integer", "minimum": 1, "description": "Existing proof row ID to verify (for 'proof_verify')."},
                "person": {"type": "string", "minLength": 1, "description": "Target person name/ID (for 'stage_set')."},
                "stage": {
                    "type": "string",
                    "enum": ["catalogued", "warm", "met", "active", "paused", "outcome"],
                    "description": "Target pipeline stage (for 'stage_set').",
                },
                "next_step": {"type": "string", "description": "Optional pipeline next step (for 'stage_set')."},
                "due_date": {"type": "string", "description": "Optional ISO due date (for 'stage_set')."},
                "confirm": {"type": "boolean", "description": "Confirm stage immediately if user explicitly approved (for 'stage_set'; default: false)."},
                "hist_id": {"type": "integer", "minimum": 1, "description": "Candidate pipeline_history row ID to confirm (for 'stage_confirm')."},
                "out_path": {"type": "string", "minLength": 1, "description": "Optional custom destination path for SQLite snapshot (for 'snapshot')."},
            },
            "required": ["action"],
        },
    },
    {
        "name": "khudi_people_privacy",
        "title": "Manage People Privacy & Merges",
        "description": (
            "Execute high-trust, destructive or irreversible People privacy and deduplication actions: "
            "add a per-DB salted Do-Not-Contact suppression hash (`dnc_add`), hard-delete a person and all "
            "plaintext rows/history with `PRAGMA secure_delete` plus salted DNC tombstone (`forget`), or merge a "
            "duplicate person record into a canonical record (`merge`). Use ONLY on explicit user confirmation. "
            "Do not use for routine edits or lookups; call `khudi_people_query` or `khudi_people_record` instead. "
            "Strictly local and offline."
        ),
        "annotations": {
            "title": "Manage People Privacy & Merges",
            "readOnlyHint": False,
            "destructiveHint": True,
            "idempotentHint": False,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["dnc_add", "forget", "merge"],
                    "description": "Privacy or merge operation: 'dnc_add', 'forget', or 'merge'.",
                },
                "kind": {
                    "type": "string",
                    "enum": ["name", "email", "profile_url"],
                    "description": "Identifier type to hash into dnc_hash (required for 'dnc_add').",
                },
                "value": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Identifier value to hash and suppress (required for 'dnc_add').",
                },
                "reason": {
                    "type": "string",
                    "description": "Suppression or forget reason code (for 'dnc_add' or 'forget'; default: 'request').",
                },
                "target": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Person name, slug, or entity ID to hard-delete and suppress (required for 'forget').",
                },
                "keep": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Canonical person name/ID to keep (required for 'merge').",
                },
                "drop": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Duplicate person name/ID to merge into keep (required for 'merge').",
                },
                "source": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Provenance source for the merge (required for 'merge', e.g. 'user-said').",
                },
            },
            "required": ["action"],
        },
    },
    {
        "name": "khudi_doctor",
        "title": "Run Khudi Offline Diagnostics",
        "description": (
            "Run full offline Khudi environment diagnostics via `doctor.run_doctor`: checks Python version, "
            "SQLite FTS5/sqlite-vec availability, config and brain files, Two-Voice lint health, FTS5 index "
            "warmth, detected local harnesses, Dreaming state, backup freshness, and layer binary dependencies. "
            "Use when troubleshooting setup, indexing, or harness sync issues. Do not use for a brief session-start "
            "summary; call `khudi_status` instead. Strictly read-only and offline (update network checks disabled)."
        ),
        "annotations": {
            "title": "Run Khudi Offline Diagnostics",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "profile": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Optional profile name to diagnose (defaults to active server profile).",
                },
            },
        },
    },
    {
        "name": "khudi_layers",
        "title": "Inspect Khudi Layers & Skills",
        "description": (
            "List installed community/local Khudi layers, active skills (including private `brain/skills/` "
            "overrides and disabled skills), Hub UI routes (`/layers/<slug>/`), and missing binary dependency "
            "hints (Nix/brew/apt) in read-only mode. Use when checking which capabilities, layers, or tools are "
            "available in this Khudi environment. Do not use to install or remove layers (use the `khudi layer` "
            "CLI). Strictly read-only and offline."
        ),
        "annotations": {
            "title": "Inspect Khudi Layers & Skills",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "profile": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Optional profile name to inspect (defaults to active server profile).",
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


def _sync_store(store: SQLiteFTSStore, brain_dir: Path, disabled: set[str] | list[str] = ()) -> dict:
    return sync_from_brain(
        store, brain_dir, skill_dirs=skill_roots(), tool_dirs=layer_tool_dirs(), disabled_skills=set(disabled)
    )


# Tools that belong to an optional layer are offered only while that layer is on.
_LAYER_TOOLS = {"khudi_people_": "people", "khudi_open_loops": "day", "khudi_morning_brief": "day"}


def _layer_for(name: str) -> str:
    return next((layer for prefix, layer in _LAYER_TOOLS.items() if name.startswith(prefix)), "")


def _offered(items: list[dict]) -> list[dict]:
    on = {layer: layer_on(layer) for layer in set(_LAYER_TOOLS.values())}
    return [t for t in items if on.get(_layer_for(t["name"]), True)]


def _dream_status_for_brain(brain_dir: Path) -> dict:
    """Call dreaming_status with per-profile state compatibility across nudges.py versions."""
    load_fn = getattr(nudges_mod, "load_dream_state", None)
    supports_brain_dir = False
    if load_fn is not None:
        try:
            supports_brain_dir = "brain_dir" in inspect.signature(load_fn).parameters
        except (TypeError, ValueError):
            supports_brain_dir = False
    if supports_brain_dir:
        return dreaming_status(brain_dir)
    profile_state = brain_dir.parent / "dream-state.json"
    return dreaming_status(brain_dir, state_path=profile_state)


def _dream_mark_done_for_brain(
    brain_dir: Path,
    *,
    cutoff: str | None = None,
    cutoffs: dict[str, str] | None = None,
    summary: str = "",
) -> dict:
    fn = getattr(nudges_mod, "record_dream_done", None) or getattr(nudges_mod, "mark_dream_done", None)
    if fn is None:
        raise RuntimeError("nudges module does not expose record_dream_done or mark_dream_done")
    params = inspect.signature(fn).parameters
    kwargs: dict[str, Any] = {"cutoff": cutoff, "cutoffs": cutoffs, "summary": summary}
    if "brain_dir" in params:
        kwargs["brain_dir"] = brain_dir
    else:
        kwargs["state_path"] = brain_dir.parent / "dream-state.json"
    return fn(**kwargs)


def _dream_handback_for_brain(brain_dir: Path, reason: str) -> dict:
    fn = getattr(nudges_mod, "record_dream_handback", None) or getattr(nudges_mod, "mark_dream_handback", None)
    if fn is None:
        raise RuntimeError("nudges module does not expose record_dream_handback or mark_dream_handback")
    params = inspect.signature(fn).parameters
    kwargs: dict[str, Any] = {}
    if "brain_dir" in params:
        kwargs["brain_dir"] = brain_dir
    else:
        kwargs["state_path"] = brain_dir.parent / "dream-state.json"
    return fn(reason, **kwargs)


def _clean_cell(val: Any) -> str:
    return " ".join(str(val or "").replace("|", "/").splitlines()).strip()


def _split_md_row(line: str) -> list[str] | None:
    s = line.strip()
    if not (s.startswith("|") and s.endswith("|")):
        return None
    cells = [c.strip() for c in s[1:-1].split("|")]
    if all(c and set(c) <= {"-", ":"} for c in cells):
        return None
    return cells


def _parse_open_loops(text: str) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    live: list[dict[str, str]] = []
    done: list[dict[str, str]] = []
    section = ""
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("## "):
            hdr = stripped[3:].strip().lower()
            if hdr.startswith("live"):
                section = "live"
            elif hdr.startswith("done"):
                section = "done"
            else:
                section = ""
            continue
        cells = _split_md_row(line)
        if not cells:
            continue
        if section == "live":
            if len(cells) >= 6 and cells[0].lower() == "status" and cells[1].lower() == "what":
                continue
            if not any(cells):
                continue
            padded = (cells + [""] * 6)[:6]
            live.append(
                {
                    "status": padded[0],
                    "what": padded[1],
                    "who_qty": padded[2],
                    "budget_note": padded[3],
                    "next_action": padded[4],
                    "named": padded[5],
                }
            )
        elif section == "done":
            if len(cells) >= 3 and cells[0].lower() == "closed" and cells[1].lower() == "what":
                continue
            if not any(cells):
                continue
            padded = (cells + [""] * 3)[:3]
            done.append({"closed": padded[0], "what": padded[1], "outcome": padded[2]})
    return live, done


def _render_open_loops(live: list[dict[str, str]], done: list[dict[str, str]]) -> str:
    lines = [
        "# Open Loops (Live tasks tier — active keep-up board)",
        "",
        "Park named buys, tickets, hunts, diary holds, sends, and waits here the same turn they appear so nothing drops when topics shift.",
        "",
        "Statuses: `TICKETS` | `HUNT` | `SHOOT` | `BUY` | `DIARY` | `SEND` | `WAIT` | `DONE` | `QUALIFIED OUT`",
        "",
        "## Live",
        "",
        "| Status | What | Who / Qty | Budget / Note | Next action | Named |",
        "|---|---|---|---|---|---|",
    ]
    if live:
        for row in live:
            lines.append(
                f"| {_clean_cell(row['status'])} | {_clean_cell(row['what'])} | {_clean_cell(row['who_qty'])} "
                f"| {_clean_cell(row['budget_note'])} | {_clean_cell(row['next_action'])} | {_clean_cell(row['named'])} |"
            )
    else:
        lines.append("| | | | | | |")

    lines.extend(
        [
            "",
            "## Done (recent)",
            "",
            "| Closed | What | Outcome |",
            "|---|---|---|",
        ]
    )
    if done:
        for row in done:
            lines.append(
                f"| {_clean_cell(row['closed'])} | {_clean_cell(row['what'])} | {_clean_cell(row['outcome'])} |"
            )
    else:
        lines.append("| | | |")

    return "\n".join(lines) + "\n"


def _handle_open_loops(brain_dir: Path, arguments: dict[str, Any]) -> tuple[str, bool]:
    action = str(arguments.get("action") or "").strip().lower()
    if action not in {"list", "add", "update", "close"}:
        return "error: 'action' must be one of list, add, update, close", True

    loops_path = brain_dir / "open-loops.md"
    if not brain_dir.is_dir():
        return f"Brain is not initialised at {brain_dir}. Call khudi_init first.", True

    if action == "list":
        if not loops_path.is_file():
            return "open-loops.md not found yet (0 live loops). Use action='add' or call khudi_init.", False
        live, done = _parse_open_loops(loops_path.read_text(encoding="utf-8", errors="replace"))
        include_done = bool(arguments.get("include_done", False))
        active_count = sum(1 for r in live if r["status"].upper() not in {"DONE", "QUALIFIED OUT"})
        out = [f"open-loops ({active_count} active / {len(live)} live row(s))"]
        for idx, r in enumerate(live, 1):
            parts = [f"{idx}. [{r['status']}] {r['what']}"]
            if r["who_qty"]:
                parts.append(f"who/qty: {r['who_qty']}")
            if r["budget_note"]:
                parts.append(f"note: {r['budget_note']}")
            if r["next_action"]:
                parts.append(f"next: {r['next_action']}")
            if r["named"]:
                parts.append(f"named: {r['named']}")
            out.append(" · ".join(parts))
        if include_done:
            out.append(f"\ndone (recent): {len(done)} row(s)")
            for r in done:
                out.append(f"- [{r['closed']}] {r['what']} — {r['outcome']}")
        return "\n".join(out), False

    lock_path = brain_dir / "open-loops.md.lock"
    with open(lock_path, "a", encoding="utf-8") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        if not loops_path.is_file():
            stub = data_root() / "stubs" / "open-loops.md"
            if stub.is_file():
                shutil.copy2(stub, loops_path)
            else:
                loops_path.write_text(_render_open_loops([], []), encoding="utf-8")
        live, done = _parse_open_loops(loops_path.read_text(encoding="utf-8", errors="replace"))

        what = _clean_cell(arguments.get("what"))
        if not what:
            return f"error: 'what' is required for action='{action}'", True

        if action == "add":
            status = _clean_cell(arguments.get("status")).upper()
            if status not in OPEN_LOOP_STATUSES:
                return f"error: 'status' must be one of {', '.join(OPEN_LOOP_STATUSES)}", True
            row = {
                "status": status,
                "what": what,
                "who_qty": _clean_cell(arguments.get("who_qty")),
                "budget_note": _clean_cell(arguments.get("budget_note")),
                "next_action": _clean_cell(arguments.get("next_action")),
                "named": _clean_cell(arguments.get("named")) or datetime.date.today().isoformat(),
            }
            live.append(row)
            msg = f"added open loop: [{row['status']}] {row['what']} (live count: {len(live)})"

        elif action == "update":
            needle = what.lower()
            matches = [i for i, r in enumerate(live) if r["what"].lower() == needle]
            if not matches:
                matches = [i for i, r in enumerate(live) if needle in r["what"].lower()]
            if not matches:
                return f"error: no live open loop matching '{what}'", True
            if len(matches) > 1:
                names = ", ".join(live[i]["what"] for i in matches[:5])
                return f"error: ambiguous match for '{what}': {names}", True
            idx = matches[0]
            row = live[idx]
            if arguments.get("status") is not None:
                st = _clean_cell(arguments.get("status")).upper()
                if st not in OPEN_LOOP_STATUSES:
                    return f"error: invalid status '{st}'; expected one of {', '.join(OPEN_LOOP_STATUSES)}", True
                row["status"] = st
            for key in ("who_qty", "budget_note", "next_action", "named"):
                if arguments.get(key) is not None:
                    row[key] = _clean_cell(arguments.get(key))
            msg = f"updated open loop: [{row['status']}] {row['what']}"

        else:  # close
            needle = what.lower()
            matches = [i for i, r in enumerate(live) if r["what"].lower() == needle]
            if not matches:
                matches = [i for i, r in enumerate(live) if needle in r["what"].lower()]
            if not matches:
                return f"error: no live open loop matching '{what}' to close", True
            if len(matches) > 1:
                names = ", ".join(live[i]["what"] for i in matches[:5])
                return f"error: ambiguous match for '{what}': {names}", True
            removed = live.pop(matches[0])
            outcome = _clean_cell(arguments.get("outcome")) or _clean_cell(arguments.get("status")) or "DONE"
            closed_date = datetime.date.today().isoformat()
            done.insert(0, {"closed": closed_date, "what": removed["what"], "outcome": outcome})
            msg = f"closed open loop: {removed['what']} -> {outcome} ({closed_date})"

        new_text = _render_open_loops(live, done)
        tmp = loops_path.with_suffix(".md.tmp")
        tmp.write_text(new_text, encoding="utf-8")
        with open(tmp, "r+", encoding="utf-8") as fh:
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, loops_path)
    return msg, False


def _build_status_payload(
    *,
    prof_name: str,
    brain_dir: Path,
    prof_cfg: dict,
) -> dict[str, Any]:
    initialised = brain_dir.is_dir() and (brain_dir / "log.md").is_file()
    disabled = list(prof_cfg.get("disabled_skills") or ())
    active_skills = collect_skills(brain_dir, disabled)
    layers = list_installed_layers()
    onb = onboarding_status(brain_dir)
    dream = _dream_status_for_brain(brain_dir) if initialised else {
        "due": False,
        "last_dream": None,
        "new_entries": 0,
        "handed_back": None,
    }
    bk = backup_status(brain_dir) if initialised else {"due": False, "detail": "not initialised yet"}
    return {
        "version": __version__,
        "profile": prof_name,
        "initialised": initialised,
        "brain_dir": str(brain_dir),
        "skills_active": len(active_skills),
        "disabled_skills": disabled,
        "layers": [
            {
                "slug": l.get("slug"),
                "name": l.get("name"),
                "version": l.get("version"),
                "kind": l.get("kind"),
                "skills": l.get("skills", []),
                "ui_route": f"/layers/{l['slug']}/" if l.get("ui_dir") else None,
                "missing_bins": (l.get("deps") or {}).get("missing") or [],
            }
            for l in layers
        ],
        "onboarding": {"stage": onb.get("stage"), "due": bool(onb.get("due"))},
        "dreaming": dream,
        "backup": bk,
        "web_hub_url": "http://127.0.0.1:8420/",
    }


def handle_tool_call(
    name: str,
    arguments: dict[str, Any],
    *,
    brain_dir: Path,
    db_path: Path,
    prof_cfg: dict,
    profile_name: str = "default",
) -> tuple[str, bool]:
    """Execute one MCP tool call and return (text, is_error)."""
    if not isinstance(arguments, dict):
        return (
            "error: tool arguments must be a JSON object matching inputSchema. "
            "Recovery: inspect tools/list and retry with an object.",
            True,
        )

    name = name.replace("khudi_codex_", "khudi_people_")  # names used before 0.7
    layer = _layer_for(name)
    if layer and not layer_on(layer):
        return f"error: '{name}' belongs to the '{layer}' layer, which is off. Ask the user, then run `khudi layer add {layer}`.", True

    if name == "khudi_init" and needs_migration():
        return "error: an upgrade from an earlier version is waiting. Ask the user to run `khudi sync` in a terminal and follow what it says.", True

    if name == "khudi_init":
        prof_arg = str(arguments.get("profile") or "").strip() or None
        sync_h = bool(arguments.get("sync_harnesses", True))
        if prof_arg:
            prof_name, bdir, dpath, pcfg = resolve_paths(prof_arg, None)
        else:
            prof_name = profile_name
            bdir, dpath, pcfg = brain_dir, db_path, prof_cfg
        created = _seed_brain_stubs(bdir)
        disabled = list(pcfg.get("disabled_skills") or ())
        cfg_file = save_profile_config(prof_name, bdir, dpath, set_active=True)
        for layer in arguments.get("layers") or []:
            try:
                add_layer(str(layer), bdir)
            except LayerError as e:
                return f"error: {e}", True
        synced_harnesses: list[str] = []
        if sync_h:
            rep = sync_skills_to_harnesses(bdir, disabled_skills=disabled)
            synced_harnesses = [info["label"] for info in rep.values() if info.get("detected")]
        store = SQLiteFTSStore(dpath)
        try:
            idx = _sync_store(store, bdir, disabled)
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
            return "error: 'query' is required and must be a non-empty string", True
        task = arguments.get("task")
        raw_limit = arguments.get("limit", 8)
        if isinstance(raw_limit, bool) or not isinstance(raw_limit, int):
            return "error: 'limit' must be an integer between 1 and 20", True
        limit = max(1, min(20, raw_limit))
        scope = str(arguments.get("scope") or detect_workspace_scope())
        sess_key = str(arguments.get("session_id") or "")
        sess = load_session(sess_key) if sess_key else {"recent_ids": [], "seen_ids": [], "recent_queries": []}
        effective_q = build_turn_query(query, sess) if sess_key else query
        disabled = {d.removeprefix("khudi-") for d in (prof_cfg.get("disabled_skills") or ())}
        if not brain_dir.is_dir():
            nudges = collect_nudges(brain_dir, allow_network=False)
            msg = f"No Khudi brain initialised yet at {brain_dir}. Call `khudi_init` or run `khudi init`.\n"
            if nudges:
                msg += "\n" + "\n".join(nudges) + "\n"
            return msg, False
        store = SQLiteFTSStore(db_path)
        try:
            _sync_store(store, brain_dir, disabled)
            hits = store.search(
                effective_q,
                task=task,
                limit=limit,
                scope=scope,
                seen_ids=set(sess.get("seen_ids") or []),
                recent_ids=set(sess.get("recent_ids") or []),
                disabled_skills=disabled,
            )
            core, _ = build_core(brain_dir, scope=scope)
            digest = core_digest(core)
            out = format_context(hits, query=query, scope=scope)
            if core and (not sess_key or sess.get("core") != digest):
                out = f"{core}\n\n{out}"
            playbook = topic_text(brain_dir, task)
            if playbook:
                out = f"{playbook}\n\n{out}"
            if sess_key:
                record_turn(sess_key, query, [h.obj.id for h in hits], core=digest)
            nudges = collect_nudges(brain_dir, allow_network=False)
            if nudges:
                out = out.rstrip() + "\n\n" + "\n".join(nudges) + "\n"
            return people_mod.hide_blocked(brain_dir, out), False
        finally:
            store.close()

    if name == "khudi_append":
        entry = str(arguments.get("entry") or "")
        dry_run = bool(arguments.get("dry_run", False))
        try:
            if entry:
                eid, warns, sups = append_entry(brain_dir, entry, dry_run=dry_run)
            else:
                given = {k: str(arguments[k]) for k in ("kind", "topic", "read", "scope") if arguments.get(k)}
                eid, warns, sups = remember(
                    brain_dir, str(arguments.get("quote") or ""), str(arguments.get("call") or ""), dry_run=dry_run, source="chat (MCP)", **given
                )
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
        if not brain_dir.is_dir() or not (brain_dir / "log.md").is_file():
            return (
                f"Brain is not initialised at {brain_dir}. Call khudi_init first before running khudi_lint.",
                True,
            )
        leak_check = bool(arguments.get("leak_check", False))
        warns, ids = run_lint(
            brain_dir,
            read_only=True,
            leak_check=leak_check,
            pronoun_name=prof_cfg.get("pronoun_name"),
            preferred_pronouns=prof_cfg.get("pronouns", "they/them"),
        )
        if not warns:
            return f"clean ({len(ids)} entries checked, 0 warnings)", False
        header = f"lint found {len(warns)} warning(s) across {len(ids)} entries:"
        return header + "\n" + "\n".join(f"WARN khudi: {w}" for w in warns), False

    if name == "khudi_status":
        prof_arg = str(arguments.get("profile") or "").strip() or None
        if prof_arg:
            prof_name, bdir, _, pcfg = resolve_paths(prof_arg, None)
        else:
            prof_name = profile_name
            bdir, pcfg = brain_dir, prof_cfg
        payload = _build_status_payload(prof_name=prof_name, brain_dir=bdir, prof_cfg=pcfg)
        dream = payload["dreaming"]
        hb = dream.get("handed_back")
        hb_str = hb.get("reason", "unknown") if isinstance(hb, dict) else "none"
        uncov = f", uncovered_evenings: {dream['uncovered_evenings']}" if "uncovered_evenings" in dream else ""
        lines = [
            f"khudi_status (version {payload['version']}, profile '{payload['profile']}')",
            f"- initialised: {payload['initialised']} (brain: {payload['brain_dir']})",
            f"- skills active: {payload['skills_active']} (layers: {len(payload['layers'])})",
            f"- onboarding: {payload['onboarding']['stage']} ({'due' if payload['onboarding']['due'] else 'complete'})",
            f"- dreaming: {'due' if dream['due'] else 'clean'} (last: {dream['last_dream'] or 'none'}, new: {dream['new_entries']}{uncov}, handback: {hb_str})",
            f"- backup: {payload['backup']['detail']}",
            f"- web hub: run `khudi ui` -> {payload['web_hub_url']}",
        ]
        for l in payload["layers"]:
            miss = l.get("missing_bins") or []
            hint = f" | missing: {', '.join(m['bin'] + ' -> ' + m['hint'] for m in miss)}" if miss else ""
            ui_tag = f" | ui: {l['ui_route']}" if l.get("ui_route") else ""
            lines.append(f"- layer '{l['slug']}': {len(l['skills'])} skill(s){ui_tag}{hint}")
        return "\n".join(lines), False

    if name == "khudi_brain_read":
        fname = str(arguments.get("file") or "").strip()
        if fname not in ALLOWED_BRAIN_FILES or "/" in fname or "\\" in fname or ".." in fname:
            return (
                f"error: file '{fname}' is not allowed. Must be one of: {', '.join(ALLOWED_BRAIN_FILES)}",
                True,
            )
        fpath = (brain_dir / fname).resolve()
        try:
            fpath.relative_to(brain_dir.resolve())
        except ValueError:
            return "error: path traversal blocked", True
        if not fpath.is_file():
            return f"File {fname} not found at {fpath}. Call khudi_init first.", True
        text = fpath.read_text(encoding="utf-8", errors="replace")
        entry_id = str(arguments.get("entry_id") or "").strip()
        if entry_id:
            if fname != "log.md":
                return "error: 'entry_id' lookup is only supported when file='log.md'", True
            for eid, _, elines in wisdoms_mod.entries(text):
                if eid == entry_id:
                    return "\n".join(elines), False
            return f"error: entry_id '{entry_id}' not found in log.md", True
        tail = arguments.get("tail_lines")
        if tail is not None:
            if isinstance(tail, bool) or not isinstance(tail, int) or tail < 1 or tail > 500:
                return "error: 'tail_lines' must be an integer between 1 and 500", True
            all_lines = text.splitlines()
            sliced = all_lines[-tail:]
            return f"# {fname} (last {len(sliced)} of {len(all_lines)} lines)\n\n" + "\n".join(sliced), False
        return text, False

    if name == "khudi_open_loops":
        return _handle_open_loops(brain_dir, arguments)

    if name == "khudi_dream":
        action = str(arguments.get("action") or "").strip().lower()
        if action not in {"status", "mark_done", "handback"}:
            return "error: 'action' must be one of status, mark_done, handback", True
        if action == "status":
            if not brain_dir.is_dir():
                return f"Brain is not initialised at {brain_dir}. Call khudi_init first.", True
            st = _dream_status_for_brain(brain_dir)
            return json.dumps(st, indent=2), False
        if action == "mark_done":
            cutoff = str(arguments.get("cutoff") or "").strip() or None
            raw_cutoffs = arguments.get("cutoffs")
            if raw_cutoffs is not None and not isinstance(raw_cutoffs, dict):
                return "error: 'cutoffs' must be an object mapping source names to ISO date/time strings", True
            summary = str(arguments.get("summary") or "")
            st = _dream_mark_done_for_brain(brain_dir, cutoff=cutoff, cutoffs=raw_cutoffs, summary=summary)
            return json.dumps(st, indent=2), False
        reason = str(arguments.get("reason") or "").strip()
        if not reason:
            return "error: 'reason' is required for action='handback'", True
        st = _dream_handback_for_brain(brain_dir, reason)
        return json.dumps(st, indent=2), False

    if name == "khudi_people_query":
        action = str(arguments.get("action") or "").strip().lower()
        try:
            if action == "brief":
                target = str(arguments.get("target") or "").strip()
                if not target:
                    return "error: 'target' is required for action='brief'", True
                return json.dumps(people_mod.person_brief(brain_dir, target), indent=2), False
            if action == "intro":
                target = str(arguments.get("target") or "").strip()
                if not target:
                    return "error: 'target' is required for action='intro'", True
                start = str(arguments.get("start") or "e_self").strip() or "e_self"
                max_depth = max(1, min(6, int(arguments.get("max_depth", 4))))
                max_paths = max(1, min(10, int(arguments.get("max_paths", 3))))
                paths = people_mod.shortest_paths(
                    brain_dir, target, start=start, max_depth=max_depth, max_paths=max_paths
                )
                return json.dumps({"start": start, "target": target, "paths": paths}, indent=2), False
            if action == "gaps":
                max_depth = max(1, min(6, int(arguments.get("max_depth", 4))))
                gaps = people_mod.find_gaps(brain_dir, max_depth=max_depth)
                return json.dumps({"count": len(gaps), "gaps": gaps}, indent=2), False
            if action == "dnc_check":
                nm = str(arguments.get("name") or "")
                em = str(arguments.get("email") or "")
                pu = str(arguments.get("profile_url") or "")
                if not (nm.strip() or em.strip() or pu.strip()):
                    return "error: supply at least one of 'name', 'email', or 'profile_url' for dnc_check", True
                suppressed = people_mod.dnc_check(brain_dir, name=nm, email=em, profile_url=pu)
                return json.dumps({"suppressed": suppressed}, indent=2), False
            if action == "merge_queue":
                items = people_mod.list_merge_queue(brain_dir)
                return json.dumps({"count": len(items), "merge_queue": items}, indent=2), False
            if action == "summary":
                snap = people_mod.export_people(brain_dir)
                loop = people_mod.export_social_loop(brain_dir)
                return json.dumps(
                    {
                        "present": snap["present"],
                        "counts": snap["counts"],
                        "stages": loop["stages"],
                        "stage_reasons": loop["stage_reasons"],
                    },
                    indent=2,
                ), False
            return "error: 'action' must be one of brief, intro, gaps, dnc_check, merge_queue, summary", True
        except people_mod.PeopleError as e:
            return f"people error: {e}", True

    if name == "khudi_people_record":
        action = str(arguments.get("action") or "").strip().lower()
        try:
            if action == "init":
                db = people_mod.init_people(brain_dir)
                return f"Initialised People at {db}", False
            source = str(arguments.get("source") or "").strip()
            if not source:
                return "error: 'source' (URL or 'user-said') is required for People writes", True
            if action == "person":
                pid = people_mod.add_person(
                    brain_dir,
                    name=str(arguments.get("name") or ""),
                    source=source,
                    headline=str(arguments.get("headline") or ""),
                    location=str(arguments.get("location") or ""),
                    org=str(arguments.get("org") or ""),
                    title=str(arguments.get("title") or ""),
                    tier=str(arguments.get("tier") or ""),
                    warmth=int(arguments.get("warmth", 0)),
                    warmth_evidence=str(arguments.get("warmth_evidence") or ""),
                    approachability=arguments.get("approachability"),
                    verify_status=arguments.get("verify_status"),
                    profile_url=str(arguments.get("profile_url") or ""),
                    email=str(arguments.get("email") or ""),
                    notes=str(arguments.get("notes") or ""),
                    actor="mcp",
                )
                return json.dumps({"person_id": pid, "name": str(arguments.get("name") or "").strip()}, indent=2), False
            if action == "org":
                oid = people_mod.add_org(
                    brain_dir,
                    name=str(arguments.get("name") or ""),
                    source=source,
                    sector=str(arguments.get("sector") or ""),
                    website=str(arguments.get("website") or ""),
                    notes=str(arguments.get("notes") or ""),
                    actor="mcp",
                )
                return json.dumps({"org_id": oid, "name": str(arguments.get("name") or "").strip()}, indent=2), False
            if action == "room":
                rid = people_mod.add_room(
                    brain_dir,
                    name=str(arguments.get("name") or ""),
                    source=source,
                    starts_at=str(arguments.get("starts_at") or ""),
                    location=str(arguments.get("location") or ""),
                    room_kind=arguments.get("room_kind"),
                    door_status=arguments.get("door_status"),
                    url=str(arguments.get("url") or ""),
                    notes=str(arguments.get("notes") or ""),
                    actor="mcp",
                )
                return json.dumps({"room_id": rid, "name": str(arguments.get("name") or "").strip()}, indent=2), False
            if action == "edge":
                src_id, dst_id = people_mod.add_edge(
                    brain_dir,
                    src=str(arguments.get("src") or ""),
                    dst=str(arguments.get("dst") or ""),
                    edge_type=str(arguments.get("edge_type") or ""),
                    source=source,
                    degree=int(arguments.get("degree", 1)),
                    confidence=str(arguments.get("confidence") or "confirmed"),
                    actor="mcp",
                )
                return json.dumps({"src_id": src_id, "dst_id": dst_id, "edge_type": arguments.get("edge_type")}, indent=2), False
            if action == "touch":
                tid = people_mod.log_touch(
                    brain_dir,
                    person=str(arguments.get("person") or ""),
                    channel=str(arguments.get("channel") or ""),
                    summary=str(arguments.get("summary") or ""),
                    source=source,
                    direction=str(arguments.get("direction") or "two_way"),
                    touched_at=arguments.get("touched_at"),
                    next_step=str(arguments.get("next_step") or ""),
                    actor="mcp",
                )
                return json.dumps({"touch_id": tid}, indent=2), False
            return "error: 'action' must be one of init, person, org, room, edge, touch", True
        except people_mod.PeopleError as e:
            return f"people error: {e}", True

    if name == "khudi_people_proof_stage":
        action = str(arguments.get("action") or "").strip().lower()
        try:
            if action == "snapshot":
                out_raw = str(arguments.get("out_path") or "").strip()
                res = people_mod.snapshot_people(brain_dir, out_path=Path(out_raw) if out_raw else None)
                return json.dumps(res, indent=2), False
            source = str(arguments.get("source") or "").strip()
            if not source:
                return f"error: 'source' is required for action='{action}'", True
            if action == "proof_add":
                pid = people_mod.add_proof(
                    brain_dir,
                    title=str(arguments.get("title") or ""),
                    evidence_ref=str(arguments.get("evidence_ref") or ""),
                    source=source,
                    proof_kind=str(arguments.get("proof_kind") or "link"),
                    entity=str(arguments.get("entity") or ""),
                    verified=bool(arguments.get("verified", False)),
                    verified_by=str(arguments.get("verified_by") or ""),
                    notes=str(arguments.get("notes") or ""),
                    actor="mcp",
                )
                return json.dumps({"proof_id": pid}, indent=2), False
            if action == "proof_verify":
                proof_id = arguments.get("proof_id")
                if isinstance(proof_id, bool) or not isinstance(proof_id, int) or proof_id < 1:
                    return "error: 'proof_id' must be a positive integer", True
                res = people_mod.verify_proof(
                    brain_dir,
                    proof_id,
                    source=source,
                    verified_by=str(arguments.get("verified_by") or "user"),
                    actor="mcp",
                )
                return json.dumps(res, indent=2), False
            if action == "stage_set":
                res = people_mod.set_stage(
                    brain_dir,
                    person=str(arguments.get("person") or ""),
                    stage=str(arguments.get("stage") or ""),
                    source=source,
                    next_step=str(arguments.get("next_step") or ""),
                    due_date=str(arguments.get("due_date") or ""),
                    confirm=bool(arguments.get("confirm", False)),
                    actor="mcp",
                )
                return json.dumps(res, indent=2), False
            if action == "stage_confirm":
                hist_id = arguments.get("hist_id")
                if isinstance(hist_id, bool) or not isinstance(hist_id, int) or hist_id < 1:
                    return "error: 'hist_id' must be a positive integer", True
                res = people_mod.confirm_stage(brain_dir, hist_id, source=source, actor="mcp")
                return json.dumps(res, indent=2), False
            return "error: 'action' must be one of proof_add, proof_verify, stage_set, stage_confirm, snapshot", True
        except people_mod.PeopleError as e:
            return f"people error: {e}", True

    if name == "khudi_people_privacy":
        action = str(arguments.get("action") or "").strip().lower()
        try:
            if action == "dnc_add":
                kind = str(arguments.get("kind") or "").strip().lower()
                if kind not in {"name", "email", "profile_url"}:
                    return "error: 'kind' must be one of name, email, profile_url", True
                val = str(arguments.get("value") or "").strip()
                if not val:
                    return "error: 'value' is required for dnc_add", True
                reason = str(arguments.get("reason") or "request").strip() or "request"
                h = people_mod.dnc_add(brain_dir, kind=kind, value=val, reason=reason)
                return json.dumps({"action": "dnc_add", "kind": kind, "hash_prefix": h[:16], "reason": reason}, indent=2), False
            if action == "forget":
                target = str(arguments.get("target") or "").strip()
                if not target:
                    return "error: 'target' is required for forget", True
                reason = str(arguments.get("reason") or "request").strip() or "request"
                res = people_mod.forget_person(brain_dir, target, reason=reason, actor="mcp", index=db_path)
                return json.dumps(res, indent=2), False
            if action == "merge":
                keep = str(arguments.get("keep") or "").strip()
                drop = str(arguments.get("drop") or "").strip()
                source = str(arguments.get("source") or "").strip()
                if not keep or not drop or not source:
                    return "error: 'keep', 'drop', and 'source' are all required for merge", True
                res = people_mod.merge_people(brain_dir, keep, drop, source=source, actor="mcp")
                return json.dumps(res, indent=2), False
            return "error: 'action' must be one of dnc_add, forget, merge", True
        except people_mod.PeopleError as e:
            return f"people error: {e}", True

    if name == "khudi_doctor":
        prof_arg = str(arguments.get("profile") or "").strip() or None
        prev_no_upd = os.environ.get("KHUDI_NO_UPDATE_CHECK")
        os.environ["KHUDI_NO_UPDATE_CHECK"] = "1"
        try:
            if prof_arg:
                rc, lines = doctor_mod.run_doctor(profile=prof_arg, dir_override=None)
            else:
                rc, lines = doctor_mod.run_doctor(profile=profile_name, dir_override=str(brain_dir))
        finally:
            if prev_no_upd is None:
                os.environ.pop("KHUDI_NO_UPDATE_CHECK", None)
            else:
                os.environ["KHUDI_NO_UPDATE_CHECK"] = prev_no_upd
        header = f"khudi_doctor (exit_code={rc}, offline=True)"
        return header + "\n" + "\n".join(lines), False

    if name == "khudi_layers":
        prof_arg = str(arguments.get("profile") or "").strip() or None
        if prof_arg:
            prof_name, bdir, _, pcfg = resolve_paths(prof_arg, None)
        else:
            prof_name = profile_name
            bdir, pcfg = brain_dir, prof_cfg
        disabled = list(pcfg.get("disabled_skills") or ())
        user_skills_dir = bdir / "skills"
        custom_skills = sorted(p.parent.name for p in user_skills_dir.glob("*/SKILL.md")) if user_skills_dir.is_dir() else []
        active_skills = collect_skills(bdir, disabled)
        layers = list_installed_layers()
        lines = [
            f"khudi_layers (profile '{prof_name}')",
            f"- installed layers: {len(layers)}",
            f"- active skills: {len(active_skills)} (private brain/skills/: {len(custom_skills)}, disabled: {len(disabled)})",
            f"- active skill names: {', '.join(k for k, _ in active_skills)}",
        ]
        if disabled:
            lines.append(f"- disabled skills: {', '.join(disabled)}")
        for l in layers:
            ui_status = f"/layers/{l['slug']}/" if l.get("ui_dir") else "none"
            miss = (l.get("deps") or {}).get("missing") or []
            miss_txt = "; ".join(f"{m['bin']} -> {m['hint']}" for m in miss) if miss else "all satisfied"
            lines.append(
                f"- layer '{l['slug']}' ({l.get('name')} v{l.get('version')}, {l.get('kind', 'git')}): "
                f"skills=[{', '.join(l.get('skills') or ())}] | hub_ui={ui_status} | deps={miss_txt}"
            )
        return "\n".join(lines), False

    return f"unknown tool: {name}. Call tools/list to see the tools that are on.", True


def _handle_resource_read(
    uri: str,
    *,
    brain_dir: Path,
    prof_cfg: dict,
    profile_name: str,
) -> dict[str, Any] | None:
    if uri == "khudi://status":
        payload = _build_status_payload(prof_name=profile_name, brain_dir=brain_dir, prof_cfg=prof_cfg)
        return {
            "contents": [
                {
                    "uri": uri,
                    "mimeType": "application/json",
                    "text": json.dumps(payload, indent=2),
                }
            ]
        }
    if uri in _RESOURCE_BRAIN_MAP:
        fname = _RESOURCE_BRAIN_MAP[uri]
        fpath = brain_dir / fname
        if fpath.is_file():
            text = fpath.read_text(encoding="utf-8", errors="replace")
        else:
            text = (
                f"# {fname} (not initialised yet)\n\n"
                f"No Khudi brain file exists at `{fpath}` yet. Call `khudi_init` to initialise your sovereign brain.\n"
            )
        return {
            "contents": [
                {
                    "uri": uri,
                    "mimeType": "text/markdown",
                    "text": text,
                }
            ]
        }
    return None


def _handle_prompt_get(name: str, arguments: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None]:
    if name == "khudi_onboarding":
        return (
            {
                "description": PROMPTS[0]["description"],
                "messages": [
                    {
                        "role": "user",
                        "content": {
                            "type": "text",
                            "text": (
                                "Set up Khudi with me:\n"
                                "1. Call `khudi_status`. If there is no brain yet, ask which optional layers I want "
                                "(memory alone is fine), then call `khudi_init`.\n"
                                "2. Ask me three short questions: how I like answers to sound, what is draining my week, "
                                "and what is strictly off limits. Log each answer with `khudi_append`.\n"
                                "3. Ask before you look at any past chats. Only import them if I say yes."
                            ),
                        },
                    }
                ],
            },
            None,
        )
    if name == "khudi_morning_brief":
        return (
            {
                "description": PROMPTS[1]["description"],
                "messages": [
                    {
                        "role": "user",
                        "content": {
                            "type": "text",
                            "text": (
                                "Build my grounded Morning Brief using Khudi tools:\n"
                                "1. Call `khudi_hydrate` with query `'morning brief priorities'`.\n"
                                "2. Call `khudi_open_loops` with `action='list'` and `khudi_brain_read` on `week-ahead.md`.\n"
                                "3. Call `khudi_dream` with `action='status'` and `khudi_people_query` with `action='summary'`.\n"
                                "4. Synthesise today's top priorities, due open loops, schedule pivots, and any pending nudges concisely."
                            ),
                        },
                    }
                ],
            },
            None,
        )
    if name == "khudi_dreaming_pass":
        return (
            {
                "description": PROMPTS[2]["description"],
                "messages": [
                    {
                        "role": "user",
                        "content": {
                            "type": "text",
                            "text": (
                                "Run a separate, autonomous self-reflective Dreaming pass:\n"
                                "1. Call `khudi_dream` with `action='status'` to inspect the last cutoff and new entries.\n"
                                "2. Read `log.md`, `WISDOM.md`, `playbooks.md`, `index.md`, and `dreams.md` via `khudi_brain_read`.\n"
                                "3. Find the patterns, supersede stale entries with `khudi_supersede`, and run `khudi_lint`. Show me any change "
                                "to my principles and ask \"Is this you?\" before you make it.\n"
                                "4. Record completion with `khudi_dream(action='mark_done', summary=...)` or record any blocker "
                                "with `khudi_dream(action='handback', reason=...)` without advancing cutoffs."
                            ),
                        },
                    }
                ],
            },
            None,
        )
    if name == "khudi_people_pre_room":
        target = str(arguments.get("target") or "").strip()
        if not target:
            return None, "Missing required prompt argument: target"
        return (
            {
                "description": PROMPTS[3]["description"],
                "messages": [
                    {
                        "role": "user",
                        "content": {
                            "type": "text",
                            "text": (
                                f"Prepare a 60-second source-cited pre-room brief for '{target}':\n"
                                f"1. Call `khudi_people_query` with `action='brief'` and `target='{target}'`.\n"
                                f"2. Call `khudi_people_query` with `action='intro'` and `target='{target}'`.\n"
                                "3. Call `khudi_hydrate` for any related wisdoms or rules.\n"
                                "4. Present: who they are (with sources), warmth and last touch, best warm intro bridge, "
                                "and 2 crisp conversation openers."
                            ),
                        },
                    }
                ],
            },
            None,
        )
    return None, f"Unknown prompt: {name}"


def handle_request(
    req: dict[str, Any],
    *,
    brain_dir: Path,
    db_path: Path,
    prof_cfg: dict,
    profile_name: str = "default",
) -> dict[str, Any] | None:
    """Process one JSON-RPC 2.0 request and return a response dict (or None for notifications)."""
    if not isinstance(req, dict):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request: expected JSON object"}}

    method = req.get("method", "")
    req_id = req.get("id")

    if method == "notifications/initialized" or req_id is None:
        return None

    if method == "initialize":
        params = req.get("params") if isinstance(req.get("params"), dict) else {}
        client_ver = str(params.get("protocolVersion") or "").strip()
        proto = client_ver if client_ver in SUPPORTED_PROTOCOL_VERSIONS else "2024-11-05"
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": proto,
                "serverInfo": {"name": "khudi", "version": __version__},
                "capabilities": {
                    "tools": {},
                    "resources": {},
                    "prompts": {},
                },
                "instructions": SERVER_INSTRUCTIONS,
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": _offered(TOOLS)}}

    if method == "tools/call":
        params = req.get("params")
        if not isinstance(params, dict):
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": "error: tools/call params must be a JSON object with 'name' and 'arguments'."}],
                    "isError": True,
                },
            }
        name = str(params.get("name") or "").strip()
        raw_args = params.get("arguments")
        if raw_args is None:
            args: dict[str, Any] = {}
        elif isinstance(raw_args, dict):
            args = raw_args
        else:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": (
                                f"error: invalid arguments for {name or 'tool'} — expected a JSON object, "
                                f"got {type(raw_args).__name__}. Recovery: inspect tools/list inputSchema and retry."
                            ),
                        }
                    ],
                    "isError": True,
                },
            }
        try:
            text, is_err = handle_tool_call(
                name,
                args,
                brain_dir=brain_dir,
                db_path=db_path,
                prof_cfg=prof_cfg,
                profile_name=profile_name,
            )
        except Exception as exc:
            text = (
                f"error in {name}: {exc}\n"
                "Recovery: verify arguments against tools/list inputSchema or call khudi_status to inspect brain state."
            )
            is_err = True
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "content": [{"type": "text", "text": text}],
                "isError": is_err,
            },
        }

    if method == "resources/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"resources": RESOURCES}}

    if method == "resources/read":
        params = req.get("params") if isinstance(req.get("params"), dict) else {}
        uri = str(params.get("uri") or "").strip()
        res = _handle_resource_read(uri, brain_dir=brain_dir, prof_cfg=prof_cfg, profile_name=profile_name)
        if res is None:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": f"Unknown resource URI: {uri}"}}
        return {"jsonrpc": "2.0", "id": req_id, "result": res}

    if method == "prompts/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"prompts": _offered(PROMPTS)}}

    if method == "prompts/get":
        params = req.get("params") if isinstance(req.get("params"), dict) else {}
        pname = str(params.get("name") or "").strip()
        pargs = params.get("arguments")
        if pargs is None:
            pargs = {}
        elif not isinstance(pargs, dict):
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": "Invalid prompt arguments: expected JSON object"},
            }
        res, err_msg = _handle_prompt_get(pname, pargs)
        if err_msg is not None or res is None:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": err_msg or f"Unknown prompt: {pname}"}}
        return {"jsonrpc": "2.0", "id": req_id, "result": res}

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def serve_stdio(profile: str | None = None, dir_override: str | None = None) -> int:
    """Run blocking stdio JSON-RPC MCP server loop."""
    prof_name, brain_dir, db_path, prof_cfg = resolve_paths(profile, dir_override)
    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as e:
            resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {e}"}}
        else:
            resp = handle_request(
                req,
                brain_dir=brain_dir,
                db_path=db_path,
                prof_cfg=prof_cfg,
                profile_name=prof_name,
            )
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
    return 0
