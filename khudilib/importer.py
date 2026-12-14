"""Liberate history from local AI transcripts (Antigravity, Claude Code, Codex, Cursor, etc.), JSON exports, or Markdown."""
from __future__ import annotations

import datetime
import json
import re
from pathlib import Path

from .wisdoms import EMAIL_RE, PAN_RE, PHONE_RE, SECRET_RE

HARNESS_TRANSCRIPT_SPECS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("antigravity", "Antigravity", (".gemini/antigravity/brain/*/.system_generated/logs/transcript.jsonl",)),
    ("claude", "Claude Code", (".claude/projects/*/*.jsonl",)),
    ("codex", "Codex", (".codex/sessions/**/*.jsonl", ".codex/history.jsonl")),
    ("cursor", "Cursor", (".cursor/projects/*/agent-transcripts/*.txt", ".cursor/projects/*/agent-transcripts/*.jsonl")),
    ("rakazo", "Rakazo", (".rakazo/sessions/**/*.jsonl",)),
    ("openclaw", "OpenClaw", (".openclaw/sessions/**/*.jsonl",)),
    ("hermes", "Hermes", (".hermes/sessions/**/*.jsonl",)),
    ("t3", "T3 Code", (".t3/sessions/**/*.jsonl",)),
    ("downloads", "Downloads Export", ("Downloads/*conversations*.json",)),
)


MAX_CUES = 24  # per conversation, newest kept
MAX_TURNS = 40


def _scrub(text: str) -> str:
    """Strip accidental secrets, emails, phone numbers, or PAN-like digit strings during import."""
    t = SECRET_RE.sub("[REDACTED-SECRET]", text)
    t = PAN_RE.sub("[REDACTED-NUMBER]", t)
    t = EMAIL_RE.sub("[redacted-email]", t)
    t = PHONE_RE.sub("[REDACTED-PHONE]", t)
    return t


def _fmt_ts(ts: float | int | str | None) -> str:
    if ts is None or ts == "":
        return "unknown-date"
    if isinstance(ts, (int, float)):
        try:
            return datetime.datetime.fromtimestamp(float(ts), tz=datetime.timezone.utc).strftime("%Y-%m-%d")
        except (ValueError, OSError):
            return "unknown-date"
    s = str(ts)
    m = re.match(r"(\d{4}-\d{2}-\d{2})", s)
    return m.group(1) if m else s[:10]


def _extract_text(content: object) -> str:
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and item.get("type") in (None, "text", "input_text", "output_text"):
                val = item.get("text") or item.get("content") or ""
                if isinstance(val, str):
                    parts.append(val)
        return "\n".join(p.strip() for p in parts if p and p.strip()).strip()
    if isinstance(content, dict):
        if isinstance(content.get("parts"), list):
            return _extract_text(content["parts"])
        if isinstance(content.get("text"), str):
            return content["text"].strip()
        if isinstance(content.get("content"), (str, list)):
            return _extract_text(content["content"])
    return ""


def _parse_chatgpt_conv(conv: dict) -> dict | None:
    """Extract chronological user/assistant turns from ChatGPT mapping tree."""
    mapping = conv.get("mapping")
    if not isinstance(mapping, dict):
        return None
    title = str(conv.get("title") or "Untitled Chat").strip()
    date = _fmt_ts(conv.get("create_time"))

    ordered: list[dict] = []
    cur_id = conv.get("current_node")
    seen: set[str] = set()
    while cur_id and cur_id in mapping and cur_id not in seen:
        seen.add(cur_id)
        node = mapping[cur_id]
        if isinstance(node, dict) and node.get("message"):
            ordered.append(node["message"])
        cur_id = node.get("parent") if isinstance(node, dict) else None
    ordered.reverse()

    if not ordered:
        nodes = [n.get("message") for n in mapping.values() if isinstance(n, dict) and n.get("message")]
        nodes.sort(key=lambda m: m.get("create_time") or 0)
        ordered = nodes

    turns: list[tuple[str, str]] = []
    for msg in ordered:
        role = (msg.get("author") or {}).get("role", "")
        if role not in ("user", "assistant"):
            continue
        text = _extract_text(msg.get("content") or {})
        if text:
            turns.append((role, _scrub(text)))

    if not turns:
        return None
    return {"title": title, "date": date, "source": "ChatGPT", "turns": turns}


