"""Shared rules for khudi lint and khudi append (stdlib only, Layer 0/1 pure)."""
from __future__ import annotations

import datetime
import hashlib
import json
import os
import re
from pathlib import Path

L0_MAX, L1_MAX = 15, 20
CASE_ONLY = "Case only."  # A correction with no standing instruction. Older readers still have a valid Call.
TYPES = {"decision", "taste", "rule", "wisdom"}
STATUSES = {"active", "superseded"}
HEAD = re.compile(r"^### (\d{4}-\d{2}-\d{2}-[a-z0-9-]+) · \S")
CITE = re.compile(r"\b\d{4}-\d{2}-\d{2}-[a-z0-9-]*[a-z0-9]\b")
QUOTE = re.compile(r'^(> "|quote: house text\s*$|quote: none on file\s*$)')
# Dollar amounts in log.md entry bodies: $30, $21.97, A$16, US$5, AU$ 1,200, $2k, AUD 40, 40 AUD, 12 dollars.
# Not money: shell/regex/template '$1' '$HOME' '${x}' '\$', anything in `code` or ``` fences, bare 'AUD'/'dollars' without a number.
MONEY = re.compile(
    r"(?<![\w$\\{])(?:A|AU|US|NZ|C)?\$\s?\d[\d,]*(?:\.\d+)?(?:\s?[kKmM]\b)?"
    r"|\b(?:AUD|USD)\s?\$?\d[\d,]*(?:\.\d+)?\b"
    r"|\b\d[\d,]*(?:\.\d+)?\s?(?:[kKmM]\s)?(?:AUD|USD|dollars?)\b"
)
CODE_SPAN = re.compile(r"`[^`\n]*`")
SUP_ITEM = re.compile(r"^(\d{4}-\d{2}-\d{2}-[a-z0-9-]*[a-z0-9])\s*(?:\((.*)\))?$")
PARTIAL = re.compile(r"\bonly\b", re.I)  # "(email clause only: ...)" = partial supersede: target stays live
ANY_HEAD = re.compile(r"^#{2,3} (\d{4}-\d{2}-\d{2}-[a-z0-9-]*[a-z0-9])\b")
VN = re.compile(r"^(.+)-v(\d+)$")
READ_LABEL = re.compile(r"interpretation|not\s+\S+(?:\s+\S+)?\s+words", re.I)

# Patterns for --leak-check
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"(?<!\d)(?:\+?\d{1,3}[\s.-]?)?\(?\d{2,4}\)?[\s.-]\d{3,4}[\s.-]\d{3,4}(?!\d)")
PAN_RE = re.compile(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)")
SECRET_RE = re.compile(r"\b(?:sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{30,})\b|-----BEGIN [A-Z ]*PRIVATE KEY-----")


def default_state_path(d: Path) -> Path:
    """Return host-local baseline state path for a wisdoms/brain directory (never inside sync folders)."""
    env = os.environ.get("KHUDI_STATE") or os.environ.get("WISDOMS_STATE")
    if env:
        return Path(env).expanduser()
    xdg = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share"))
    digest = hashlib.sha256(str(d.resolve()).encode()).hexdigest()[:8]
    return xdg / "khudi" / f"baseline-{digest}.json"


def entries(text: str) -> list[tuple[str | None, int, list[str]]]:
    """Return [(id_or_None, heading_line_no, [lines])] for every '### ' block."""
    out: list[tuple[str | None, int, list[str]]] = []
    cur: tuple[str | None, int, list[str]] | None = None
    for n, line in enumerate(text.splitlines(), 1):
        if line.startswith("### "):
            m = HEAD.match(line)
            cur = (m.group(1) if m else None, n, [line])
            out.append(cur)
        elif cur is not None:
            cur[2].append(line)
    return out


def case_evidence(lines: list[str]) -> dict[str, str]:
    """Read just the observation. A memo or an AI's reading is never a user quote."""
    quote = next((line for line in lines if QUOTE.match(line)), "")
    words = re.fullmatch(r'> "(.*)" — User', quote)

    def field(label: str) -> str:
        prefix = f"**{label}:**"
        return next((line[len(prefix):].strip() for line in lines if line.startswith(prefix)), "")

    return {"user_quote": words[1] if words else "", "context": field("Context"), "agent_did": field("Did")}


