"""BrainStore abstraction and SQLite FTS5 hydration engine (stdlib only; optional sqlite-vec hook)."""
from __future__ import annotations

import datetime
import hashlib
import importlib.util
import json
import os
import re
import sqlite3
from abc import ABC, abstractmethod
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from . import wisdoms as W
from .layers import _skills_in
from .people import hide_blocked, people_problem

STOPWORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "can", "could",
    "do", "does", "for", "from", "get", "had", "has", "have", "he", "her",
    "here", "his", "how", "i", "if", "in", "into", "is", "it", "its", "just",
    "me", "my", "no", "not", "of", "on", "or", "our", "out", "she", "should",
    "so", "some", "that", "the", "their", "them", "then", "there", "these",
    "they", "this", "to", "up", "us", "was", "we", "what", "when", "where",
    "which", "who", "why", "will", "with", "would", "you", "your",
})

TOKEN_RE = re.compile(r"[a-z0-9]+", re.I)


@dataclass
class BrainObject:
    """Canonical indexed memory unit across WISDOM.md, playbooks.md, log.md, skills/, and tools/."""

    id: str
    kind: str  # wisdom | playbook | log | skill | tool
    title: str
    body: str
    source: str
    date: str = ""
    status: str = "active"
    entry_type: str = ""
    tasks: list[str] = field(default_factory=list)
    lanes: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    citations: list[str] = field(default_factory=list)
    scope: str = "global"
    origin: str = "personal"


@dataclass
class SearchHit:
    """Ranked result from BrainStore.search()."""

    obj: BrainObject
    score: float
    bm25: float = 0.0
    cross_scope: bool = False
    previously_shown: bool = False
    matched: frozenset[str] = frozenset()


class BrainStore(ABC):
    """Minimal 3-method interface for Khudi memory backends (FTS5 in V0, pluggable later)."""

    @abstractmethod
    def upsert(self, obj: BrainObject) -> None:
        """Insert or update a BrainObject."""

    @abstractmethod
    def search(self, query: str, *, task: str | None = None, limit: int = 8) -> list[SearchHit]:
        """Search active objects using relevance, importance, and task/tag boosts (recency off by default)."""

    @abstractmethod
    def list_objects(self, *, kind: str | None = None, status: str | None = None) -> list[BrainObject]:
        """List stored objects filtered optionally by kind and status."""


def sqlite_vec_available() -> bool:
    """Optional hook: return True only if sqlite_vec is installed in this environment."""
    return importlib.util.find_spec("sqlite_vec") is not None