def _parse_claude_conv(conv: dict) -> dict | None:
    """Extract turns from Claude conversations.json export."""
    msgs = conv.get("chat_messages")
    if not isinstance(msgs, list):
        return None
    title = str(conv.get("name") or conv.get("title") or "Untitled Chat").strip()
    date = _fmt_ts(conv.get("created_at"))
    turns: list[tuple[str, str]] = []
    for msg in msgs:
        if not isinstance(msg, dict):
            continue
        sender = msg.get("sender", "user")
        role = "user" if sender in ("human", "user") else "assistant"
        text = str(msg.get("text") or "").strip() or _extract_text(msg.get("content"))
        if text:
            turns.append((role, _scrub(text)))
    if not turns:
        return None
    return {"title": title, "date": date, "source": "Claude", "turns": turns}


_INJECTED = re.compile(r"<(system-reminder|ADDITIONAL_METADATA|USER_SETTINGS_CHANGE)>.*?</\1>", re.S)
_NOT_HUMAN = ("<task-notification", "<bash-", "<local-command", "<command-", "<system", "[Image:", "[Request interrupted", "Caveat:")
_ANTIGRAVITY_ROLES = {"user_input": "user", "planner_response": "assistant"}


def _human_text(text: str) -> str:
    """Drop app-injected blocks and machine notices, keeping only what the person typed."""
    clean = _INJECTED.sub("", text)
    req = re.search(r"<USER_REQUEST>(.*?)</USER_REQUEST>", clean, re.S)
    clean = (req.group(1) if req else clean).strip()
    return "" if clean.startswith(_NOT_HUMAN) else clean


def _is_machine_turn(obj: dict) -> bool:
    """Claude Code marks relays, subagent turns, and compaction summaries on the record itself."""
    origin = obj.get("origin")
    kind = origin.get("kind") if isinstance(origin, dict) else None
    return bool(obj.get("isMeta") or obj.get("isSidechain") or obj.get("isCompactSummary") or kind not in (None, "human"))


def _parse_jsonl_transcript(path: Path, source_label: str) -> dict | None:
    """Extract human/assistant turns from Antigravity, Claude Code, Codex, or Cursor JSONL logs."""
    turns: list[tuple[str, str]] = []
    first_date = ""
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if not isinstance(obj, dict) or _is_machine_turn(obj):
            continue
        ts = obj.get("timestamp") or obj.get("created_at") or obj.get("ts")
        if not first_date and ts:
            first_date = _fmt_ts(ts)

        payload = obj.get("payload") if isinstance(obj.get("payload"), dict) else None
        rec = payload if payload and ("role" in payload or "content" in payload) else obj

        raw_role = str(rec.get("role") or rec.get("sender") or obj.get("type") or "").lower()
        msg_obj = rec.get("message") if isinstance(rec.get("message"), dict) else None
        if msg_obj:
            raw_role = str(msg_obj.get("role") or raw_role).lower()
            text = _extract_text(msg_obj.get("content") or msg_obj.get("text") or "")
        else:
            text = _extract_text(
                rec.get("content")
                or rec.get("text")
                or rec.get("prompt")
                or rec.get("user_prompt")
                or ""
            )
        raw_role = _ANTIGRAVITY_ROLES.get(raw_role, raw_role)
        if raw_role in ("user", "human"):
            text = _human_text(text)
        if not text:
            continue
        if raw_role in ("user", "human"):
            role = "user"
        elif raw_role in ("assistant", "model"):
            role = "assistant"
        elif "prompt" in obj:
            role = "user"
        else:
            continue
        turns.append((role, _scrub(text)))

    if not turns:
        return None
    if not first_date:
        first_date = _fmt_ts(path.stat().st_mtime)
    title = path.parent.name if path.stem in {"transcript", "history"} else path.stem
    return {"title": title, "date": first_date, "source": source_label, "turns": turns}


