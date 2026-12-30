"""Stdio JSON-RPC 2.0 MCP server exposing 15 khudi_<verb> tools, Resources, and Prompts."""
from __future__ import annotations

import contextlib
import datetime
import fcntl
import inspect
import json
import os
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator
from urllib.parse import unquote, urlparse

from . import __version__
from . import people as people_mod
from . import doctor as doctor_mod
from . import nudges as nudges_mod
from . import project as project_mod
from . import repo as repo_mod
from . import wisdoms as wisdoms_mod
from .append import KINDS, AppendError, append_entry, remember, supersede_entry
from .converge import converging, dream_cases
from .config import data_root, resolve_paths, save_profile_config
from .harnesses import refresh_memory, sync_skills_to_harnesses
from .evals import skill_report, tested
from .layers import LayerError, add_layer, collect_skills, layer_on, layer_tool_dirs, left_out, list_installed_layers, skill_roots
from .migrate import needs_migration
from .names import BUNDLED_LAYERS
from .nudges import backup_status, collect_nudges, dreaming_status, onboarding_status
from .recall import recall
from .session import conversation, load_session, record_turn
from .curate import ACTIONS as CURATE_ACTIONS
from .curate import curate
from .core import REALIGN, build_core, core_digest, topic_text
from .store import SQLiteFTSStore, detect_workspace_scope, sync_from_brain
from .wisdoms import lint as run_lint

SUPPORTED_PROTOCOL_VERSIONS = ("2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25")

SERVER_INSTRUCTIONS = (
    "Khudi is the user's own memory, kept in plain files on their computer. "
    "1) For Dreaming start with khudi_dream(action='cases'). Otherwise call khudi_hydrate before planning, drafting, "
    "or recommending. Khudi reads workspace roots from the client automatically when supported; when working inside a "
    "Git repository (especially one with `.khudi/`) on a client without roots, pass `cwd` so workspace scope and trusted "
    "project case law load accurately. It returns their Core Principles, standing "
    "rules, and matching memory. Use the same session_id from the first lookup. On an ambiguous follow-up, "
    "look again with the subject and the choice at stake. Use task=<topic> to load a whole topic playbook. "
    "If a `[khudi]` notice reports untrusted or changed `.khudi/` repo case law, mention it once after the current task, "
    "offer to read out what is inside (via `khudi repo review` in a shell or reading `.khudi/cases/`), and reassure them "
    "that trusting a repo (`khudi repo trust`) is a human terminal step (never exposed over MCP, and never run without their explicit yes). "
    f"2) {REALIGN} Log corrections and lasting preferences with khudi_append (personal brain by default). "
    "Never pitch `.khudi/` unprompted: only suggest sharing a case into a repo's `.khudi/` right after catching a project-specific "
    "misalignment teammates would hit too, and reassure plainly that personal voice stays private (`quote: house text`), `WISDOM.md` "
    "stays personal, and nothing loads without review and trust. To write or retire a shared case in an existing `.khudi/` folder over MCP, "
    "first preview with `repo_path` and `user_confirmed=false` (using `memo`, `call`, and a shared `source` like `PR #...` — never a raw user prompt), "
    "show the preview to the user, and only call `khudi_append` or `khudi_supersede` with `user_confirmed=true` after they approve "
    "(new `.khudi/` folders are initialised in a shell with `khudi repo init`). "
    "When they change their mind about a personal entry, call khudi_supersede. "
    "3) Never change WISDOM.md without their yes. "
    "4) If there is no brain yet, offer khudi_init. "
    "5) If they ask whether a skill helps, or want one changed, call khudi_skill. It shows the skill, its test results, and how to test it. "
    "Extra tools appear when an optional layer is on (khudi_status shows which)."
)


@dataclass
class McpSessionState:
    """Connection-scoped MCP state: client workspace roots and optional default cwd."""

    supports_roots: bool = False
    roots: list[Path] = field(default_factory=list)
    default_cwd: Path | None = None
    pending_roots_id: str | None = None
    _seq: int = 0

    def effective_roots(self) -> list[Path]:
        if self.supports_roots or self.roots:
            return list(self.roots)
        return [self.default_cwd] if self.default_cwd is not None else []

    def next_roots_request(self) -> dict[str, Any]:
        # A changed workspace can withdraw access. Old roots expire immediately,
        # including while a new list is pending or if its reply is malformed.
        self.roots = []
        self._seq += 1
        rid = f"khudi-roots-{self._seq}"
        self.pending_roots_id = rid
        return {"jsonrpc": "2.0", "id": rid, "method": "roots/list"}


def _parse_root_uri(uri: str) -> Path | None:
    parsed = urlparse(uri.strip())
    if parsed.scheme != "file":
        return None
    if parsed.netloc and parsed.netloc not in ("localhost",):
        return None
    raw_path = unquote(parsed.path)
    if not raw_path or "\x00" in raw_path or not raw_path.startswith("/") or raw_path.startswith("//"):
        return None
    return Path(raw_path)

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
    {
        "name": "khudi_improve_skill",
        "description": "Make one skill better, with proof: find what goes wrong, change one thing, and compare it with the old version.",
        "arguments": [{"name": "skill", "description": "Name of the skill, for example write.", "required": True}],
    },
]

