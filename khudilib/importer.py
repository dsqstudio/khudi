"""Liberate history from ChatGPT, Claude exports, or Markdown folders into a Seed Dreaming staging file."""
from __future__ import annotations

import datetime
import json
import re
from pathlib import Path

from .wisdoms import EMAIL_RE, PAN_RE, SECRET_RE


def _scrub(text: str) -> str:
    """Strip accidental secrets, emails, or PAN-like digit strings during import."""
    t = SECRET_RE.sub("[REDACTED-SECRET]", text)
    t = PAN_RE.sub("[REDACTED-NUMBER]", t)
    t = EMAIL_RE.sub("[redacted-email]", t)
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


def _parse_chatgpt_conv(conv: dict) -> dict | None:
    """Extract chronological user/assistant turns from ChatGPT mapping tree."""
    mapping = conv.get("mapping")
    if not isinstance(mapping, dict):
        return None
    title = str(conv.get("title") or "Untitled Chat").strip()
    date = _fmt_ts(conv.get("create_time"))

    # Walk from current_node backwards via parent pointers, or fallback to create_time sort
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
        content = msg.get("content") or {}
        parts = content.get("parts") if isinstance(content, dict) else None
        if isinstance(parts, list):
            text = "\n".join(str(p) for p in parts if isinstance(p, str)).strip()
        elif isinstance(content.get("text"), str):
            text = content["text"].strip()
        else:
            text = ""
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
        text = str(msg.get("text") or "").strip()
        if not text and isinstance(msg.get("content"), list):
            text = "\n".join(
                str(block.get("text", ""))
                for block in msg["content"]
                if isinstance(block, dict) and block.get("type") == "text"
            ).strip()
        if text:
            turns.append((role, _scrub(text)))
    if not turns:
        return None
    return {"title": title, "date": date, "source": "Claude", "turns": turns}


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
    return list(dict.fromkeys(cues))[:8]


def import_history(src_path: Path, out_path: Path) -> dict[str, int]:
    """Convert ChatGPT JSON, Claude JSON, or a Markdown folder into a Seed Dreaming staging file."""
    src_path = src_path.expanduser().resolve()
    if not src_path.exists():
        raise FileNotFoundError(f"Import source not found: {src_path}")

    records: list[dict] = []
    md_notes: list[tuple[str, str]] = []

    if src_path.is_dir():
        for p in sorted(src_path.rglob("*.md")):
            if p.name.startswith("."):
                continue
            txt = _scrub(p.read_text(encoding="utf-8", errors="replace").strip())
            if txt:
                md_notes.append((p.relative_to(src_path).as_posix(), txt))
    elif src_path.suffix.lower() == ".md":
        txt = _scrub(src_path.read_text(encoding="utf-8", errors="replace").strip())
        if txt:
            md_notes.append((src_path.name, txt))
    elif src_path.suffix.lower() == ".json":
        data = json.loads(src_path.read_text(encoding="utf-8"))
        items = data if isinstance(data, list) else data.get("conversations", [data]) if isinstance(data, dict) else []
        for item in items:
            if not isinstance(item, dict):
                continue
            parsed = _parse_chatgpt_conv(item) if "mapping" in item else _parse_claude_conv(item)
            if parsed:
                records.append(parsed)
    else:
        raise ValueError(f"Unsupported import format: {src_path.suffix or src_path}")

    lines: list[str] = [
        "# Khudi Import Staging (ready for Seed Dreaming)",
        "",
        f"Imported on {datetime.date.today().isoformat()} from `{src_path}`.",
        "Run your agent's **Seed Dreaming** pass (`agent/dreaming/SKILL.md`) over this file to promote "
        "verified decisions, tastes, corrections, and rules into `log.md` via `khudi append`.",
        "Secrets, emails, and card-like numbers were automatically scrubbed during import.",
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
        lines.append("**Transcript slice:**")
        for role, text in rec["turns"][:12]:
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

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return {
        "conversations": len(records),
        "markdown_files": len(md_notes),
        "candidate_cues": cue_count,
    }