def _parse_text_transcript(path: Path, source_label: str) -> dict | None:
    """Extract turns from plain-text transcripts (e.g. Cursor .txt transcripts)."""
    txt = path.read_text(encoding="utf-8", errors="replace")
    turns: list[tuple[str, str]] = []
    cur_role = "user"
    buf: list[str] = []
    for line in txt.splitlines():
        m = re.match(r"^(user|human|assistant|model)\s*:\s*(.*)$", line.strip(), re.I)
        if m:
            if buf:
                turns.append((cur_role, _scrub("\n".join(buf).strip())))
                buf = []
            cur_role = "user" if m.group(1).lower() in ("user", "human") else "assistant"
            if m.group(2):
                buf.append(m.group(2))
        else:
            buf.append(line)
    if buf:
        joined = "\n".join(buf).strip()
        if joined:
            turns.append((cur_role, _scrub(joined)))
    if not turns:
        return None
    return {
        "title": path.stem,
        "date": _fmt_ts(path.stat().st_mtime),
        "source": source_label,
        "turns": turns,
    }


def _extract_decision_cues(turns: list[tuple[str, str]]) -> list[str]:
    """Pull verbatim user sentences that sound like preferences, rules, or corrections."""
    cue_rx = re.compile(
        r"\b(always|never|prefer|don't|do not|stop|instead|rule|from now on|make sure|hate|love|rather|keep it|too long|too short)\b",
        re.I,
    )
    cues: list[str] = []
    for role, text in turns:
        if role != "user":
            continue
        for line in text.splitlines():
            s = line.strip()
            if 12 <= len(s) <= 280 and cue_rx.search(s):
                cues.append(s)
    return list(dict.fromkeys(cues))[-MAX_CUES:]


def _render_staging_markdown(
    records: list[dict],
    md_notes: list[tuple[str, str]],
    origin_desc: str,
) -> tuple[str, int]:
    lines: list[str] = [
        "# Khudi Import Staging (ready for Seed Dreaming)",
        "",
        f"Imported on {datetime.date.today().isoformat()} from {origin_desc}.",
        "Run your agent's **Seed Dreaming** pass (`khudi-dreaming-autonomous`) over this file to promote "
        "verified decisions, tastes, corrections, and rules into `log.md` via `khudi append`.",
        "Secrets, emails, phone numbers, and card-like numbers were automatically scrubbed during import.",
        "",
    ]

    cue_count = 0
    for rec in records:
        cues = _extract_decision_cues(rec["turns"])
        cue_count += len(cues)
        lines.append(f"## {rec['date']} · {rec['title']} ({rec['source']})")
        if cues:
            lines.append("")
            lines.append("**Candidate user signals (verbatim):**")
            for c in cues:
                lines.append(f'> "{c}" — User')
        lines.append("")
        skipped = max(0, len(rec["turns"]) - MAX_TURNS)
        lines.append(f"**Latest turns{f' ({skipped} earlier turns not shown)' if skipped else ''}:**")
        for role, text in rec["turns"][-MAX_TURNS:]:
            snippet = " ".join(text.split())
            if len(snippet) > 360:
                snippet = snippet[:357] + "..."
            lines.append(f"- **{role}:** {snippet}")
        lines.append("")

    for rel, txt in md_notes:
        lines.append(f"## Note · {rel}")
        lines.append("")
        excerpt = txt if len(txt) <= 2000 else txt[:1997] + "..."
        lines.append(excerpt)
        lines.append("")

    return "\n".join(lines), cue_count


def _ingest_single_file(p: Path, source_label: str, records: list[dict], md_notes: list[tuple[str, str]], rel: str) -> None:
    suf = p.suffix.lower()
    if suf == ".md":
        txt = _scrub(p.read_text(encoding="utf-8", errors="replace").strip())
        if txt:
            md_notes.append((rel, txt))
    elif suf == ".jsonl":
        parsed = _parse_jsonl_transcript(p, source_label)
        if parsed:
            records.append(parsed)
    elif suf == ".txt":
        parsed = _parse_text_transcript(p, source_label)
        if parsed:
            records.append(parsed)
    elif suf == ".json":
        data = json.loads(p.read_text(encoding="utf-8"))
        items = data if isinstance(data, list) else data.get("conversations", [data]) if isinstance(data, dict) else []
        for item in items:
            if not isinstance(item, dict):
                continue
            parsed = _parse_chatgpt_conv(item) if "mapping" in item else _parse_claude_conv(item)
            if parsed:
                records.append(parsed)