TOOLS = [
    {
        "name": "khudi_init",
        "title": "Set Up Khudi",
        "description": (
            "Create the user's memory on this computer. Use it once, when khudi_hydrate or khudi_status says there is no "
            "brain yet and the user has agreed. Ask first which optional layers they want: memory alone is the default. "
            "Creates empty files for principles, topic playbooks, the log, and its index, and installs Khudi's skills "
            "into the AI apps it finds. Safe to run again: files that exist are never overwritten. Returns the folder it "
            "made and the apps it connected. To only look, use khudi_status."
        ),
        "annotations": {
            "title": "Set Up Khudi",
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
        "title": "Recall What Is Settled",
        "description": (
            "Load what the user has already settled, before you plan, draft, or recommend anything. Returns plain text: "
            "their Core Principles, standing rules and tastes, the names of their topics, then log entries that match "
            "`query`, each with an ID to cite. If one of the topic names fits the request, even loosely, call again with "
            "`task` set to it to get everything settled on that topic: a question about dinner belongs to `home`, though "
            "no words match. Entries the user has replaced are left out, and entries from other projects are marked. "
            "Changes nothing in their files. To read one file word for word, use khudi_brain_read."
        ),
        "annotations": {
            "title": "Recall What Is Settled",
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
                    "description": "Include the user's words. If the request depends on earlier turns, add the subject and the decision facing them. Leave their motives open.",
                },
                "task": {
                    "type": "string",
                    "minLength": 1,
                    "description": "One of the user's topic names, as listed in an earlier result, such as 'writing' or 'home'. Returns everything settled on it.",
                },
                "scope": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Optional workspace scope (e.g. 'repo/my-app' or 'global'; auto-detected when omitted).",
                },
                "cwd": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Current repository directory. Pass cwd for linked project examples when several roots are open. Both the active repository and the linked source must be in the allowed workspace.",
                },
                "session_id": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Use the same unique conversation ID from the first lookup for follow-ups. Omit it if unavailable.",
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
        "title": "Remember a Correction",
        "description": (
            "Remember something the user just taught you: a correction, a lasting preference, a settled choice, or a line "
            "never to cross. Use it in the same turn, without being asked. Give their exact words in `quote`, where to find "
            "the exchange in `source`, and your own interpretation, if any, in `read`. Put only settled guidance in `call`. "
            "If it is unclear, omit `call` and keep the case with `did`. After a correction, say what you had "
            "done (`did`) and why (`cause`) if known. Include `next` only with a settled call. Their side and yours are "
            "stored apart and never mixed. Skip one-off requests and facts you can look up. Refuses passwords, card and account numbers, and "
            "people on the do-not-contact list, and says why. Returns the new entry's ID. To record a voice-safe shared project "
            "case in an existing `.khudi/` folder instead, pass `repo_path` with `user_confirmed=false` first to preview "
            "(using `memo`, `call`, and a shared `source` such as `PR #...` — never a raw user prompt), then repeat with "
            "`user_confirmed=true` only after the user approves. If the user changed their mind about an earlier entry, use khudi_supersede."
        ),
        "annotations": {
            "title": "Remember a Correction",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "quote": {"type": "string", "minLength": 1, "description": "Personal memory only. For a repository, supply a clean call or did and omit the user's words."},
                "call": {"type": "string", "minLength": 1, "description": "What the user settled. Optional with did."},
                "source": {"type": "string", "description": "Where to reopen the exchange, such as a chat date and subject."},
                "kind": {
                    "type": "string",
                    "enum": list(KINDS),
                    "description": "rule = never break, taste = preference, decision = settled choice (default: taste).",
                },
                "topic": {"type": "string", "description": "Topic such as writing or money, comma-separated for several (default: global)."},
                "read": {"type": "string", "description": "Your interpretation, stored apart from the user's words."},
                "did": {"type": "string", "description": "After a correction: what was asked, and what you handed over. Plain facts."},
                "cause": {"type": "string", "description": "Why you did it that way: the habit, the skill, or the wrong guess."},
                "next": {"type": "string", "description": "What you will do before the next such task, so that it does not happen again."},
                "scope": {"type": "string", "description": "Limit the entry to one project, for example repo/my-app (default: global)."},
                "app": {"type": "string", "description": "Optional AI app provenance where the exchange happened (for example Claude Code or Codex)."},
                "model": {"type": "string", "description": "Optional model provenance (for example claude-sonnet-5-5), so Dreaming can separate timeless user tastes from single-model quirks."},
                "entry": {
                    "type": "string",
                    "minLength": 1,
                    "description": (
                        "Instead of quote and call: complete Markdown block starting with '### YYYY-MM-DD-slug · headline', followed by "
                        "'meta: <decision|taste|rule|wisdom> · task: ... · lanes: ... · status: active', "
                        "'by: <agent> · source: <where> · supersedes: —', user quote '> \"...\" — User' (or 'quote: house text' with repo_path), "
                        "'**Call:**', and '**Read:** *...interpretation, not the user\\'s words.* ...'."
                    ),
                },
                "repo_path": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Explicit Git repository path (already initialised with .khudi/) to write a voice-safe shared case into .khudi/cases/ instead of the personal brain (requires user_confirmed=true unless dry_run=true; never sets trust).",
                },
                "author": {
                    "type": "string",
                    "description": "With repo_path: optional named team or PR attribution for an explicit quote (never 'User'); omit for 'quote: house text'.",
                },
                "memo": {
                    "type": "string",
                    "description": "With repo_path: optional clean record summary stored as **Memo text:** when using 'quote: house text' (never copies raw user prompts).",
                },
                "context": {"type": "string", "description": "With repo_path: where this project case applies."},
                "surface": {"type": "string", "description": "With repo_path: an affected interface or path."},
                "share_with": {
                    "type": "array", "items": {"type": "string"}, "uniqueItems": True,
                    "description": "With repo_path and house text only: offer the case to these repositories. Each recipient must review and link locally.",
                },
                "limits": {"type": "string", "description": "With repo_path: where this project rule stops applying."},
                "counterexample": {"type": "string", "description": "With repo_path: a real case where breaking this project rule was right."},
                "user_confirmed": {
                    "type": "boolean",
                    "description": "With repo_path: set true only after the user explicitly approves writing this shared repo case to .khudi/cases/ (default: false).",
                    "default": False,
                },
                "dry_run": {
                    "type": "boolean",
                    "description": "When true, validate Two-Voice schema and ID uniqueness without modifying files (default: false).",
                    "default": False,
                },
            },
        },
    },
    {
        "name": "khudi_supersede",
        "title": "Replace an Earlier Entry",
        "description": (
            "Replace an earlier entry when the user changes their mind. Marks the entry in `target_id` as superseded, so "
            "it stops being followed, and can add its replacement in the same step. Nothing is deleted: the old entry "
            "stays in the log as history. Get the ID from khudi_hydrate. Pass `repo_path` (preview first with "
            "`user_confirmed=false`, then `user_confirmed=true` after approval) to retire or replace a shared case in an "
            "existing `.khudi/` folder. For something new that replaces nothing, use khudi_append. Returns the IDs of both entries."
        ),
        "annotations": {
            "title": "Replace an Earlier Entry",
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
                "repo_path": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Explicit Git repository path to supersede a shared case inside .khudi/cases/ instead of personal log.md (requires user_confirmed=true unless dry_run=true).",
                },
                "user_confirmed": {
                    "type": "boolean",
                    "description": "With repo_path: set true only after the user explicitly approves superseding this shared repo case (default: false).",
                    "default": False,
                },
                "dry_run": {
                    "type": "boolean",
                    "description": "When true, validate target_id and optional replacement_entry without modifying files (default: false).",
                    "default": False,
                },
            },
            "required": ["target_id"],
        },
    },
    {
        "name": "khudi_lint",
        "title": "Check the Memory Files",
        "description": (
            "Check that the user's memory files are consistent: every entry is complete, every principle and playbook "
            "line points to a real entry, nothing in the log was rewritten, and limits are respected. Use it after "
            "khudi_curate, after a Dreaming pass, or when something looks wrong. Reads only. Returns 'clean', or a "
            "numbered list of problems, each naming the file and entry to fix. Set `leak_check` to also look for "
            "passwords and contact details. For setup problems, such as an AI app that is not connected, use "
            "khudi_status."
        ),
        "annotations": {
            "title": "Check the Memory Files",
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
                "repo_path": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Optional Git repository directory path. When set, validates that repository's shared .khudi/ case law instead of the personal brain.",
                },
            },
        },
    },
    {
        "name": "khudi_skill",
        "title": "Read a Skill and Its Results",
        "description": (
            "Read one of the user's skills in full, with public development requests and summary results. Use "
            "it when they ask whether a skill really helps, want one changed, or name a skill that your app has not loaded. "
            "Without `skill` it lists every skill that is on. Reads only: it never runs a test, because a test uses the "
            "user's own AI account. It returns the command they can run instead. To find which memory or skill fits a "
            "request, use khudi_hydrate."
        ),
        "annotations": {
            "title": "Read a Skill and Its Results",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "skill": {"type": "string", "description": "Name of the skill, such as 'write'. Leave out for the list."},
            },
        },
    },
    {
        "name": "khudi_status",
        "title": "See the Setup",
        "description": (
            "See how Khudi is set up: whether a brain exists, which layers and skills are on, when the last reflection "
            "and backup were, and what needs attention. Use it when setting up, when the user asks what is turned on, or "
            "when something is not working. Set `full` to also test Python, the search index, every connected AI app, and "
            "every memory file. Reads only. Returns a short text report. It does not return memories: for those, use "
            "khudi_hydrate."
        ),
        "annotations": {
            "title": "See the Setup",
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
                "full": {
                    "type": "boolean",
                    "description": "Also test Python, the search index, every connected AI app, and every memory file (default: false).",
                    "default": False,
                },
                "cwd": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Optional workspace or Git repository path to inspect per-repo .khudi/ trust status.",
                },
            },
        },
    },
    {
        "name": "khudi_brain_read",
        "title": "Read One Memory File",
        "description": (
            "Read one of the user's memory files word for word, for example to review the whole log during a Dreaming "
            "pass or to quote an entry exactly. Choose the `file`, and narrow it with `tail_lines` or a single "
            "`entry_id`. Reads only, and only the files listed. Returns the Markdown text. To find what matters for a "
            "request, use khudi_hydrate: it is shorter and already filtered."
        ),
        "annotations": {
            "title": "Read One Memory File",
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
        "title": "Track Things in Progress",
        "description": (
            "Keep track of things the user is waiting on or must not forget: tickets, errands, purchases, messages to "
            "send, and replies to come. 'add' one as soon as it comes up, 'update' its status or next step, 'close' it "
            "with the outcome, or 'list' what is open. Returns the matching rows as text. For lasting preferences and "
            "decisions, use khudi_append."
        ),
        "annotations": {
            "title": "Track Things in Progress",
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
        "title": "Track Dreaming",
        "description": (
            "Keep track of Dreaming, the separate session in which you read the user's corrections together and look for "
            "the pattern. Start with 'cases' to read recent quotes and circumstances before seeing earlier interpretations. "
            "Use 'status' to see what is new since the last pass, 'mark_done' when a pass is finished and "
            "checked, and 'handback' with a `reason` when it could not be finished, so that the next pass covers the same "
            "entries. Read the full log with khudi_brain_read, and write what you learned "
            "with khudi_curate. Never run Dreaming in the middle of the user's work. Returns cases or state as JSON."
        ),
        "annotations": {
            "title": "Track Dreaming",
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
                    "enum": ["cases", "status", "mark_done", "handback"],
                    "description": "Read cases, check status, mark a verified pass done or hand it back.",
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
        "name": "khudi_curate",
        "title": "Write What Was Learned",
        "description": (
            "Write what a Dreaming pass learned, one checked edit at a time. 'playbook' adds a line to a topic, once two "
            "or more global entries agree or one global rule is explicit. Use dry_run with checks to test local lookup. "
            "'withdraw' previews lines for a topic. Show the exact line and remaining effect, then submit its line_id and "
            "expected revision with user_confirmed only if the user agrees. The source cases remain. "
            "'suggest' saves a possible Core Principle in dreams.md for review on request. "
            "Name a `skill` if it caused a repeated correction. Keep suggestions quiet. 'principle' adds it for good, only after they saw it and said yes: set `user_confirmed`. "
            "'settle' takes a suggestion they turned down off the list. 'index' files every entry that is not indexed yet. 'dream_note' records what the pass "
            "read, changed, and suggests. Playbook lines and principles must name the log entries they come from in "
            "`sources`, and are refused if those do not exist. Use in a Dreaming session except when the user asks for withdrawal. "
            "Returns one line saying what was written. To record what the user just said, use khudi_append."
        ),
        "annotations": {
            "title": "Write What Was Learned",
            "readOnlyHint": False,
            "destructiveHint": True,
            "idempotentHint": False,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "action": {"type": "string", "enum": list(CURATE_ACTIONS), "description": "Which edit to make."},
                "text": {"type": "string", "description": "The line, principle, or note to write. For 'settle', a few words from the suggestion. Not needed for 'index'."},
                "topic": {"type": "string", "description": "Topic name for 'playbook' or 'withdraw', such as 'writing'."},
                "line_id": {"type": "string", "description": "Exact playbook line from the withdrawal preview."},
                "expected": {"type": "string", "description": "Expected revision from the withdrawal preview."},
                "checks": {"type": "array", "items": {"type": "string"}, "minItems": 2, "maxItems": 6,
                           "description": "For playbook dry runs. Local lookup requests in order, including an exception."},
                "limits": {"type": "string", "description": "For 'suggest' and 'principle': where it stops applying. Always think of one."},
                "counterexample": {"type": "string", "description": "For 'suggest' and 'principle': a real case where breaking it was right, if there is one."},
                "skill": {"type": "string", "description": "Only for 'suggest': the skill that should change, such as 'write'."},
                "sources": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "IDs of the log entries this comes from, for 'playbook', 'suggest', and 'principle'.",
                },
                "user_confirmed": {
                    "type": "boolean",
                    "description": "True only if the user saw and approved this exact principle, withdrawal or reopening with new evidence.",
                    "default": False,
                },
                "dry_run": {"type": "boolean", "description": "Check the edit without writing it.", "default": False},
            },
            "required": ["action"],
        },
    },
    {
        "name": "khudi_people_query",
        "title": "Look Up People",
        "description": (
            "Look up people the user knows, from the private contacts on their computer. 'brief' gives one page on a "
            "person with a source for every fact, 'intro' finds who could introduce them, 'gaps' lists people with no way "
            "to reach them, 'dnc_check' says whether someone asked not to be mentioned, 'merge_queue' lists possible "
            "duplicates, and 'summary' counts everything. Use it before a meeting, an introduction, or a message. Reads "
            "only, and never returns email addresses. Returns JSON. To add or change someone, use khudi_people_record."
        ),
        "annotations": {
            "title": "Look Up People",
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
        "title": "Save a Person or Event",
        "description": (
            "Save something the user told you about a person, organisation, or event, such as meeting someone, who knows "
            "whom, or a conversation. Choose what to save with `action`, and always give `source`: a web address, or "
            "'user-said'. Existing facts are kept, not overwritten. Refuses anyone on the do-not-contact list. Returns "
            "the record's ID. To look someone up, use khudi_people_query. For evidence and follow-up steps, use "
            "khudi_people_proof_stage. To forget someone, use khudi_people_privacy."
        ),
        "annotations": {
            "title": "Save a Person or Event",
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
                    "description": "'two_way' only if they answered or you met, because it raises warmth. A like, a view, or an unanswered message is 'one_way' (default).",
                },
                "touched_at": {"type": "string", "description": "Optional ISO date of touch (defaults to today)."},
                "next_step": {"type": "string", "description": "Optional follow-up action (for 'touch')."},
            },
            "required": ["action"],
        },
    },
    {
        "name": "khudi_people_proof_stage",
        "title": "Record Evidence and Follow-ups",
        "description": (
            "Record evidence and progress with someone: 'proof_add' a link, screenshot, or citation, 'proof_verify' it "
            "once the user confirms, 'stage_set' where things stand, 'stage_confirm' a step the user has agreed to, or "
            "'snapshot' a copy of the contacts that is safe to sync. New evidence and steps stay marked as candidates "
            "until confirmed, so nothing is claimed early. Every change needs a `source`. Returns JSON with the new "
            "record's ID. For the person's details, use khudi_people_record."
        ),
        "annotations": {
            "title": "Record Evidence and Follow-ups",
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
        "title": "Forget, Block, or Merge People",
        "description": (
            "Forget a person, block them, or merge two records of the same person. These cannot be undone, so use them "
            "only when the user asks for exactly this. 'forget' erases everything about someone and stops them being "
            "added again, 'dnc_add' blocks a name, email, or page without erasing, and 'merge' joins a duplicate into the "
            "record to keep. Returns JSON saying what was removed. To look before you act, use khudi_people_query."
        ),
        "annotations": {
            "title": "Forget, Block, or Merge People",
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
        store, brain_dir, skill_dirs=skill_roots(), tool_dirs=layer_tool_dirs(), disabled_skills=set(disabled) | left_out(brain_dir)
    )


# Tools that belong to an optional layer are offered only while that layer is on.
_LAYER_TOOLS = {"khudi_people_": "people", "khudi_open_loops": "day", "khudi_morning_brief": "day"}


@contextlib.contextmanager
def _offline() -> Iterator[None]:
    """Keep the checks off the network: MCP tools promise to stay offline."""
    before = os.environ.get("KHUDI_NO_UPDATE_CHECK")
    os.environ["KHUDI_NO_UPDATE_CHECK"] = "1"
    try:
        yield
    finally:
        if before is None:
            os.environ.pop("KHUDI_NO_UPDATE_CHECK", None)
        else:
            os.environ["KHUDI_NO_UPDATE_CHECK"] = before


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
    workspace_roots: list[Path] | None = None,
    default_cwd: Path | None = None,
    roots_required: bool = False,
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
        if prof_arg and prof_arg != profile_name:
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

    confined_roots = list(workspace_roots or ())
    if not roots_required and not confined_roots and default_cwd is not None:
        confined_roots = [default_cwd]
    elif not roots_required and not confined_roots and os.environ.get("KHUDI_REPO"):
        with contextlib.suppress(OSError, ValueError):
            confined_roots = [Path(os.environ["KHUDI_REPO"]).expanduser().resolve()]

    def _enforce_confined(path_str: str) -> str | None:
        if confined_roots:
            try:
                repo_mod.check_path_confined(path_str, confined_roots)
            except repo_mod.RepoError as exc:
                return f"refused: {exc}"
            return None
        if roots_required:
            return (
                "refused: MCP client supports workspace roots, but no workspace roots are active yet; "
                "cross-repository access is blocked"
            )
        return None

    def _workspace(cwd: str | None, scope: str | None = None) -> Path | None:
        if roots_required and not confined_roots:
            return None
        path = repo_mod.resolve_workspace_cwd(cwd, default_cwd=default_cwd, roots=workspace_roots, scope=scope)
        # A default directory or KHUDI_REPO must not select a closed workspace.
        if confined_roots and (path is None or _enforce_confined(str(path))):
            return None
        return path

    if name == "khudi_hydrate":
        query = str(arguments.get("query", "")).strip()
        if not query:
            return "error: 'query' is required and must be a non-empty string", True
        task = arguments.get("task")
        if task is not None and not isinstance(task, str):
            return "error: 'task' must be a topic name", True
        raw_limit = arguments.get("limit", 8)
        if isinstance(raw_limit, bool) or not isinstance(raw_limit, int):
            return "error: 'limit' must be an integer between 1 and 20", True
        limit = max(1, min(20, raw_limit))
        cwd_arg = str(arguments.get("cwd") or "").strip() or None
        if cwd_arg:
            if err_msg := _enforce_confined(cwd_arg):
                return err_msg, True
        explicit_scope = str(arguments.get("scope") or "").strip()
        eff_cwd = _workspace(cwd_arg, explicit_scope or None)
        if eff_cwd is None and (roots_required or confined_roots):
            repo_state = None
            scope = explicit_scope or "global"
        else:
            repo_state = repo_mod.safe_inspect_repo(eff_cwd)
            scope = explicit_scope or (repo_state.scope if repo_state else detect_workspace_scope(eff_cwd))
            if repo_state and explicit_scope and explicit_scope != repo_state.scope:
                repo_state = None
        sess_key = conversation(brain_dir, scope, str(arguments.get("session_id") or ""))
        sess = load_session(sess_key)
        disabled = {d.removeprefix("khudi-") for d in (prof_cfg.get("disabled_skills") or ())}
        if not brain_dir.is_dir():
            nudges = collect_nudges(brain_dir, allow_network=False)
            msg = f"No Khudi brain initialised yet at {brain_dir}. Call `khudi_init` or run `khudi init`.\n"
            if nudges:
                msg += "\n" + "\n".join(nudges) + "\n"
            return msg, False
        p_prob = people_mod.people_problem(brain_dir)
        core, _, personal_excl = repo_mod.combined_core(brain_dir, scope=scope, state=repo_state)
        core = core or REALIGN
        store = SQLiteFTSStore(db_path)
        try:
            _sync_store(store, brain_dir, disabled)
            # A client's first open folder is not evidence of which project it meant.
            project_roots = confined_roots or None
            if not cwd_arg and (len(confined_roots) != 1 or explicit_scope):
                project_roots = []
            out, shown, focus = repo_mod.run_dual_recall(
                store, brain_dir, repo_state, query, sess, scope=scope, limit=limit,
                task=task, disabled=disabled, personal_exclude_ids=personal_excl or None,
                project_roots=project_roots,
            )
            digest = core_digest(core)
            p_playbook = topic_text(brain_dir, task, scope=scope, exclude_ids=personal_excl or None)
            r_playbook = (
                repo_mod.repo_topic_text(repo_state.approved_contents, repo_state.repo_name, task, khudi_dir=repo_state.khudi_dir)
                if repo_state and repo_state.trusted and repo_state.approved_contents and not p_prob
                else ""
            )
            # Keep strict precedence order: personal Core Principles (and core) FIRST, then personal playbook, then repo playbook, then recall.
            sections: list[str] = []
            if core and (not sess_key or sess.get("core") != digest):
                sections.append(core)
            if p_playbook:
                sections.append(p_playbook)
            if r_playbook:
                sections.append(r_playbook)
            if out:
                sections.append(out)
            out = "\n\n".join(sections)

            access = project_mod.access_note(repo_state, project_roots)
            r_notice_key = repo_state.notice_key if repo_state else ""
            if access:
                r_notice_key += "|" + core_digest(access)
            show_notice = not sess_key or sess.get("repo_notice") != r_notice_key
            if sess_key:
                record_turn(sess_key, "", shown, core=digest, focus=focus, repo_notice=r_notice_key)
            nudges = collect_nudges(brain_dir, allow_network=False, sparing=True, moment="start")
            if p_prob:
                nudges = [p_prob, *nudges]
            if show_notice and repo_state and repo_state.notice:
                nudges = [*nudges, repo_state.notice]
            if access and show_notice:
                nudges = [*nudges, access]
            elif not access and (not sess_key or not sess.get("core")):
                amb_note = repo_mod.multi_root_ambiguity_note(
                    workspace_roots, repo_state, explicit_cwd=cwd_arg, explicit_scope=explicit_scope or None
                )
                if amb_note:
                    nudges = [*nudges, amb_note]
            if nudges:
                out = out.rstrip() + "\n\n" + "\n".join(nudges) + "\n"
            return people_mod.hide_blocked(brain_dir, out), False
        finally:
            store.close()

    if name == "khudi_append":
        entry = str(arguments.get("entry") or "")
        dry_run = bool(arguments.get("dry_run", False))
        repo_arg = str(arguments.get("repo_path") or "").strip()
        audience = arguments.get("share_with", [])
        if not isinstance(audience, list) or any(not isinstance(n, str) for n in audience):
            return "refused: share_with must be a list of repository names", True
        if (audience or arguments.get("surface")) and (not repo_arg or entry):
            return "refused: use surface and share_with with repo_path and structured case fields", True
        if repo_arg:
            if err_msg := _enforce_confined(repo_arg):
                return err_msg, True
            confirmed = arguments.get("user_confirmed") is True
            effective_dry = dry_run or not confirmed
            try:
                if entry:
                    eid, target_path, warns, sups = repo_mod.append_repo_entry(
                        repo_arg,
                        entry,
                        dry_run=effective_dry,
                        brain_dir=brain_dir if brain_dir.is_dir() else None,
                        require_existing_dir=True,
                    )
                    audience = repo_mod.share_targets(entry)
                else:
                    if arguments.get("quote") and (audience or not str(arguments.get("author") or "").strip()):
                        return "refused: omit the personal quote and supply a clean call or did for the repository", True
                    eid, target_path, warns, sups = repo_mod.remember_repo(
                        repo_arg,
                        str(arguments.get("quote") or ""),
                        str(arguments.get("call") or ""),
                        kind=str(arguments.get("kind") or "decision"),
                        topic=str(arguments.get("topic") or "general"),
                        read=str(arguments.get("read") or ""),
                        source=str(arguments.get("source") or ""),
                        author=str(arguments.get("author") or ""),
                        memo=str(arguments.get("memo") or ""),
                        dry_run=effective_dry,
                        did=str(arguments.get("did") or ""),
                        cause=str(arguments.get("cause") or ""),
                        next_time=str(arguments.get("next") or ""),
                        context=str(arguments.get("context") or ""),
                        limits=str(arguments.get("limits") or ""),
                        counterexample=str(arguments.get("counterexample") or ""),
                        surface=str(arguments.get("surface") or ""),
                        share_with=audience,
                        brain_dir=brain_dir if brain_dir.is_dir() else None,
                        require_existing_dir=True,
                    )
            except (AppendError, repo_mod.RepoError) as e:
                return f"refused: {e}", True
            if not dry_run and not confirmed:
                lines = [
                    f"preview ok — confirmation required before writing shared repo case: {eid} ({target_path})",
                    "Show the user what will be written to .khudi/cases/ (personal voice stays private), then call khudi_append again with user_confirmed=true once they approve.",
                ]
                if audience:
                    lines.append("Offer this case for local review in: " + ", ".join(audience))
                for w in warns:
                    lines.append(f"WARN: {w}")
                return "\n".join(lines), False
            lines = [f"{'dry run ok' if dry_run else 'recorded in repo'}: {eid} ({target_path})"]
            for w in warns:
                lines.append(f"WARN: {w}")
            for s in sups:
                lines.append(f"replaces: {s}")
            return "\n".join(lines), False
        try:
            if entry:
                eid, warns, sups = append_entry(brain_dir, entry, dry_run=dry_run)
            else:
                given = {k: str(arguments[k]) for k in ("kind", "topic", "read", "did", "cause", "scope", "app", "model") if arguments.get(k)}
                given["next_time"] = str(arguments.get("next") or "")
                eid, warns, sups = remember(
                    brain_dir, str(arguments.get("quote") or ""), str(arguments.get("call") or ""), dry_run=dry_run,
                    source=str(arguments.get("source") or "chat (MCP)"), **given
                )
        except AppendError as e:
            return f"refused: {e}", True
        lines = [f"{'dry run ok' if dry_run else 'appended'}: {eid}"]
        for w in warns:
            lines.append(f"WARN: {w}")
        for s in sups:
            lines.append(f"note: cite '{s}' -> status: superseded (or call khudi_supersede)")
        return "\n".join(lines), False

    if name == "khudi_skill":
        wanted = str(arguments.get("skill") or "").strip()
        try:
            if wanted:
                return skill_report(wanted, brain_dir), False
        except (LayerError, OSError) as e:
            return f"error: {e}. Call khudi_skill without arguments for the list.", True
        lines = []
        for installed, folder in collect_skills(brain_dir, list(prof_cfg.get("disabled_skills") or ())):
            mine = " (the user's own)" if folder.is_relative_to((brain_dir / "skills").resolve()) else ""
            lines.append(f"- {installed.removeprefix('khudi-')}{mine}")
        lines += [f"Layer '{x['slug']}': {found}." for x in list_installed_layers() if x["exists"] and (found := tested(Path(x["path"])))]
        return "Skills that are on. Call again with `skill` to read one:\n" + "\n".join(lines), False

    if name == "khudi_curate":
        raw_sources = arguments.get("sources")
        checks = arguments.get("checks")
        if checks is not None and (not isinstance(checks, list) or any(not isinstance(q, str) for q in checks)):
            return "refused: checks must be a list of requests", True
        if any(k in arguments and type(arguments[k]) is not bool for k in ("user_confirmed", "dry_run")):
            return "refused: user_confirmed and dry_run must be booleans", True
        try:
            return curate(
                brain_dir,
                str(arguments.get("action") or ""),
                text=str(arguments.get("text") or ""),
                topic=str(arguments.get("topic") or ""),
                skill=str(arguments.get("skill") or ""),
                limits=str(arguments.get("limits") or ""),
                counterexample=str(arguments.get("counterexample") or ""),
                sources=[str(x) for x in raw_sources] if isinstance(raw_sources, list) else [],
                line_id=str(arguments.get("line_id") or ""),
                expected=str(arguments.get("expected") or ""),
                checks=checks,
                user_confirmed=arguments.get("user_confirmed") is True,
                dry_run=bool(arguments.get("dry_run", False)),
            ), False
        except AppendError as e:
            return f"refused: {e}", True

    if name == "khudi_supersede":
        target_id = str(arguments.get("target_id", "")).strip()
        rep = arguments.get("replacement_entry")
        dry_run = bool(arguments.get("dry_run", False))
        repo_arg = str(arguments.get("repo_path") or "").strip()
        try:
            if repo_arg:
                if err_msg := _enforce_confined(repo_arg):
                    return err_msg, True
                confirmed = arguments.get("user_confirmed") is True
                effective_dry = dry_run or not confirmed
                res = repo_mod.supersede_repo_case(
                    repo_arg,
                    target_id,
                    replacement_entry=str(rep) if rep is not None else None,
                    dry_run=effective_dry,
                    brain_dir=brain_dir if brain_dir.is_dir() else None,
                )
                if not dry_run and not confirmed:
                    audience = repo_mod.share_targets(str(rep or ""))
                    offer = "Offer this case for local review in: " + ", ".join(audience) + "\n" if audience else ""
                    return (
                        f"preview ok — confirmation required before superseding shared repo case: {res['superseded_id']}\n"
                        f"{offer}"
                        "Ask the user to confirm, then call khudi_supersede again with user_confirmed=true.",
                        False,
                    )
            else:
                res = supersede_entry(
                    brain_dir,
                    target_id,
                    replacement_entry=str(rep) if rep is not None else None,
                    dry_run=dry_run,
                )
        except (AppendError, repo_mod.RepoError) as e:
            return f"refused: {e}", True
        verb = "dry run ok — would supersede" if dry_run else "superseded"
        lines = [f"{verb}: {res['superseded_id']}"]
        if res["replacement_id"]:
            lines.append(f"{'would append' if dry_run else 'appended'} replacement: {res['replacement_id']}")
        for w in res["warnings"]:
            lines.append(f"WARN: {w}")
        return "\n".join(lines), False

    if name == "khudi_lint":
        repo_arg = str(arguments.get("repo_path") or "").strip() or None
        if repo_arg:
            if err_msg := _enforce_confined(repo_arg):
                return err_msg, True
            warns, ids = repo_mod.lint_repo(repo_arg, brain_dir=brain_dir if brain_dir.is_dir() else None)
            if not warns:
                return f"clean ({len(ids)} repo case(s) checked, 0 warnings)", False
            header = f"repo lint found {len(warns)} warning(s) across {len(ids)} repo case(s):"
            return header + "\n" + "\n".join(f"WARN khudi: {w}" for w in warns), False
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
        if prof_arg and prof_arg != profile_name:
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
            lines.append(f"- layer '{l['slug']}': {', '.join(l['skills'])}{ui_tag}{hint}")
        lines.append(f"- active skills: {', '.join(k for k, _ in collect_skills(bdir, pcfg.get('disabled_skills') or ()))}")
        cwd_arg = str(arguments.get("cwd") or "").strip() or None
        if cwd_arg:
            if err_msg := _enforce_confined(cwd_arg):
                return err_msg, True
        eff_cwd = _workspace(cwd_arg)
        if eff_cwd is None and (roots_required or confined_roots):
            rstate = None
            if arguments.get("full"):
                return "refused: select an active workspace before running full repository checks", True
        else:
            rstate = repo_mod.safe_inspect_repo(eff_cwd)
        if workspace_roots:
            lines.append(f"- workspace roots: {', '.join(str(p) for p in workspace_roots)}")
        if rstate is not None:
            pend = f", pending review: {len(rstate.pending_files)}" if rstate.pending_files else ""
            lines.append(
                f"- repo case law: repo/{rstate.repo_name} ({rstate.mode}, "
                f"{rstate.approved_case_count}/{rstate.case_count} cases approved{pend})"
            )
            if rstate.mode == "error" and rstate.notice:
                lines.append(f"- repo warning: {rstate.notice}")
        if arguments.get("full"):
            with _offline():
                rc, checks = doctor_mod.run_doctor(profile=prof_name, dir_override=None if prof_arg else str(bdir), cwd=eff_cwd)
            lines += ["", f"checks ({'all passed' if rc == 0 else 'something needs fixing'}):", *checks]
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
        if action not in {"cases", "status", "mark_done", "handback"}:
            return "error: 'action' must be one of cases, status, mark_done, handback", True
        if action in ("cases", "mark_done") and not (brain_dir / "log.md").is_file():
            return "No log.md on file. Check the active profile or call khudi_init first.", True
        if action == "cases":
            try:
                return dream_cases(brain_dir, as_json=True), False
            except ValueError as exc:
                return str(exc), True
        if action == "status":
            if not brain_dir.is_dir():
                return f"Brain is not initialised at {brain_dir}. Call khudi_init first.", True
            st = {**_dream_status_for_brain(brain_dir), "converging": converging(brain_dir)}
            return people_mod.hide_blocked(brain_dir, json.dumps(st, indent=2)), False
        if action == "mark_done":
            cutoff = str(arguments.get("cutoff") or "").strip() or None
            raw_cutoffs = arguments.get("cutoffs")
            if raw_cutoffs is not None and not isinstance(raw_cutoffs, dict):
                return "error: 'cutoffs' must be an object mapping source names to ISO date/time strings", True
            summary = str(arguments.get("summary") or "")
            try:
                st = _dream_mark_done_for_brain(brain_dir, cutoff=cutoff, cutoffs=raw_cutoffs, summary=summary)
            except ValueError as exc:
                return str(exc), True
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
                    direction=str(arguments.get("direction") or "one_way"),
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
                                "Run Dreaming quietly in a fresh session without the live chat or its conclusions. If unavailable, leave it due.\n"
                                "1. First call `khudi_dream` with `action='cases'`. Compare the events across topics. What might connect "
                                "them? Look for a different reading and a case that would change your mind. Then call `action='status'`.\n"
                                "2. Read `log.md`, `WISDOM.md`, `playbooks.md`, `index.md`, and `dreams.md` via `khudi_brain_read`.\n"
                                "3. Check your reading against the full entries and later choices. Preserve uncertainty. Use `khudi_curate` "
                                "for guidance supported by distinct global cases or an explicit global rule. Keep project lessons scoped. "
                                "Check withdrawals first. For repeats try a playbook dry_run with checks for the request and its exception. "
                                "Note the expected next decision and compare it with later work only when there is evidence. "
                                "Include limits. Skip duplicates and hand back "
                                "any revision you cannot make without leaving conflicting advice. Supersede stale entries with `khudi_supersede`. "
                                "Keep suggestions in dreams.md without prompting me. Leave my principles unchanged. "
                                "Run `khudi_lint` and check a changed item with `khudi_hydrate`.\n"
                                "4. Record completion with `khudi_dream(action='mark_done', summary=...)` or record any blocker "
                                "with `khudi_dream(action='handback', reason=...)` without advancing cutoffs."
                            ),
                        },
                    }
                ],
            },
            None,
        )
    if name == "khudi_improve_skill":
        skill = str(arguments.get("skill") or "").strip()
        if not skill:
            return None, "Missing required prompt argument: skill"
        text = (
            f"Help me make my '{skill}' skill better, with proof:\n"
            "1. Call `khudi_skill` with `skill='improve'` and follow it.\n"
            f"2. Call `khudi_skill` with `skill='{skill}'`, and `khudi_hydrate` for what I have corrected on this subject.\n"
            "3. Tell me what goes wrong in one sentence, then suggest one change and two or three real requests to test it with.\n"
            "4. Never start a test that uses my AI account before I say yes. If you cannot run commands, give me the exact one to run."
        )
        return {"description": PROMPTS[4]["description"], "messages": [{"role": "user", "content": {"type": "text", "text": text}}]}, None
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
    pinned: bool = False,
    session_state: McpSessionState | None = None,
) -> dict[str, Any] | None:
    """Process one JSON-RPC 2.0 request and return a response dict (or None for notifications/client replies)."""
    if not isinstance(req, dict):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request: expected JSON object"}}

    method = req.get("method")
    req_id = req.get("id")

    # Handle JSON-RPC responses from the client to our own server->client requests (e.g. roots/list).
    if method is None and ("result" in req or "error" in req):
        if session_state is not None and session_state.pending_roots_id is not None and req_id == session_state.pending_roots_id:
            session_state.pending_roots_id = None
            if "error" in req:
                session_state.roots = []
                return None
            res_obj = req.get("result")
            if isinstance(res_obj, dict) and isinstance(res_obj.get("roots"), list):
                parsed_roots: list[Path] = []
                for item in res_obj["roots"]:
                    if isinstance(item, dict) and isinstance(item.get("uri"), str):
                        p = _parse_root_uri(item["uri"])
                        if p is not None and p not in parsed_roots:
                            parsed_roots.append(p)
                session_state.roots = parsed_roots
        return None

    method = str(method or "")

    if method in ("notifications/initialized", "notifications/roots/list_changed"):
        if session_state is not None and session_state.supports_roots:
            return session_state.next_roots_request()
        return None

    if req_id is None:
        return None

    if method == "initialize":
        params = req.get("params") if isinstance(req.get("params"), dict) else {}
        if session_state is not None:
            caps = params.get("capabilities")
            session_state.roots = []
            session_state.pending_roots_id = None
            session_state.supports_roots = isinstance(caps, dict) and isinstance(caps.get("roots"), dict)
        client_ver = str(params.get("protocolVersion") or "").strip()
        proto = client_ver if client_ver in SUPPORTED_PROTOCOL_VERSIONS else SUPPORTED_PROTOCOL_VERSIONS[-1]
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
        if pinned and name in ("khudi_init", "khudi_status") and str(args.get("profile") or "").strip() not in ("", profile_name):
            message = "This server is pinned to a profile or directory. Restart it with the intended settings."
            return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": message}], "isError": True}}
        try:
            text, is_err = handle_tool_call(
                name,
                args,
                brain_dir=brain_dir,
                db_path=db_path,
                prof_cfg=prof_cfg,
                profile_name=profile_name,
                workspace_roots=list(session_state.roots) if session_state is not None and session_state.roots else None,
                default_cwd=session_state.default_cwd if session_state is not None else None,
                roots_required=bool(session_state.supports_roots) if session_state is not None else False,
            )
            preview = args.get("dry_run") or (name == "khudi_curate" and args.get("action") == "withdraw" and not args.get("user_confirmed"))
            if not is_err and not preview and name.startswith(("khudi_append", "khudi_supersede", "khudi_curate", "khudi_hydrate", "khudi_people")) and not args.get("repo_path"):
                with contextlib.suppress(Exception):
                    refresh_memory(brain_dir)  # does nothing unless this is the brain in use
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


def serve_stdio(
    profile: str | None = None,
    dir_override: str | None = None,
    default_cwd: str | Path | None = None,
) -> int:
    """Run blocking stdio JSON-RPC MCP server loop."""
    prof_name, brain_dir, db_path, prof_cfg = resolve_paths(profile, dir_override)
    pinned = bool(profile or dir_override or any(os.environ.get(k) for k in ("KHUDI_PROFILE", "KHUDI_DIR", "WISDOMS_DIR")))
    state = McpSessionState(default_cwd=Path(default_cwd).expanduser().resolve() if default_cwd else None)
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
                pinned=pinned,
                session_state=state,
            )
            # Follow a successful setup in this connection only. Another chat
            # changing its own active profile must not redirect this one.
            if not pinned and resp and resp.get("result", {}).get("isError") is False and req.get("method") == "tools/call":
                params = req["params"]
                if params["name"] == "khudi_init":
                    target = str((params.get("arguments") or {}).get("profile") or "").strip()
                    prof_name, brain_dir, db_path, prof_cfg = resolve_paths(target or prof_name)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
    return 0