def shared_case_evidence(lines: list[str]) -> dict[str, str]:
    """Extended evidence view including house-text and named team quotes for repo case recall."""
    base = case_evidence(lines)
    quote = next((line for line in lines if QUOTE.match(line)), "")
    team = None if base["user_quote"] else re.fullmatch(r'> "(.*)" — (.+)', quote)
    memo = next((line[len("**Memo text:**"):].strip() for line in lines if line.startswith("**Memo text:**")), "")
    return {
        **base,
        "team_quote": team[1] if team else "",
        "quote_author": team[2].strip() if team else "",
        "house_text": "1" if quote.strip() == "quote: house text" else "",
        "memo_text": memo,
    }


def meta(lines: list[str]) -> dict[str, str] | None:
    """Parse 'meta: <type> · task: ... · lanes: ... · status: ...'."""
    m = next((l for l in lines if l.startswith("meta: ")), None)
    if not m:
        return None
    parts = [p.strip() for p in m[len("meta: "):].split(" · ")]
    d: dict[str, str] = {"type": parts[0]}
    for p in parts[1:]:
        k, _, v = p.partition(":")
        d[k.strip()] = v.strip()
    return d


def supersedes(lines: list[str]) -> list[str]:
    """Ids a 'by: ... · supersedes: a, b (note)' line fully supersedes.

    A trailing '(... only ...)' note marks a partial supersede and is not counted.
    """
    by = next((l for l in lines if l.startswith("by: ")), "")
    m = re.search(r"supersedes:\s*(.+)$", by)
    out: list[str] = []
    for x in ([] if not m else m.group(1).split(",")):
        mm = SUP_ITEM.match(x.strip())
        if mm and not (mm.group(2) and PARTIAL.search(mm.group(2))):
            out.append(mm.group(1))
    return out


def head_id(line: str) -> str | None:
    """Id on a '##'/'###' heading line even when heading-only, else None."""
    m = ANY_HEAD.match(line)
    return m.group(1) if m else None


def known_ids(text: str) -> set[str]:
    """Every id present in text: formatted entries plus heading-only / '## id' blocks."""
    return {hid for l in text.splitlines() if (hid := head_id(l))}


def implicit_superseded(ents: list[tuple[str | None, int, list[str]]], known: set[str] | None = None) -> set[str]:
    """Ids superseded without an explicit status: line.

    (a) named by a later entry's supersedes:;
    (b) a meta-less block <id> when <id>-vN (N >= 2) exists anywhere.
    """
    first: dict[str, int] = {}
    for eid, n, lines in ents:
        i = eid or head_id(lines[0])
        if i:
            first.setdefault(i, n)
    all_known = set(first) if known is None else set(known) | set(first)
    out = {t for _, n, lines in ents for t in supersedes(lines) if t in first and first[t] < n}
    newer = {m.group(1) for k in all_known if (m := VN.match(k)) and int(m.group(2)) >= 2}
    out |= {i for eid, _, lines in ents if (i := eid or head_id(lines[0])) in newer and not meta(lines)}
    return out