def discover_local_histories(home: Path | None = None) -> list[dict]:
    """Metadata-only discovery of local AI transcript histories across harnesses (never reads content)."""
    root = (home or Path.home()).expanduser().resolve()
    found: list[dict] = []
    for src_id, label, patterns in HARNESS_TRANSCRIPT_SPECS:
        matched: list[Path] = []
        seen: set[Path] = set()
        for pat in patterns:
            for p in root.glob(pat):
                if p.is_file() and p not in seen:
                    seen.add(p)
                    matched.append(p)
        if matched:
            matched.sort(key=lambda x: x.stat().st_mtime, reverse=True)
            found.append(
                {
                    "source": src_id,
                    "label": label,
                    "count": len(matched),
                    "latest_mtime": matched[0].stat().st_mtime,
                    "files": [str(x) for x in matched],
                }
            )
    found.sort(key=lambda d: d["latest_mtime"], reverse=True)
    return found


def import_history(src_path: Path, out_path: Path) -> dict[str, int]:
    """Convert ChatGPT JSON, Claude JSON, JSONL transcripts, or Markdown folders into a Seed Dreaming staging file."""
    src_path = src_path.expanduser().resolve()
    if not src_path.exists():
        raise FileNotFoundError(f"Import source not found: {src_path}")

    records: list[dict] = []
    md_notes: list[tuple[str, str]] = []

    if src_path.is_dir():
        for p in sorted(src_path.rglob("*")):
            if not p.is_file() or any(part.startswith(".") for part in p.relative_to(src_path).parts):
                continue
            if p.suffix.lower() in {".md", ".jsonl", ".txt"}:
                _ingest_single_file(p, "Local", records, md_notes, p.relative_to(src_path).as_posix())
    elif src_path.suffix.lower() in {".md", ".json", ".jsonl", ".txt"}:
        _ingest_single_file(src_path, "Local", records, md_notes, src_path.name)
    else:
        raise ValueError(f"Unsupported import format: {src_path.suffix or src_path}")

    body, cue_count = _render_staging_markdown(records, md_notes, f"`{src_path}`")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(body, encoding="utf-8")
    return {
        "conversations": len(records),
        "markdown_files": len(md_notes),
        "candidate_cues": cue_count,
    }


def import_discovered_histories(
    out_path: Path,
    *,
    home: Path | None = None,
    sources: list[str] | None = None,
    max_files_per_source: int = 20,
) -> dict:
    """Import transcripts from discovered local harnesses after explicit user permission."""
    discovered = discover_local_histories(home)
    wanted = {s.strip().lower() for s in sources if s.strip()} if sources else None

    records: list[dict] = []
    md_notes: list[tuple[str, str]] = []
    used_sources: list[str] = []
    unreadable: dict[str, int] = {}

    for entry in discovered:
        if wanted is not None and entry["source"] not in wanted:
            continue
        used_sources.append(entry["source"])
        for fstr in entry["files"][:max_files_per_source]:
            p = Path(fstr)
            before = len(records) + len(md_notes)
            try:
                _ingest_single_file(p, entry["label"], records, md_notes, p.name)
            except (OSError, ValueError):
                pass
            if len(records) + len(md_notes) == before:
                unreadable[entry["label"]] = unreadable.get(entry["label"], 0) + 1

    desc = ", ".join(used_sources) if used_sources else "local harness discovery (none found)"
    body, cue_count = _render_staging_markdown(records, md_notes, f"local harnesses ({desc})")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(body, encoding="utf-8")
    return {
        "sources": used_sources,
        "conversations": len(records),
        "markdown_files": len(md_notes),
        "candidate_cues": cue_count,
        "unreadable": unreadable,
    }