class SQLiteFTSStore(BrainStore):
    """Stdlib sqlite3 + FTS5 BrainStore implementation."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.has_vec = sqlite_vec_available()
        try:
            if str(db_path) != ":memory:":
                self.db_path.parent.mkdir(parents=True, exist_ok=True)
            self._open(str(db_path))
        except (sqlite3.OperationalError, OSError):
            if os.access(self.db_path if self.db_path.exists() else self.db_path.parent, os.W_OK):
                raise  # something else is wrong with it
            self._open(":memory:")  # an app's sandbox may only let us read. The index is rebuilt from the text files

    def _open(self, where: str) -> None:
        self.conn = sqlite3.connect(where, timeout=5.0)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA busy_timeout=5000")
        self._init_schema()

    def close(self) -> None:
        self.conn.close()

    def _init_schema(self) -> None:
        self.conn.executescript(
            """
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS objects (
                id TEXT PRIMARY KEY,
                kind TEXT NOT NULL,
                title TEXT NOT NULL,
                body TEXT NOT NULL,
                source TEXT NOT NULL,
                date TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'active',
                entry_type TEXT NOT NULL DEFAULT '',
                tasks_json TEXT NOT NULL DEFAULT '[]',
                lanes_json TEXT NOT NULL DEFAULT '[]',
                tags_json TEXT NOT NULL DEFAULT '[]',
                citations_json TEXT NOT NULL DEFAULT '[]',
                scope TEXT NOT NULL DEFAULT 'global',
                origin TEXT NOT NULL DEFAULT 'personal'
            );
            CREATE VIRTUAL TABLE IF NOT EXISTS objects_fts USING fts5(
                id UNINDEXED,
                title,
                tags_tasks,
                body,
                citations,
                tokenize='porter unicode61'
            );
            CREATE TABLE IF NOT EXISTS sources_meta (
                source TEXT PRIMARY KEY,
                sha256 TEXT NOT NULL,
                mtime_ns INTEGER NOT NULL
            );
            """
        )
        cols = {r[1] for r in self.conn.execute("PRAGMA table_info(objects)").fetchall()}
        if "scope" not in cols:
            self.conn.execute("ALTER TABLE objects ADD COLUMN scope TEXT NOT NULL DEFAULT 'global'")
        if "origin" not in cols:
            self.conn.execute("ALTER TABLE objects ADD COLUMN origin TEXT NOT NULL DEFAULT 'personal'")
        self.conn.commit()

    def upsert(self, obj: BrainObject) -> None:
        scope_val = (obj.scope or "global").strip() or "global"
        tags_tasks = " ".join(dict.fromkeys([*obj.tags, *obj.tasks, *obj.lanes, obj.kind, obj.entry_type, scope_val]))
        cites_text = " ".join(obj.citations)
        origin_val = (obj.origin or "personal").strip() or "personal"
        with self.conn:
            self.conn.execute(
                """
                INSERT INTO objects (
                    id, kind, title, body, source, date, status, entry_type,
                    tasks_json, lanes_json, tags_json, citations_json, scope, origin
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    kind=excluded.kind,
                    title=excluded.title,
                    body=excluded.body,
                    source=excluded.source,
                    date=excluded.date,
                    status=excluded.status,
                    entry_type=excluded.entry_type,
                    tasks_json=excluded.tasks_json,
                    lanes_json=excluded.lanes_json,
                    tags_json=excluded.tags_json,
                    citations_json=excluded.citations_json,
                    scope=excluded.scope,
                    origin=excluded.origin
                """,
                (
                    obj.id,
                    obj.kind,
                    obj.title,
                    obj.body,
                    obj.source,
                    obj.date,
                    obj.status,
                    obj.entry_type,
                    json.dumps(obj.tasks),
                    json.dumps(obj.lanes),
                    json.dumps(obj.tags),
                    json.dumps(obj.citations),
                    scope_val,
                    origin_val,
                ),
            )
            self.conn.execute("DELETE FROM objects_fts WHERE id = ?", (obj.id,))
            self.conn.execute(
                "INSERT INTO objects_fts (id, title, tags_tasks, body, citations) VALUES (?, ?, ?, ?, ?)",
                (obj.id, obj.title, tags_tasks, obj.body, cites_text),
            )

    def delete_by_source(self, source: str) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM objects_fts WHERE id IN (SELECT id FROM objects WHERE source = ?)", (source,))
            self.conn.execute("DELETE FROM objects WHERE source = ?", (source,))
            self.conn.execute("DELETE FROM sources_meta WHERE source = ?", (source,))

    def _row_to_obj(self, row: sqlite3.Row) -> BrainObject:
        return BrainObject(
            id=row["id"],
            kind=row["kind"],
            title=row["title"],
            body=row["body"],
            source=row["source"],
            date=row["date"],
            status=row["status"],
            entry_type=row["entry_type"],
            tasks=json.loads(row["tasks_json"]),
            lanes=json.loads(row["lanes_json"]),
            tags=json.loads(row["tags_json"]),
            citations=json.loads(row["citations_json"]),
            scope=row["scope"] if "scope" in row.keys() else "global",
            origin=row["origin"] if "origin" in row.keys() else "personal",
        )

    def list_objects(self, *, kind: str | None = None, status: str | None = None) -> list[BrainObject]:
        clauses: list[str] = []
        params: list[str] = []
        if kind is not None:
            clauses.append("kind = ?")
            params.append(kind)
        if status is not None:
            clauses.append("status = ?")
            params.append(status)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        rows = self.conn.execute(f"SELECT * FROM objects {where} ORDER BY date DESC, id ASC", params).fetchall()
        return [self._row_to_obj(r) for r in rows]

    def active(self, eid: str) -> BrainObject | None:
        row = self.conn.execute("SELECT * FROM objects WHERE id = ? AND status = 'active'", (eid,)).fetchone()
        return self._row_to_obj(row) if row else None

    def citing(self, eid: str) -> list[BrainObject]:
        """Only a principle or playbook can explain a case. Log citations mean supersession."""
        if not W.CITE.fullmatch(eid):
            return []
        rows = self.conn.execute(
            """SELECT o.* FROM objects_fts f JOIN objects o ON o.id = f.id
               WHERE objects_fts MATCH ? AND o.kind IN ('wisdom', 'playbook') AND o.status = 'active'
               ORDER BY o.kind, o.id""", (f'citations : "{eid}"',)
        )
        return [self._row_to_obj(r) for r in rows]

    @staticmethod
    def _tokenize(query: str) -> list[str]:
        raw = [t.lower() for t in TOKEN_RE.findall(query) if len(t) >= 2]
        filtered = [t for t in raw if t not in STOPWORDS]
        return list(dict.fromkeys(filtered or raw))

    @staticmethod
    def _fts_expr(tokens: list[str]) -> str:
        # Porter stemming already joins word forms; prefix matching only adds noise ("marks" -> "Markdown").
        return " OR ".join(f'"{t}"' for t in tokens[:32])

    @staticmethod
    def _recency_boost(date_str: str, today: datetime.date) -> float:
        # Recency decay is intentionally off by default:
        # staleness is handled via status: superseded, not time decay; date breaks ties only.
        return 0.0

    @staticmethod
    def _date_tiebreak(date_str: str) -> int:
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", date_str):
            return 0
        return int(date_str.replace("-", ""))

    def _score_hit(
        self,
        obj: BrainObject,
        raw_bm25: float,
        tokens: list[str],
        task: str | None,
        today: datetime.date,
        *,
        scope: str | None = None,
        seen_ids: set[str] | None = None,
        recent_ids: set[str] | None = None,
    ) -> tuple[float, bool, bool]:
        # sqlite3 FTS5 bm25() is negative (more negative = stronger match)
        relevance = max(-raw_bm25, 0.0)
        tag_task_set = {x.lower() for x in [*obj.tags, *obj.tasks, *obj.lanes, obj.scope]}
        token_overlap = sum(0.9 for t in tokens if t in tag_task_set or any(t in x for x in tag_task_set))
        task_boost = 0.0
        if task:
            tnorm = task.lower()
            if tnorm in {x.lower() for x in obj.tasks} or obj.id in (f"playbook:{tnorm}", f"repo-playbook:{tnorm}"):
                task_boost += 3.0
            elif "global" in {x.lower() for x in obj.tasks}:
                task_boost += 1.0
        kind_boost = {
            "wisdom": 0.55,
            "playbook": 0.40,
            "loop": 0.30,
            "people": 0.25,
            "cluster": 0.25,
            "horizon": 0.20,
            "brief": 0.20,
            "skill": 0.15,
            "tool": 0.10,
        }.get(obj.kind, 0.0)
        type_boost = {
            "rule": 0.65,
            "wisdom": 0.25,
            "decision": 0.20,
            "taste": 0.10,
        }.get(obj.entry_type, 0.0)
        if "correction" in tag_task_set:
            type_boost += 0.45

        score = relevance + token_overlap + task_boost + kind_boost + type_boost
        obj_scope = (obj.scope or "global").strip() or "global"
        cross_scope = False
        if scope:
            if obj_scope == scope and scope != "global":
                score += 2.2
            elif obj_scope == "global":
                score += 0.5
            else:
                cross_scope = True
                # Damp entries anchored to another workspace so local rules never get poisoned
                score *= 0.55

        # Multi-turn novelty damping: active local hard rules stay pinned; rotate non-rule wisdom/playbooks
        previously_shown = False
        is_pinned_rule = obj.entry_type == "rule" and not cross_scope
        if not is_pinned_rule:
            if recent_ids and obj.id in recent_ids:
                previously_shown = True
                score *= 0.35
            elif seen_ids and obj.id in seen_ids:
                previously_shown = True
                score *= 0.65
        return score, cross_scope, previously_shown

    def search(
        self,
        query: str,
        *,
        task: str | None = None,
        limit: int = 8,
        scope: str | None = None,
        seen_ids: set[str] | None = None,
        recent_ids: set[str] | None = None,
        disabled_skills: set[str] | list[str] | tuple[str, ...] | None = None,
        exclude_ids: set[str] | None = None,
        summarised_ids: set[str] | None = None,
        for_context: bool = False,
        exclude_kinds: set[str] | None = None,
        allow_fallback: bool = True,
    ) -> list[SearchHit]:
        disabled_norm = {str(d).removeprefix("khudi-").strip() for d in (disabled_skills or ()) if str(d).strip()}
        tokens = self._tokenize(query)
        today = datetime.date.today()
        candidates: list[tuple[BrainObject, float]] = []
        matched = {}

        if tokens:
            expr = self._fts_expr(tokens)
            rows = self.conn.execute(
                """
                SELECT o.*, bm25(objects_fts, 0.0, 4.0, 2.5, 1.5, 1.0) AS score,
                       CASE WHEN ? THEN highlight(objects_fts, 3, char(1), char(2)) END AS marked
                FROM objects_fts f
                JOIN objects o ON o.id = f.id
                WHERE objects_fts MATCH ? AND o.status != 'superseded'
                ORDER BY score ASC
                LIMIT ?
                """,
                (for_context, expr, max(limit * 8, 48)),
            ).fetchall()
            for r in rows:
                obj = self._row_to_obj(r)
                if for_context:
                    matched[obj.id] = _matches(obj, r["marked"], tokens)
                    if not matched[obj.id]:
                        continue
                candidates.append((obj, float(r["score"])))

        # If task is specified, also include direct task playbook / active entries matching task so they aren't missed
        if task:
            seen_cand = {obj.id for obj, _ in candidates}
            task_rows = self.conn.execute(
                "SELECT * FROM objects WHERE status != 'superseded' AND (kind = 'wisdom' OR tasks_json LIKE ?)",
                (f'%"{task}"%',),
            ).fetchall()
            for r in task_rows:
                obj = self._row_to_obj(r)
                if obj.id not in seen_cand and (not for_context or task in obj.tasks):
                    candidates.append((obj, -0.1))
                    seen_cand.add(obj.id)

        # Pure fallback if query had no tokens or FTS returned nothing
        if allow_fallback and not candidates and not for_context and exclude_kinds is None:
            rows = self.conn.execute(
                "SELECT * FROM objects WHERE status != 'superseded' ORDER BY kind = 'wisdom' DESC, date DESC LIMIT ?",
                (max(limit, 8),),
            ).fetchall()
            candidates = [(self._row_to_obj(r), 0.0) for r in rows]

        hits: list[SearchHit] = []
        for obj, bm in candidates:
            if obj.status == "superseded":
                continue
            if obj.id in (exclude_ids or ()) or obj.kind in (exclude_kinds or ()):
                continue
            if summarised_ids and obj.id in summarised_ids:
                if obj.kind != "log" or obj.id in (recent_ids or ()):
                    continue
                evidence = W.case_evidence(obj.body.splitlines())
                if not (evidence["context"] or evidence["agent_did"]):
                    continue
            if disabled_norm and obj.kind == "skill":
                skill_slug = ""
                if obj.id.startswith("skill:"):
                    skill_slug = obj.id[len("skill:"):].split("/", 1)[0].removeprefix("khudi-")
                if skill_slug in disabled_norm or any(t.removeprefix("khudi-") in disabled_norm for t in obj.tags[:1]):
                    continue
            sc, cs, prev = self._score_hit(
                obj,
                bm,
                tokens,
                task,
                today,
                scope=scope,
                seen_ids=seen_ids,
                recent_ids=recent_ids,
            )
            hits.append(SearchHit(obj=obj, score=sc, bm25=bm, cross_scope=cs, previously_shown=prev,
                                  matched=matched.get(obj.id, frozenset())))
        hits.sort(key=lambda h: (-round(h.score, 6), -self._date_tiebreak(h.obj.date), h.obj.id))
        return hits[:limit]


def _log_fields(body: str) -> dict[str, str]:
    """Keep handwritten continuations. Remove FTS highlights from field names only."""
    # Log fields can be reordered. A following quote never belongs to the Call.
    fields = re.findall(r"(?ms)^\*\*([^*\n]+):\*\*(.*?)(?=^(?:\*\*[^*\n]+:\*\*|>|quote:|#)|\Z)", body)
    return {key.replace("\x01", "").replace("\x02", ""): " ".join(value.split()) for key, value in fields}


def _matches(obj: BrainObject, marked: str, tokens: list[str]) -> frozenset[str]:
    """Use FTS's own stem matches. A field label, an ID or a guess is not evidence."""
    if obj.kind == "log":
        lines = [line.rsplit(" — ", 1)[0] for line in marked.splitlines() if line.startswith('> "')]
        for key, value in _log_fields(marked).items():
            if key == "Call" and value.replace("\x01", "").replace("\x02", "") == W.CASE_ONLY:
                continue
            if key in ("Did", "Context", "Call", "Memo text", "Limits", "Counterexample", "Cause", "Next time") or (
                key == "Surface" and obj.origin == "repo"
            ):
                lines.append(value)
        marked = "\n".join(lines)
    elif obj.kind in ("wisdom", "playbook"):
        marked = re.sub(r"\((?:from|overrules):[^)]*\)", "", marked)
    labels = set(TOKEN_RE.findall(" ".join([*obj.tags, *obj.tasks]).lower())) - {"global", "correction"}
    words = set(re.findall(r"\x01([^\x02]+)\x02", marked.lower()))
    return frozenset(words | labels.intersection(tokens))


def _parse_wisdom_file(path: Path) -> list[BrainObject]:
    txt = path.read_text(encoding="utf-8")
    out: list[BrainObject] = []
    for line in txt.splitlines():
        m = re.match(r"^(\d+)\.\s+(.*)$", line)
        if not m:
            if out and re.match(r"^\s+\S", line):  # its limits and counterexample belong to it
                out[-1].body += "\n" + line.strip()
            continue
        num, body = m.group(1), m.group(2).strip()
        cites = W.CITE.findall(body)
        title_m = re.match(r"^\*\*([^*]+)\*\*", body)
        title = title_m.group(1).rstrip(".") if title_m else f"Principle {num}"
        out.append(
            BrainObject(
                id=f"wisdom:{num}",
                kind="wisdom",
                title=title,
                body=body,
                source=str(path),
                status="active",
                entry_type="wisdom",
                tasks=["global"],
                citations=cites,
            )
        )
    return out


def playbook_slug(heading: str) -> str:
    return re.sub(r"[^a-z0-9-]+", "-", heading.lower()).strip("-")


def playbook_blocks(text: str):
    """Yield the zero-based line number and exact text, including indented continuations."""
    lines = text.splitlines(keepends=True)
    i = 0
    while i < len(lines):
        start = i
        i += 1
        if lines[start].strip() and not lines[start].startswith("#"):
            # Keep a blank inside a bullet, but leave spacing between bullets alone.
            j = i
            while j < len(lines) and (not lines[j].strip() or lines[j].startswith((" ", "\t"))):
                if lines[j].strip():
                    i = j + 1
                j += 1
        yield start, "".join(lines[start:i])


def _parse_playbooks_text(txt: str, source: str) -> list[BrainObject]:
    out: list[BrainObject] = []
    parts = re.split(r"(?m)^(?=## )", txt)
    for part in parts[1:]:
        lines = part.splitlines()
        heading = lines[0][3:].strip()
        slug = playbook_slug(heading)
        body = "\n".join(l for l in lines[1:] if l.strip())
        if not body:
            continue
        cites = W.CITE.findall(body)
        out.append(
            BrainObject(
                id=f"playbook:{slug}",
                kind="playbook",
                title=f"Playbook: {heading}",
                body=body,
                source=source,
                status="active",
                entry_type="playbook",
                tasks=[slug],
                citations=cites,
            )
        )
    return out


_OVERRULES = re.compile(r"\boverrules:\s*([^)]*)", re.I)


def _overruled(text: str) -> set[str]:
    return {eid for group in _OVERRULES.findall(text) for eid in W.CITE.findall(group)}


def playbook_ids(line: str) -> list[str]:
    """Include bare citations in old bullets, without treating an overrule as support."""
    return W.CITE.findall(_OVERRULES.sub("", line))


def playbook_issue(line: str, sources: dict[str, BrainObject]) -> str:
    """Personal topics travel everywhere. Check the whole line, including older bare citations."""
    evidence = _OVERRULES.sub("", line)
    for group in re.findall(r"\(from:\s*([^);]*)", evidence, re.I):
        if not all(W.CITE.fullmatch(eid.strip()) for eid in group.split(",")):
            return "unrecognised source list"
    ids = playbook_ids(line)
    if not ids and _OVERRULES.search(line):
        return "an overrule needs its own evidence"
    if any(eid not in sources for eid in ids):
        return "every source must be a unique, active global case"
    return ""  # Plain, uncited legacy notes have no case to expand.


def playbook_sources(brain: Path) -> dict[str, BrainObject]:
    """Only unambiguous global cases can support a personal playbook line."""
    log, wisdom, book = brain / "log.md", brain / "WISDOM.md", brain / "playbooks.md"
    if not log.is_file():
        return {}
    entries = _parse_log_file(log, require_meta=True, allow_legacy=True)
    counts = Counter(o.id for o in entries)
    retired = {eid for o in entries for eid in o.citations}
    if wisdom.is_file():
        retired.update(_overruled(wisdom.read_text(encoding="utf-8")))
    active = {o.id: o for o in entries if o.status == "active" and o.scope == "global"
              and counts[o.id] == 1 and o.id not in retired}
    if book.is_file():
        # An ineligible line cannot retire another line's evidence.
        for _, line in playbook_blocks(book.read_text(encoding="utf-8", errors="replace")):
            if _OVERRULES.search(line) and not playbook_issue(line, active):
                retired.update(_overruled(line))
    return {eid: o for eid, o in active.items() if eid not in retired}


def _parse_playbooks_file(path: Path, *, warnings: list[str] | None = None) -> list[BrainObject]:
    """Filter the personal file only. Repository playbooks use their own trust and scope rules."""
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8", errors="replace")
    if not re.search(r"(?m)^## ", text):
        return []
    sources = playbook_sources(path.parent)
    kept = []
    for n, line in playbook_blocks(text):
        if line.startswith("## "):
            kept.append(line)
        elif kept:
            issue = playbook_issue(line, sources)
            if not issue:
                kept.append(line)
            elif warnings is not None:
                warnings.append(f"playbooks.md:{n + 1}: line withheld, {issue}")
    return _parse_playbooks_text("".join(kept), str(path))


def playbook_warnings(brain: Path) -> list[str]:
    """Give the local reviewer line numbers without repeating withheld content."""
    warnings: list[str] = []
    _parse_playbooks_file(brain / "playbooks.md", warnings=warnings)
    return warnings


def _parse_log_file(path: Path, *, require_meta: bool = False, allow_legacy: bool = False) -> list[BrainObject]:
    txt = path.read_text(encoding="utf-8")
    ents = W.entries(txt)
    heads = W.known_ids(txt)
    imp = W.implicit_superseded(ents, heads)
    out: list[BrainObject] = []
    for eid, _, lines in ents:
        if not eid:
            continue
        # A legacy heading can follow a current case. Its fields belong to a separate entry.
        lines = lines[:next((i for i, line in enumerate(lines) if line.startswith("## ")), len(lines))]
        m = W.meta(lines) or {}
        explicit = m.get("status", "")
        is_sup = explicit == "superseded" or (eid in imp and not explicit)
        status = "superseded" if is_sup else (explicit or "active")
        if require_meta:
            meta = [line for line in lines if line.startswith("meta: ")]
            # A new scoped entry must not change the meaning of an older one.
            # Accept only a complete old record. Empty or malformed scope fields are ambiguous.
            fields = meta[0] if len(meta) == 1 else ""
            scopes = re.findall(r"\b(?:scope|project|workspace)\s*:", fields, re.I)
            scoped = len(scopes) == 1 and any(m.get(k) for k in ("scope", "project", "workspace"))
            legacy_keys = {"type", "task", "lanes", "tags", "people", "status"}
            legacy = (allow_legacy and not scopes and m.keys() - {"money"} == legacy_keys
                      and all(m.values()) and len(fields.split(" · ")) == len(m))
            if not explicit or not (scoped or legacy):
                status = "invalid"
        head_line = lines[0][4:]
        _, _, headline = head_line.partition(" · ")
        split_list = lambda v: [x.strip() for x in (v or "").split(",") if x.strip() and x.strip() != "—"]
        tasks = split_list(m.get("task"))
        lanes = split_list(m.get("lanes"))
        tags = split_list(m.get("tags"))
        sups = W.supersedes(lines)
        scope = (m.get("scope") or m.get("project") or m.get("workspace") or "global").strip() or "global"
        body_lines = [l for l in lines[1:] if not l.startswith(("meta: ", "by: ", "via: "))]
        out.append(
            BrainObject(
                id=eid,
                kind="log",
                title=headline.strip() or eid,
                body="\n".join(body_lines).strip(),
                source=str(path),
                date=eid[:10] if re.match(r"^\d{4}-\d{2}-\d{2}", eid) else "",
                status=status,
                entry_type=m.get("type", ""),
                tasks=tasks,
                lanes=lanes,
                tags=tags,
                citations=sups,
                scope=scope,
            )
        )
    return out


def _parse_skill_file(path: Path, root: Path) -> BrainObject:
    txt = path.read_text(encoding="utf-8")
    name = path.parent.name
    desc = ""
    if txt.startswith("---"):
        parts = txt.split("---", 2)
        if len(parts) >= 3:
            fm = parts[1]
            nm = re.search(r"^name:\s*(.+)$", fm, re.M)
            if nm:
                name = nm.group(1).strip().strip('"')
            dm = re.search(r"^description:\s*>-\n((?:\s+.+\n?)+)", fm, re.M)
            if dm:
                desc = " ".join(l.strip() for l in dm.group(1).splitlines())
            else:
                dm2 = re.search(r"^description:\s*(.+)$", fm, re.M)
                if dm2:
                    desc = dm2.group(1).strip()
            body = parts[2].strip()
        else:
            body = txt.strip()
    else:
        body = txt.strip()
    rel = path.relative_to(root).as_posix()
    full_body = f"{desc}\n\n{body}".strip() if desc else body
    return BrainObject(
        id=f"skill:{rel}",
        kind="skill",
        title=f"Skill: {name}",
        body=full_body,
        source=str(path),
        status="active",
        entry_type="skill",
        tags=[path.parent.name, path.parent.parent.name],
    )


def _parse_tool_file(path: Path, root: Path) -> BrainObject:
    txt = path.read_text(encoding="utf-8", errors="replace")
    rel = path.relative_to(root).as_posix()
    return BrainObject(
        id=f"tool:{rel}",
        kind="tool",
        title=f"Tool: {rel}",
        body="\n".join(txt.splitlines()[:60]),
        source=str(path),
        status="active",
        entry_type="tool",
        tags=["tool", path.stem],
    )


def _parse_index_clusters(path: Path) -> list[BrainObject]:
    """Parse '## See also' cross-lane cluster bullets from index.md."""
    txt = path.read_text(encoding="utf-8", errors="replace")
    out: list[BrainObject] = []
    in_see_also = False
    for line in txt.splitlines():
        if line.startswith("## "):
            in_see_also = line[3:].strip().lower().startswith("see also")
            continue
        if not in_see_also:
            continue
        s = line.strip()
        if not s.startswith("- "):
            continue
        body = s[2:].strip()
        if not body:
            continue
        m = re.match(r"^\*\*([^*]+)\*\*\s*:?\s*(.*)$", body)
        title = m.group(1).strip() if m else body[:60]
        rest = m.group(2).strip() if m else body
        slug = re.sub(r"[^a-z0-9-]+", "-", title.lower()).strip("-") or hashlib.sha1(body.encode()).hexdigest()[:8]
        cites = W.CITE.findall(body)
        out.append(
            BrainObject(
                id=f"cluster:{slug}",
                kind="cluster",
                title=f"Cluster: {title}",
                body=rest or body,
                source=str(path),
                status="active",
                entry_type="cluster",
                tags=["cluster", slug],
                citations=cites,
            )
        )
    return out


def _parse_open_loops_file(path: Path) -> list[BrainObject]:
    """Parse active rows under '## Live' in open-loops.md (skipping DONE / QUALIFIED OUT and '## Done')."""
    txt = path.read_text(encoding="utf-8", errors="replace")
    out: list[BrainObject] = []
    in_live = False
    for raw in txt.splitlines():
        line = raw.strip()
        if line.startswith("## "):
            in_live = line[3:].strip().lower() == "live"
            continue
        if not in_live or not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if not cells or all(not c or set(c) <= {"-", ":"} for c in cells):
            continue
        status = cells[0].upper()
        if not status or status in {"STATUS", "DONE", "QUALIFIED OUT"}:
            continue
        what = cells[1] if len(cells) > 1 else ""
        if not what:
            continue
        who_qty = cells[2] if len(cells) > 2 else ""
        note = cells[3] if len(cells) > 3 else ""
        next_act = cells[4] if len(cells) > 4 else ""
        named = cells[5] if len(cells) > 5 else ""
        bits = [f"[{status}] {what}"]
        if who_qty:
            bits.append(f"who/qty: {who_qty}")
        if note:
            bits.append(note)
        if next_act:
            bits.append(f"next: {next_act}")
        if named:
            bits.append(f"named: {named}")
        digest = hashlib.sha1(f"{status}|{what}".lower().encode("utf-8")).hexdigest()[:8]
        date_m = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", named)
        out.append(
            BrainObject(
                id=f"loop:{digest}",
                kind="loop",
                title=f"Loop [{status}]: {what[:80]}",
                body=" · ".join(bits),
                source=str(path),
                date=date_m.group(1) if date_m else "",
                status="active",
                entry_type="loop",
                tags=[status.lower(), "open-loop"],
            )
        )
    return out


def _parse_week_ahead_file(path: Path) -> list[BrainObject]:
    """Parse '## Pivots' and '## Programme' sections from week-ahead.md into compact horizon objects."""
    txt = path.read_text(encoding="utf-8", errors="replace")
    out: list[BrainObject] = []
    cur_heading: str | None = None
    cur_lines: list[str] = []

    def _flush() -> None:
        if not cur_heading or not cur_lines:
            return
        body = "\n".join(cur_lines).strip()
        if not body:
            return
        slug = re.sub(r"[^a-z0-9-]+", "-", cur_heading.lower()).strip("-") or "horizon"
        out.append(
            BrainObject(
                id=f"horizon:{slug}",
                kind="horizon",
                title=f"Week Ahead: {cur_heading}",
                body=body[:1200],
                source=str(path),
                status="active",
                entry_type="horizon",
                tags=["horizon", "week-ahead", slug],
            )
        )

    for raw in txt.splitlines():
        if raw.startswith("## "):
            _flush()
            heading = raw[3:].strip()
            low = heading.lower()
            if low.startswith("pivots") or low.startswith("programme"):
                cur_heading = heading
                cur_lines = []
            else:
                cur_heading = None
                cur_lines = []
            continue
        if cur_heading is not None:
            s = raw.strip()
            if s and not re.fullmatch(r"\|[\s\-:|]+\|", s):
                cur_lines.append(s)
    _flush()
    return out


def _parse_brief_file(path: Path, brain_dir: Path) -> BrainObject:
    """Parse a recent briefs/**/*.md artifact into a compact BrainObject."""
    txt = path.read_text(encoding="utf-8", errors="replace")
    rel = path.relative_to(brain_dir).as_posix()
    non_empty = [l.strip() for l in txt.splitlines() if l.strip()]
    title = path.stem
    for l in non_empty[:5]:
        if l.startswith("# "):
            title = l[2:].strip()
            break
    body = "\n".join(non_empty[:40])[:1500]
    dm = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", rel)
    return BrainObject(
        id=f"brief:{rel}",
        kind="brief",
        title=f"Brief: {title}",
        body=body,
        source=str(path),
        date=dm.group(1) if dm else "",
        status="active",
        entry_type="brief",
        tags=["brief", path.parent.name, path.stem],
    )


def _parse_people_db(people_db: Path) -> list[BrainObject]:
    """Read compact, email/phone/DNC-free entity cards from people.sqlite."""
    out: list[BrainObject] = []
    src = str(people_db)
    brain_dir = people_db.parent
    try:
        from . import people as _people
        from . import wisdoms as _wisdoms
    except Exception:  # pragma: no cover - defensive import fallback
        _people = None
        _wisdoms = None

    def _scrub_people(raw: object) -> str:
        txt = str(raw or "")
        if not txt:
            return ""
        if _wisdoms is not None:
            txt = _wisdoms.EMAIL_RE.sub("[REDACTED-EMAIL]", txt)
            txt = _wisdoms.PHONE_RE.sub("[REDACTED-PHONE]", txt)
        if _people is not None:
            txt = _people.scrub_dnc_text(brain_dir, txt)
        return txt

    try:
        conn = sqlite3.connect(f"file:{people_db.resolve()}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
    except sqlite3.Error:
        return out
    try:
        roles_by_person: dict[str, list[str]] = {}
        try:
            for r in conn.execute(
                "SELECT person_id, title, org_name FROM role WHERE is_current = 1 ORDER BY id DESC"
            ).fetchall():
                label = f"{r['title']} @ {r['org_name']}" if r["org_name"] else str(r["title"])
                roles_by_person.setdefault(str(r["person_id"]), []).append(_scrub_people(label))
        except sqlite3.OperationalError:
            pass

        pipe_by_entity: dict[str, tuple[str, str]] = {}
        try:
            for r in conn.execute("SELECT entity_id, stage, next_step FROM pipeline").fetchall():
                pipe_by_entity[str(r["entity_id"])] = (str(r["stage"] or ""), _scrub_people(r["next_step"] or ""))
        except sqlite3.OperationalError:
            pass

        last_touch: dict[str, tuple[str, str]] = {}
        try:
            for r in conn.execute(
                "SELECT person_id, touched_at, summary FROM touch ORDER BY touched_at DESC, id DESC"
            ).fetchall():
                pid = str(r["person_id"])
                if pid not in last_touch:
                    last_touch[pid] = (str(r["touched_at"] or ""), _scrub_people(r["summary"] or ""))
        except sqlite3.OperationalError:
            pass

        try:
            persons = conn.execute(
                "SELECT id, name, profile_url, headline, location, warmth, verify_status, notes "
                "FROM person WHERE deleted_at IS NULL AND merged_into IS NULL"
            ).fetchall()
        except sqlite3.OperationalError:
            persons = []

        for p in persons:
            pid = str(p["id"])
            name = str(p["name"] or "").strip()
            if not name:
                continue
            if _people is not None and _people.find_dnc_hits(brain_dir, f"{name}\n{p['profile_url'] or ''}"):
                continue
            bits: list[str] = [name]
            if roles_by_person.get(pid):
                bits.append(roles_by_person[pid][0])
            elif p["headline"]:
                bits.append(_scrub_people(p["headline"]))
            if p["location"]:
                bits.append(_scrub_people(p["location"]))
            bits.append(f"warmth {int(p['warmth'] or 0)}/3")
            stage, next_step = pipe_by_entity.get(pid, ("", ""))
            if stage:
                bits.append(f"stage: {stage}")
            if next_step:
                bits.append(f"next: {next_step}")
            t_at, t_sum = last_touch.get(pid, ("", ""))
            if t_sum:
                bits.append(f"last touch ({t_at}): {t_sum[:140]}")
            if p["notes"]:
                bits.append(_scrub_people(p["notes"])[:160])
            tags = ["people", "person"]
            if stage:
                tags.append(stage.lower())
            out.append(
                BrainObject(
                    id=f"people:{pid}",
                    kind="people",
                    title=f"Person: {name}",
                    body=" · ".join(bits),
                    source=src,
                    date=t_at[:10] if re.match(r"^\d{4}-\d{2}-\d{2}", t_at) else "",
                    status="active",
                    entry_type="person",
                    tags=tags,
                )
            )

        try:
            orgs = conn.execute(
                "SELECT id, name, sector, website, notes FROM org WHERE deleted_at IS NULL AND merged_into IS NULL"
            ).fetchall()
        except sqlite3.OperationalError:
            orgs = []
        for o in orgs:
            oid = str(o["id"])
            name = str(o["name"] or "").strip()
            if not name:
                continue
            bits = [name]
            if o["sector"]:
                bits.append(_scrub_people(o["sector"]))
            if o["website"]:
                bits.append(_scrub_people(o["website"]))
            if o["notes"]:
                bits.append(_scrub_people(o["notes"])[:160])
            tags = ["people", "org"]
            if o["sector"]:
                tags.append(str(o["sector"]).lower())
            out.append(
                BrainObject(
                    id=f"people:{oid}",
                    kind="people",
                    title=f"Org: {name}",
                    body=" · ".join(bits),
                    source=src,
                    status="active",
                    entry_type="org",
                    tags=tags,
                )
            )

        try:
            rooms = conn.execute(
                "SELECT id, name, starts_at, location, room_kind, door_status, notes FROM event_room"
            ).fetchall()
        except sqlite3.OperationalError:
            rooms = []
        for r in rooms:
            rid = str(r["id"])
            name = str(r["name"] or "").strip()
            if not name:
                continue
            bits = [name]
            if r["starts_at"]:
                bits.append(str(r["starts_at"]))
            if r["location"]:
                bits.append(_scrub_people(r["location"]))
            if r["room_kind"]:
                bits.append(str(r["room_kind"]))
            if r["door_status"]:
                bits.append(f"door: {r['door_status']}")
            if r["notes"]:
                bits.append(_scrub_people(r["notes"])[:160])
            tags = ["people", "room"]
            if r["room_kind"]:
                tags.append(str(r["room_kind"]).lower())
            starts = str(r["starts_at"] or "")
            out.append(
                BrainObject(
                    id=f"people:{rid}",
                    kind="people",
                    title=f"Room: {name}",
                    body=" · ".join(bits),
                    source=src,
                    date=starts[:10] if re.match(r"^\d{4}-\d{2}-\d{2}", starts) else "",
                    status="active",
                    entry_type="event_room",
                    tags=tags,
                )
            )
    except sqlite3.Error:
        return out
    finally:
        conn.close()
    return out


def sync_from_brain(
    store: SQLiteFTSStore,
    brain_dir: Path,
    *,
    skill_dirs: list[Path] | None = None,
    tool_dirs: list[Path] | None = None,
    disabled_skills: set[str] | list[str] | tuple[str, ...] | None = None,
) -> dict[str, int]:
    """Incrementally index WISDOM.md, playbooks.md, log.md, index.md clusters, open-loops, week-ahead, briefs, people, skills, and tools."""
    brain_dir = brain_dir.resolve()  # it may be reached through a link, as /var is on a Mac
    skill_dirs = [d.resolve() for d in skill_dirs or ()]
    tool_dirs = [d.resolve() for d in tool_dirs or ()]
    disabled_norm = {str(d).removeprefix("khudi-").strip() for d in (disabled_skills or ()) if str(d).strip()}
    files: list[tuple[Path, str, Path]] = []
    for fname, fkind in (
        ("WISDOM.md", "wisdom"),
        ("log.md", "log"),
        ("playbooks.md", "playbook"),  # depends on both of the above
        ("index.md", "cluster"),
        ("open-loops.md", "loop"),
        ("week-ahead.md", "horizon"),
    ):
        p = brain_dir / fname
        if p.exists():
            files.append((p, fkind, brain_dir))

    briefs_dir = brain_dir / "briefs"
    if briefs_dir.is_dir():
        brief_paths = sorted(
            (bp for bp in briefs_dir.rglob("*.md") if bp.is_file()),
            key=lambda p: (p.stat().st_mtime_ns, str(p)),
            reverse=True,
        )[:20]
        for bp in brief_paths:
            files.append((bp, "brief", brain_dir))

    all_skill_roots: list[Path] = []
    if (brain_dir / "skills").is_dir():
        all_skill_roots.append(brain_dir / "skills")
    if skill_dirs:
        all_skill_roots.extend(d for d in skill_dirs if d.is_dir())
    seen_skill_names: set[str] = set()
    for sroot in all_skill_roots:
        for sname, folder in _skills_in(sroot, deep=sroot != brain_dir / "skills").items():
            sp = folder / "SKILL.md"
            if sname in disabled_norm or sname in seen_skill_names:
                continue
            seen_skill_names.add(sname)
            files.append((sp, "skill", sroot))

    all_tool_roots: list[Path] = []
    if (brain_dir / "tools").is_dir():
        all_tool_roots.append(brain_dir / "tools")
    if tool_dirs:
        all_tool_roots.extend(d for d in tool_dirs if d.is_dir())
    for troot in all_tool_roots:
        for tp in sorted(troot.rglob("*")):
            if not tp.is_file():
                continue
            if "__pycache__" in tp.parts or tp.suffix in (".pyc", ".sqlite", ".db", ".lock"):
                continue
            if tp.suffix in (".py", ".sh", ".md", ".sql", ".js") or os.access(tp, os.X_OK):
                files.append((tp, "tool", troot))

    people_db = brain_dir / "people.sqlite"
    has_people = people_db.is_file()

    existing_meta = {
        row["source"]: (row["sha256"], row["mtime_ns"])
        for row in store.conn.execute("SELECT source, sha256, mtime_ns FROM sources_meta").fetchall()
    }
    live_sources = {str(p) for p, _, _ in files}
    if has_people:
        live_sources.add(str(people_db))
    removed = 0
    for stale in set(existing_meta) - live_sources:
        store.delete_by_source(stale)
        removed += 1

    updated = 0
    total_objs = 0
    evidence = hashlib.sha256(b"personal-playbook-v1")
    for path, fkind, root in files:
        src = str(path)
        st = path.stat()
        prev = existing_meta.get(src)
        if prev and prev[1] == st.st_mtime_ns and fkind not in ("log", "wisdom", "playbook"):
            continue
        digest = hashlib.sha256(path.read_bytes())
        if fkind in ("log", "wisdom"):
            evidence.update(fkind.encode() + digest.digest())
        elif fkind == "playbook":
            # A source edit or an upgrade can change which lines are safe without touching this file.
            digest.update(evidence.digest())
        sha = digest.hexdigest()
        if prev and prev[0] == sha:
            if prev[1] != st.st_mtime_ns:
                with store.conn:
                    store.conn.execute("UPDATE sources_meta SET mtime_ns = ? WHERE source = ?", (st.st_mtime_ns, src))
            continue

        # Re-parse and replace objects from this source
        store.delete_by_source(src)
        if fkind == "wisdom":
            objs = _parse_wisdom_file(path)
        elif fkind == "playbook":
            objs = _parse_playbooks_file(path)
        elif fkind == "log":
            objs = _parse_log_file(path)
        elif fkind == "cluster":
            objs = _parse_index_clusters(path)
        elif fkind == "loop":
            objs = _parse_open_loops_file(path)
        elif fkind == "horizon":
            objs = _parse_week_ahead_file(path)
        elif fkind == "brief":
            objs = [_parse_brief_file(path, root)]
        elif fkind == "skill":
            objs = [_parse_skill_file(path, root)]
        else:
            objs = [_parse_tool_file(path, root)]

        for obj in objs:
            store.upsert(obj)
        with store.conn:
            store.conn.execute(
                "INSERT OR REPLACE INTO sources_meta (source, sha256, mtime_ns) VALUES (?, ?, ?)",
                (src, sha, st.st_mtime_ns),
            )
        updated += 1
        total_objs += len(objs)

    if has_people:
        csrc = str(people_db)
        cst = people_db.stat()
        wal = brain_dir / "people.sqlite-wal"
        if wal.is_file():
            wst = wal.stat()
            wal_size = wst.st_size
            wal_mtime = wst.st_mtime_ns if wal_size > 0 else 0
        else:
            wal_mtime, wal_size = 0, 0
        fp = f"{cst.st_mtime_ns}:{cst.st_size}:{wal_mtime}:{wal_size}"
        max_mtime = max(cst.st_mtime_ns, wal_mtime)
        prev = existing_meta.get(csrc)
        if not prev or prev[0] != fp:
            store.delete_by_source(csrc)
            cobjs = _parse_people_db(people_db)
            for obj in cobjs:
                store.upsert(obj)
            with store.conn:
                store.conn.execute(
                    "INSERT OR REPLACE INTO sources_meta (source, sha256, mtime_ns) VALUES (?, ?, ?)",
                    (csrc, fp, max_mtime),
                )
            updated += 1
            total_objs += len(cobjs)

    return {"files_updated": updated, "files_removed": removed, "objects_indexed": total_objs}


def detect_workspace_scope(cwd: str | Path | None = None) -> str:
    """Detect active workspace scope ('repo/<name>' or 'dir/<name>') without failing."""
    try:
        cur = Path(cwd).expanduser().resolve() if cwd else Path.cwd().resolve()
    except OSError:
        return "global"
    if cur.is_file():
        cur = cur.parent
    for p in (cur, *cur.parents):
        dotgit = p / ".git"
        if (dotgit.is_dir() or dotgit.is_file()) and not dotgit.is_symlink():
            return f"repo/{p.name}"
    return f"dir/{cur.name}" if cur.name else "global"


def _earlier_reading(lines: list[str], *, where: str = "log.md") -> str:
    """A complete interpretation or a pointer. Never cut off a qualification or pick a side."""
    pointer = f"Check the earlier AI interpretation in {where}."
    readings = []
    in_reading = False
    for line in lines:
        if not line.strip():
            continue
        if in_reading and not re.match(r"^\*\*[^*]+:\*\*", line):
            return pointer  # A handwritten continuation could change the meaning.
        in_reading = line.startswith("**Read:**")
        if not in_reading:
            continue
        text = line.removeprefix("**Read:**").strip()
        label = re.match(r"^\*([^*]+)\*\s*", text)
        if label and W.READ_LABEL.search(label[1]):
            text = text[label.end():].strip()
        if text:
            readings.append(text)
    if not readings:
        return ""
    if len(readings) > 1 or len(readings[0]) > 240:
        return pointer
    return f"Earlier AI interpretation (tentative): {readings[0]}"


def _snippet(obj: BrainObject, brain_dir: Path | None) -> tuple[str, str, list[str]]:
    """Return observed evidence, indivisible guidance, then optional earlier AI notes."""
    if brain_dir and people_problem(brain_dir):
        return "Excerpt withheld until blocked contacts can be checked.", "", []
    # A later redaction cannot identify a clipped address, name or URL.
    body = hide_blocked(brain_dir, obj.body) if brain_dir else obj.body
    if obj.kind == "log":
        lines = body.splitlines()
        is_repo = obj.origin == "repo"
        where = f".khudi/cases/{obj.id}.md" if is_repo else "log.md"
        fields = _log_fields(body)
        guidance = " ".join(f"{name}: {fields[name]}" for name in ("Call", "Limits", "Counterexample")
                            if fields.get(name) and fields[name] != W.CASE_ONLY)

        def clip(text: str, n: int) -> str:
            return text if len(text) <= n else text[:n - 1].rstrip() + "…"

        if is_repo:
            if fields.get("Surface") and guidance:
                guidance = f"Surface: {fields['Surface']}. {guidance}"
            case = W.shared_case_evidence(lines)
            team_quote = case.get("team_quote", "")
            quote_author = case.get("quote_author", "")
            house_text = bool(case.get("house_text"))
            memo_text = case.get("memo_text", "")
            event = case["agent_did"] or case["context"]
            notes = [f"Earlier AI ({key.lower()}): {fields[key]}" for key in ("Next time", "Cause") if fields.get(key)]
            if reading := _earlier_reading(lines, where=where):
                notes.append(reading)
            if team_quote:
                tag = f"Quote ({quote_author})" if quote_author else "Quote"
                if event:
                    q = clip(team_quote, max(90, 185 - len(event)))
                    label = "Incident" if case["agent_did"] else "Context"
                    return f'{tag}: "{q}"  {label}: {clip(event, 185 - len(q))}', guidance, notes
                return f'{tag}: "{clip(team_quote, 200)}"', guidance, notes
            if memo_text and event:
                m = clip(memo_text, max(90, 185 - len(event)))
                label = "Incident" if case["agent_did"] else "Context"
                return f'Record: {m}  {label}: {clip(event, 185 - len(m))}', guidance, notes
            if memo_text:
                return f"Record: {clip(memo_text, 205)}", guidance, notes
            if event:
                label = "Incident" if case["agent_did"] else "Context"
                return f"{label}: {clip(event, 205)}", guidance, notes
            if house_text:
                return "", guidance, notes
        else:
            case = W.case_evidence(lines)
            words = case["user_quote"]
            event = case["agent_did"] or case["context"]
            if words:
                notes = [f"Earlier AI ({key.lower()}): {fields[key]}" for key in ("Next time", "Cause") if fields.get(key)]
                if reading := _earlier_reading(lines, where=where):
                    notes.append(reading)
                if event:
                    words = clip(words, max(95, 190 - len(event)))
                    label = "Agent record" if case["agent_did"] else "Context"
                    return f'User: "{words}"  {label}: {clip(event, 190 - len(words))}', guidance, notes
                return f'User: "{clip(words, 205)}"', guidance, notes
        # A personal memo or older quotation has no verified user voice to pair with a reading.
        if fields:
            memo = " ".join(line for line in lines if W.QUOTE.match(line) or
                            line.startswith(("**Memo text:**", "**Did:**", "**Context:**")))
            return memo, guidance, []
    if obj.kind in ("wisdom", "playbook"):
        body = re.sub(r"\s*\((?:from|overrules):[^)]*\)", "", body)
        return "", " ".join(body.split()), []
    text = " ".join(line.strip() for line in body.splitlines() if line.strip())
    return (text if len(text) <= 220 else text[:217].rstrip() + "..."), "", []


def format_context(
    hits: list[SearchHit],
    *,
    query: str = "",
    budget_bytes: int = 1536,
    scope: str | None = None,
    shown: list[str] | None = None,
    brain_dir: Path | None = None,
    header: str | None = None,
) -> str:
    """Render compact ~1.5 KB context block with exact IDs, scope badges, and citations."""
    scope_note = f", scope={scope}" if scope and scope != "global" else ""
    # The prompt is already in the conversation. Never spend the evidence budget echoing it.
    header_line = header if header is not None else f"Khudi recall (past evidence{scope_note}):\n"
    if not header_line.endswith("\n"):
        header_line += "\n"
    blocks: list[str] = [header_line]
    used = len(header_line.encode("utf-8"))
    notes_at = None

    for hit in hits:
        o = hit.obj
        meta_bits = [o.kind]
        if o.entry_type and o.entry_type != o.kind:
            meta_bits.append(o.entry_type)
        if o.scope and o.scope != "global":
            meta_bits.append(f"scope={o.scope}")
        if o.tasks:
            meta_bits.append("task=" + ",".join(o.tasks[:3]))
        if o.tags:
            meta_bits.append("tags=" + ",".join(o.tags[:4]))
        cites = f" (cites: {', '.join(o.citations[:4])})" if o.citations else ""
        cross_badge = (
            f" [other workspace: {o.scope} — verify applicability before applying]"
            if hit.cross_scope
            else ""
        )
        evidence, guidance, notes = _snippet(o, brain_dir)
        # The saved log title can be a clipped Call with the exception missing.
        title = "" if o.kind in ("log", "wisdom") else f"{o.title} "
        full = f"- [{o.id}] {title}({' · '.join(meta_bits)}){cites}{cross_badge}\n  "
        compact = f"- [{o.id}] ({o.kind}){cross_badge}\n  "
        snippet = "\n  ".join(filter(None, (evidence, guidance)))
        if not snippet:
            continue
        choices = [full + snippet, compact + snippet]
        if evidence and guidance:
            where = f".khudi/cases/{o.id}.md" if o.origin == "repo" else "log.md"
            choices.extend([compact + guidance, compact + evidence + f"\n  Check the full call in {where}."])
        entry = next((s + "\n" for s in choices if used + len(s.encode()) + 1 <= budget_bytes), "")
        if not entry:
            continue
        if notes_at is None and not hit.cross_scope and notes and entry.endswith(snippet + "\n"):
            notes_at = (len(blocks), notes)
        blocks.append(entry)
        used += len(entry.encode())
        if shown is not None:
            shown.append(o.id)
    if len(blocks) == 1:
        return "No active Khudi entries matched." if budget_bytes >= 32 else ""
    # Only one case gets AI notes, after every piece of evidence has had room.
    if notes_at:
        index, notes = notes_at
        for note in notes:
            extra = f"  {note}\n"
            if used + len(extra.encode()) <= budget_bytes:
                blocks[index] += extra
                used += len(extra.encode())
    return "".join(blocks).rstrip() + "\n"