def check_entry(
    eid: str | None,
    n: int,
    lines: list[str],
    implicit: bool = False,
    *,
    require_read_label: bool = False,
) -> list[str]:
    """Required-field rules for one entry -> list of problem strings."""
    tag = eid or head_id(lines[0]) or f"line {n}"
    p: list[str] = []
    m0 = meta(lines)
    explicit = (m0 or {}).get("status")
    frozen = explicit == "superseded" or (implicit and not explicit)
    fmt = not frozen
    freeform = implicit and not m0
    if not eid and not freeform:
        p.append(f"line {n}: heading is not '### YYYY-MM-DD-slug · headline'")
    m = meta(lines)
    if not m:
        if fmt:
            p.append(f"{tag}: no meta: line")
    else:
        if fmt and m["type"] not in TYPES:
            p.append(f"{tag}: type '{m['type']}' not in {sorted(TYPES)}")
        for k in ("lanes", "status"):
            if fmt and not m.get(k):
                p.append(f"{tag}: meta has no {k}:")
        if m.get("status") and m["status"] not in STATUSES:
            p.append(f"{tag}: status '{m['status']}' not in {sorted(STATUSES)}")
        if fmt and not m.get("tags"):
            p.append(f"{tag}: meta has no tags:")
        if fmt and "people" in m and not m["people"]:
            p.append(f"{tag}: meta people: is empty (use — for none)")
        if fmt and not m.get("task"):
            p.append(f"{tag}: meta has no task: (tolerated until task: lands)")
    by = next((l for l in lines if l.startswith("by: ")), None)
    if fmt and (not by or "source:" not in by):
        p.append(f"{tag}: needs a 'by: … · source: …' line")
    if fmt and not any(QUOTE.match(l) for l in lines):
        p.append(f"{tag}: needs a quote line (> \"…\", quote: house text, or quote: none on file)")
    if fmt and not any("**Call:**" in l for l in lines):
        p.append(f"{tag}: no **Call:**")
    if fmt and require_read_label:
        read_line = next((l for l in lines if l.startswith("**Read:**")), None)
        if read_line and not READ_LABEL.search(read_line):
            p.append(f"{tag}: **Read:** must label interpretation (e.g. *<Agent>'s read — interpretation, not the user's words.*)")
    return p


def style(
    lines: list[str],
    where: str,
    *,
    pronoun_name: str | None = None,
    preferred: str = "they/them",
) -> list[str]:
    """Optional configurable pronoun nudge (disabled unless pronoun_name is configured)."""
    if not pronoun_name:
        return []
    rx = re.compile(rf"\b{re.escape(pronoun_name)}\b[^.\n]*?(?<![/\w])(he|his|him|himself)(?![/\w])", re.I)
    return [
        f"{where}: style nudge, {pronoun_name} uses {preferred}: '{m.group(0)[:70]}'"
        for l in lines
        if not l.startswith(">")
        for m in [rx.search(l)]
        if m
    ]


def money(lines: list[str], where: str, m: dict[str, str] | None = None) -> list[str]:
    """Warn if an entry body quotes dollar amounts (unless meta has 'money: <why>')."""
    if (m or {}).get("money"):
        return []
    hits: list[str] = []
    fence = False
    for l in lines:
        if l.startswith("```"):
            fence = not fence
            continue
        if fence or l.startswith(("meta: ", "by: ")):
            continue
        hits += [x.group(0).strip() for x in MONEY.finditer(CODE_SPAN.sub("", l))]
    if not hits:
        return []
    uniq = ", ".join(dict.fromkeys(hits))
    return [
        f"{where}: dollar amount(s) in entry body ({uniq}); keep prices out of log.md "
        "(or meta 'money: <why>' if the amount is the decision)"
    ]


def cited_lines(f: str, txt: str) -> list[tuple[int, str]]:
    """Content lines that must cite ids: numbered L0 items, '- ' bullets in playbooks/index."""
    rx = r"^\d+\. " if f == "WISDOM.md" else r"^- "
    return [(i, l) for i, l in enumerate(txt.splitlines(), 1) if re.match(rx, l)]


def sections(txt: str) -> dict[str, list[str]]:
    """Return {heading: [non-empty lines]} for '## ' sections."""
    out: dict[str, list[str]] = {}
    cur: str | None = None
    for l in txt.splitlines():
        if l.startswith("## "):
            cur = l[3:].strip()
            out[cur] = []
        elif cur is not None and l.strip():
            out[cur].append(l)
    return out


def _norm(line: str) -> str:
    """Normalise a log line so a status: flip is the only allowed edit on an old line."""
    return hashlib.sha256(re.sub(r"status:\s*\w+", "status:*", line).encode()).hexdigest()[:16]


def accept_line(n: int, reason: str, by: str, d: Path, state_path: Path | None = None) -> dict:
    """Accept one reviewed edit to an earlier log.md line and record who/why/when in accepts.log."""
    if not reason.strip() or not by.strip():
        raise SystemExit("refused: --reason and --by are required")
    st = state_path or default_state_path(d)
    old = json.loads(st.read_text(encoding="utf-8"))
    lines = (d / "log.md").read_text(encoding="utf-8").splitlines()
    if not 1 <= n <= min(len(lines), len(old["log"])):
        raise SystemExit(f"refused: log.md:{n} is not an earlier (baselined) line")
    new = _norm(lines[n - 1])
    if old["log"][n - 1] == new:
        raise SystemExit(f"refused: log.md:{n} is not flagged (matches the baseline)")
    rec = {
        "at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "by": by,
        "line": n,
        "reason": reason,
        "old": old["log"][n - 1],
        "new": new,
    }
    old["log"][n - 1] = new
    tmp = st.with_suffix(".tmp")
    tmp.write_text(json.dumps(old), encoding="utf-8")
    os.replace(tmp, st)
    with open(st.parent / "accepts.log", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")
    return rec


def baseline(
    d: Path,
    ids: dict[str, tuple[int, dict]],
    l0: set[str],
    l1: set[str],
    idx: set[str],
    *,
    rebase: bool = False,
    state_path: Path | None = None,
    read_only: bool = False,
) -> list[str]:
    """Verify log lines unchanged except status:, and ids leave L0/L1 only downward."""
    w: list[str] = []
    st = state_path or default_state_path(d)
    lines = (d / "log.md").read_text(encoding="utf-8").splitlines()
    cur = {"log": [_norm(l) for l in lines], "l0": sorted(l0), "l1": sorted(l1)}
    try:
        old = json.loads(st.read_text(encoding="utf-8")) if not rebase else None
    except (FileNotFoundError, ValueError):
        old = None
    if old:
        if len(lines) < len(old["log"]):
            w.append(f"log.md: shorter than baseline ({len(lines)} < {len(old['log'])} lines); log is append-only")
        for i, (a, b) in enumerate(zip(old["log"], cur["log"]), 1):
            if a != b:
                w.append(f"log.md:{i}: earlier line changed (only status: may change)")
        for x in sorted(set(old["l0"]) - l0):
            if x not in l1 and ids.get(x, (0, {}))[1].get("status") != "superseded":
                w.append(f"{x}: dropped from WISDOM.md (L0) but not moved down to playbooks.md (L1)")
        for x in sorted(set(old["l1"]) - l1):
            if x not in l0 and x not in idx and x not in ids:
                w.append(f"{x}: dropped from playbooks.md (L1) and not in index.md or log.md")
    if not w and not read_only:
        st.parent.mkdir(parents=True, exist_ok=True)
        tmp = st.with_suffix(".tmp")
        tmp.write_text(json.dumps(cur), encoding="utf-8")
        os.replace(tmp, st)
    return w


def _excerpt(line: str, n: int = 80) -> str:
    s = " ".join(line.split())
    return s if len(s) <= n else s[: n - 3] + "..."


def outside_headed_blocks(text: str) -> list[str]:
    """Warn on each non-blank log.md line sitting outside a headed ### (or ##) block."""
    heading = re.compile(r"^#{2,3} ")
    closer = re.compile(r"^\*\*(Read\b|Became:)")
    w: list[str] = []
    closed, seen_heading = False, False
    for n, line in enumerate(text.splitlines(), 1):
        if heading.match(line):
            seen_heading, closed = True, False
            continue
        if not seen_heading or not line.strip():
            continue
        if closed and not (line.startswith("via:") or line.startswith("**")):
            w.append(f"log.md:{n}: line outside a headed ### block: '{_excerpt(line)}'")
            continue
        if closer.match(line):
            closed = True
    return w


def acked_loose_lines(log: str, d: Path) -> tuple[set[int], list[str]]:
    """Honour loose-line acks in tools/lint-acks.json or lint-acks.json."""
    acks_path = d / "tools" / "lint-acks.json"
    if not acks_path.exists():
        acks_path = d / "lint-acks.json"
    try:
        acks = json.loads(acks_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return set(), []
    except ValueError as e:
        return set(), [f"lint-acks.json: not JSON ({e})"]
    lines = log.splitlines()
    heads = {m[1] for m in re.finditer(r"^### (\S+)", log, re.M)}
    ok: set[int] = set()
    w: list[str] = []
    for a in acks:
        n, fid = a.get("line"), a.get("filed_as")
        if not isinstance(n, int) or not 1 <= n <= len(lines):
            w.append(f"lint-acks.json: line {n} out of range")
            continue
        if hashlib.sha256(lines[n - 1].encode()).hexdigest() != a.get("sha256"):
            w.append(f"lint-acks.json: log.md:{n} no longer matches its ack hash")
            continue
        if fid not in heads:
            w.append(f"lint-acks.json: log.md:{n} ack names {fid!r}, which is not a ### block in log.md")
            continue
        ok.add(n)
    return ok, w


def _scan_lines_for_leaks(label: str, text: str, custom_terms: list[str] | None = None) -> list[str]:
    warns: list[str] = []
    fence = False
    for i, raw in enumerate(text.splitlines(), 1):
        if raw.startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        cleaned = CODE_SPAN.sub("", raw)
        if SECRET_RE.search(cleaned):
            warns.append(f"{label}:{i}: possible secret or API token")
        if PAN_RE.search(cleaned):
            warns.append(f"{label}:{i}: possible card/account digit sequence")
        if EMAIL_RE.search(cleaned):
            warns.append(f"{label}:{i}: email address found (strip personal contact details)")
        if PHONE_RE.search(cleaned):
            warns.append(f"{label}:{i}: phone-like number found (strip personal phone numbers)")
        low = cleaned.lower()
        for term in custom_terms or ():
            if term and term in low:
                warns.append(f"{label}:{i}: custom denylist term matched")
    return warns


def _load_custom_denylist() -> list[str]:
    kh = os.environ.get("KHUDI_HOME")
    base = Path(kh).expanduser() if kh else Path.home() / ".khudi"
    dl = base / "leak-denylist.txt"
    if not dl.is_file():
        return []
    return [line.strip().lower() for line in dl.read_text(encoding="utf-8", errors="replace").splitlines() if line.strip() and not line.strip().startswith("#")]


def check_leaks(d: Path) -> list[str]:
    """Scan core markdown files for accidental emails, phones, PANs, secrets, or DNC identifiers."""
    from .people import find_dnc_hits

    warns: list[str] = []
    custom = _load_custom_denylist()
    for fname in ("WISDOM.md", "playbooks.md", "log.md", "index.md", "dreams.md", "open-loops.md", "week-ahead.md"):
        p = d / fname
        if not p.exists():
            continue
        txt = p.read_text(encoding="utf-8", errors="replace")
        warns.extend(_scan_lines_for_leaks(fname, txt, custom))
        dnc_hits = find_dnc_hits(d, txt)
        if dnc_hits:
            warns.append(f"{fname}: do-not-contact identifier matched ({len(dnc_hits)} hit(s))")
    return warns


def check_leaks_tree(d: Path) -> list[str]:
    """Scan all text files in a layer or folder tree for accidental emails, phones, PANs, or secrets."""
    if not d.is_dir():
        return [f"directory not found: {d}"]
    warns: list[str] = []
    custom = _load_custom_denylist()
    exts = {".md", ".toml", ".py", ".sh", ".html", ".sql", ".txt", ".json", ".jsonl", ".csv"}
    skip_dirs = {".git", "__pycache__", "book-out", "node_modules"}
    for p in sorted(d.rglob("*")):
        if not p.is_file() or any(part in skip_dirs for part in p.parts):
            continue
        if p.suffix.lower() not in exts:
            continue
        rel = str(p.relative_to(d))
        warns.extend(_scan_lines_for_leaks(rel, p.read_text(encoding="utf-8", errors="replace"), custom))
    return warns


def lint(
    d: Path,
    *,
    rebase: bool = False,
    state_path: Path | None = None,
    read_only: bool = False,
    leak_check: bool = False,
    pronoun_name: str | None = None,
    preferred_pronouns: str = "they/them",
) -> tuple[list[str], dict[str, tuple[int, dict]]]:
    """Validate a wisdoms/brain directory and return (warnings, ids_map)."""
    w: list[str] = []
    log_path = d / "log.md"
    if not log_path.exists():
        return [f"missing file: {log_path}"], {}
    log = log_path.read_text(encoding="utf-8")
    acked, aw = acked_loose_lines(log, d)
    w += [x for x in outside_headed_blocks(log) if int(x.split(":")[1]) not in acked] + aw
    ents = entries(log)
    heads = known_ids(log)
    imp = implicit_superseded(ents, heads)
    ids: dict[str, tuple[int, dict]] = {}
    frozen_at: dict[int, bool] = {}

    for eid, n, lines in ents:
        st = (meta(lines) or {}).get("status")
        hid = eid or head_id(lines[0])
        frozen = st == "superseded" or (hid in imp and not st)
        frozen_at[n] = frozen
        w += check_entry(eid, n, lines, implicit=hid in imp)
        if not frozen:
            w += style(lines, eid or f"log.md:{n}", pronoun_name=pronoun_name, preferred=preferred_pronouns)
            w += money(lines, hid or f"log.md:{n}", meta(lines))
        if not eid and hid in imp and hid:
            ids.setdefault(hid, (n, {"status": "superseded", "implicit": True}))
        if eid:
            if eid in ids and not (frozen or frozen_at.get(ids[eid][0])):
                w.append(f"{eid}: duplicate id (lines {ids[eid][0]} and {n})")
            m = dict(meta(lines) or {})
            if eid in imp and not m.get("status"):
                m["status"] = "superseded"
                m["implicit"] = True
            if eid in ids and frozen_at.get(ids[eid][0]) and not frozen:
                ids[eid] = (n, m)
            ids.setdefault(eid, (n, m))

    for eid, _, lines in ents:
        for t in supersedes(lines):
            if t not in ids:
                if t not in heads:
                    w.append(f"{eid}: supersedes unknown id {t}")
            elif ids[t][1].get("status") != "superseded":
                w.append(f"{eid}: supersedes {t}, but {t} is not status: superseded")

    found: dict[str, set[str]] = {}
    for f in ("WISDOM.md", "playbooks.md", "index.md"):
        p = d / f
        if not p.exists():
            w.append(f"{f}: missing")
            continue
        txt = p.read_text(encoding="utf-8")
        found[f] = set(CITE.findall(txt))
        for i, l in cited_lines(f, txt):
            cs = CITE.findall(l)
            if not any(c in ids for c in cs):
                w.append(f"{f}:{i}: line cites no id that exists in log.md")
            for c in cs:
                if (
                    f != "index.md"
                    and ids.get(c, (0, {}))[1].get("status") == "superseded"
                    and not re.search(rf"overrules:[^)]*\b{re.escape(c)}\b", l)
                ):
                    w.append(f"{f}:{i}: cites superseded {c} without overrules:")
        if f == "WISDOM.md" and len(cited_lines(f, txt)) > L0_MAX:
            w.append(f"WISDOM.md: {len(cited_lines(f, txt))} principles (L0 cap {L0_MAX}); move overflow down to playbooks.md")
        if f == "playbooks.md":
            w += [
                f"playbooks.md § {k}: {len(v)} lines (cap {L1_MAX}); overflow moves to log retrieval"
                for k, v in sections(txt).items()
                if len(v) > L1_MAX
            ]
        if f == "WISDOM.md":
            w += [f"WISDOM.md:{i}: not read, because a principle must be one numbered line: '1. **Title.** Detail. (from: entry-id)'" for i, l in enumerate(txt.splitlines(), 1) if re.match(r"([-*] |\*\*)\S", l) and "Precedent, not law" not in l and "The cap of 15" not in l]
        for c in sorted(set(CITE.findall(txt))):
            if c not in ids:
                w.append(f"{f}: cites {c}, which is not in log.md")
        if f == "index.md":
            settled = (datetime.date.today() - datetime.timedelta(days=7)).isoformat()
            for eid, (_, m) in ids.items():
                if m.get("status") == "active" and eid not in txt and eid[:10] < settled:  # newer ones wait for Dreaming
                    w.append(f"{eid}: active, but missing from index.md")
        w += [x for i, l in enumerate(txt.splitlines(), 1) for x in style([l], f"{f}:{i}", pronoun_name=pronoun_name, preferred=preferred_pronouns)]

    w += [f"sync conflict copy: {c.relative_to(d)}" for c in sorted(d.rglob("*.sync-conflict-*"))]
    w += baseline(
        d,
        ids,
        found.get("WISDOM.md", set()) & set(ids),
        found.get("playbooks.md", set()) & set(ids),
        found.get("index.md", set()),
        rebase=rebase,
        state_path=state_path,
        read_only=read_only,
    )
    if leak_check:
        w += check_leaks(d)
    return w, ids
