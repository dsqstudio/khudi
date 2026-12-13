"""Local-first relationship, organisation, room, and Social Capital Loop SQLite engine."""
from __future__ import annotations

import contextlib
import csv
import datetime
import difflib
import fcntl
import hashlib
import heapq
import html.parser
import json
import re
import sqlite3
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from pathlib import Path
from typing import Callable, Iterator

from .config import data_root

SCHEMA_PATH = data_root() / "packs" / "codex" / "schema.sql"
CONFIDENCE_MULT = {"confirmed": 1.0, "inferred": 1.3, "candidate": 1.6}
VALID_STAGES = {"catalogued", "warm", "met", "active", "paused", "outcome"}
DIRECT_STAGES = {"catalogued", "warm", "paused"}
BLOCKED_ENRICH_HOSTS = ("linkedin.com", "facebook.com", "instagram.com", "x.com", "twitter.com")
POLITE_UA = "KhudiCodex/0.3 (+https://github.com/dsqstudio/khudi)"


class CodexError(RuntimeError):
    """Raised when a Codex invariant, source requirement, or DNC gate fails."""


def codex_db_path(brain_dir: Path) -> Path:
    return brain_dir / "codex.sqlite"


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "item"


def _stable_id(prefix: str, key: str) -> str:
    digest = hashlib.sha1(key.strip().lower().encode("utf-8")).hexdigest()[:8]
    return f"{prefix}{digest}"


def _require_source(source: str) -> str:
    s = (source or "").strip()
    if not s:
        raise CodexError("every write requires a non-empty source (--source URL or --source user-said)")
    return s


@contextlib.contextmanager
def _write_conn(brain_dir: Path) -> Iterator[sqlite3.Connection]:
    """Acquire exclusive flock and yield an initialised WAL SQLite connection."""
    brain_dir.mkdir(parents=True, exist_ok=True)
    db = codex_db_path(brain_dir)
    if not db.exists():
        init_codex(brain_dir)
    lock_path = brain_dir / "codex.write.lock"
    with lock_path.open("a+", encoding="utf-8") as lockf:
        fcntl.flock(lockf.fileno(), fcntl.LOCK_EX)
        conn = sqlite3.connect(str(db), timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA busy_timeout = 15000")
        conn.execute("PRAGMA synchronous = NORMAL")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
            fcntl.flock(lockf.fileno(), fcntl.LOCK_UN)


def _read_conn(brain_dir: Path) -> sqlite3.Connection | None:
    db = codex_db_path(brain_dir)
    if not db.is_file():
        return None
    conn = sqlite3.connect(f"file:{db.resolve()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_codex(brain_dir: Path) -> Path:
    """Initialise brain/codex.sqlite cleanly from packs/codex/schema.sql."""
    brain_dir.mkdir(parents=True, exist_ok=True)
    db = codex_db_path(brain_dir)
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    lock_path = brain_dir / "codex.write.lock"
    with lock_path.open("a+", encoding="utf-8") as lockf:
        fcntl.flock(lockf.fileno(), fcntl.LOCK_EX)
        conn = sqlite3.connect(str(db), timeout=15.0)
        try:
            conn.executescript(schema_sql)
            conn.commit()
        finally:
            conn.close()
            fcntl.flock(lockf.fileno(), fcntl.LOCK_UN)
    return db


def dnc_hash_key(kind: str, value: str) -> str:
    k = kind.strip().lower()
    raw = value.strip()
    if k == "name":
        norm = " ".join(raw.lower().split())
    elif k == "profile_url":
        norm = raw.rstrip("/").lower()
    else:
        norm = raw.lower()
    return hashlib.sha256(f"codex-dnc:{k}:{norm}".encode("utf-8")).hexdigest()


def dnc_add(brain_dir: Path, *, kind: str, value: str, reason: str = "request") -> str:
    """Record a fail-closed hashed suppression token in dnc_hash."""
    if not value.strip():
        raise CodexError("dnc value must not be empty")
    h = dnc_hash_key(kind, value)
    with _write_conn(brain_dir) as conn:
        conn.execute(
            "INSERT OR IGNORE INTO dnc_hash (key_sha256, reason_code) VALUES (?, ?)",
            (h, reason),
        )
    return h


def dnc_check(brain_dir: Path, *, name: str = "", email: str = "", profile_url: str = "") -> bool:
    """Return True if any non-empty identifier matches dnc_hash."""
    checks: list[str] = []
    if name.strip():
        checks.append(dnc_hash_key("name", name))
    if email.strip():
        checks.append(dnc_hash_key("email", email))
    if profile_url.strip():
        checks.append(dnc_hash_key("profile_url", profile_url))
    if not checks:
        return False
    conn = _read_conn(brain_dir)
    if conn is None:
        return False
    try:
        placeholders = ",".join("?" for _ in checks)
        row = conn.execute(
            f"SELECT 1 FROM dnc_hash WHERE key_sha256 IN ({placeholders}) LIMIT 1",
            checks,
        ).fetchone()
        return row is not None
    finally:
        conn.close()


def _log_fact(
    conn: sqlite3.Connection,
    entity_id: str,
    field: str,
    value: str,
    source: str,
    confidence: str = "confirmed",
    origin: str = "manual",
) -> None:
    conn.execute(
        "INSERT INTO fact (entity_id, field, value, source_url, confidence, origin) VALUES (?, ?, ?, ?, ?, ?)",
        (entity_id, field, value, source, confidence, origin),
    )


def _log_history(
    conn: sqlite3.Connection,
    entity_kind: str,
    entity_id: str,
    op: str,
    before: dict | None,
    after: dict | None,
    actor: str,
) -> None:
    conn.execute(
        "INSERT INTO history (entity_kind, entity_id, op, before_json, after_json, actor) VALUES (?, ?, ?, ?, ?, ?)",
        (
            entity_kind,
            entity_id,
            op,
            json.dumps(before, sort_keys=True) if before is not None else None,
            json.dumps(after, sort_keys=True) if after is not None else None,
            actor,
        ),
    )


def _resolve_entity_in_conn(conn: sqlite3.Connection, query: str, *, kind: str | None = None) -> tuple[str, str, str]:
    q = query.strip()
    if q.lower() in {"self", "e_self"}:
        row = conn.execute("SELECT id, kind, name FROM entity WHERE id = 'e_self' AND deleted_at IS NULL").fetchone()
        if row:
            return row["id"], row["kind"], row["name"]
    clauses = ["deleted_at IS NULL", "(id = ? OR lower(name) = lower(?) OR lower(COALESCE(slug, '')) = lower(?))"]
    params: list[str] = [q, q, q]
    if kind:
        clauses.append("kind = ?")
        params.append(kind)
    rows = conn.execute(
        f"SELECT id, kind, name FROM entity WHERE {' AND '.join(clauses)} ORDER BY name ASC",
        params,
    ).fetchall()
    if not rows:
        alias_row = conn.execute(
            "SELECT e.id, e.kind, e.name FROM alias a JOIN entity e ON e.id = a.entity_id "
            "WHERE lower(a.alias_key) = lower(?) AND e.deleted_at IS NULL",
            (q,),
        ).fetchone()
        if alias_row:
            return alias_row["id"], alias_row["kind"], alias_row["name"]
        raise CodexError(f"entity not found: {query}")
    if len(rows) > 1:
        names = ", ".join(f"{r['name']} ({r['id']})" for r in rows[:5])
        raise CodexError(f"ambiguous entity '{query}': {names}")
    return rows[0]["id"], rows[0]["kind"], rows[0]["name"]


def add_org(
    brain_dir: Path,
    *,
    name: str,
    source: str,
    sector: str = "",
    website: str = "",
    notes: str = "",
    actor: str = "cli",
) -> str:
    src = _require_source(source)
    if not name.strip():
        raise CodexError("organisation name is required")
    oid = _stable_id("o_", name)
    with _write_conn(brain_dir) as conn:
        existing = conn.execute("SELECT id, name FROM org WHERE id = ? OR lower(name) = lower(?)", (oid, name.strip())).fetchone()
        if existing:
            oid = existing["id"]
            conn.execute(
                "UPDATE org SET sector = COALESCE(NULLIF(?, ''), sector), website = COALESCE(NULLIF(?, ''), website), "
                "notes = COALESCE(NULLIF(?, ''), notes), source_url = ?, deleted_at = NULL WHERE id = ?",
                (sector, website, notes, src, oid),
            )
            op = "update"
        else:
            conn.execute(
                "INSERT INTO org (id, name, sector, website, notes, source_url) VALUES (?, ?, ?, ?, ?, ?)",
                (oid, name.strip(), sector or None, website or None, notes or None, src),
            )
            op = "insert"
        _log_fact(conn, oid, "org", name.strip(), src)
        _log_history(conn, "org", oid, op, None, {"name": name.strip(), "sector": sector}, actor)
    return oid


def add_person(
    brain_dir: Path,
    *,
    name: str,
    source: str,
    headline: str = "",
    location: str = "",
    org: str = "",
    title: str = "",
    tier: str = "",
    warmth: int = 0,
    approachability: str | None = None,
    verify_status: str = "UNVERIFIED",
    profile_url: str = "",
    email: str = "",
    notes: str = "",
    actor: str = "cli",
) -> str:
    src = _require_source(source)
    clean_name = name.strip()
    if not clean_name:
        raise CodexError("person name is required")
    if verify_status not in {"VERIFIED", "UNVERIFIED", "STALE"}:
        raise CodexError(f"invalid verify_status: {verify_status}")
    if approachability is not None and approachability not in {"high", "med", "low"}:
        raise CodexError(f"invalid approachability: {approachability}")
    if dnc_check(brain_dir, name=clean_name, email=email, profile_url=profile_url):
        raise CodexError(f"refused: '{clean_name}' matches dnc_hash suppression registry")

    slug = _slugify(clean_name)
    key = profile_url.strip() or clean_name
    pid = _stable_id("p_", key)

    with _write_conn(brain_dir) as conn:
        existing = conn.execute(
            "SELECT id FROM person WHERE id = ? OR (profile_url IS NOT NULL AND profile_url = ?) OR lower(name) = lower(?)",
            (pid, profile_url.strip() or "__none__", clean_name),
        ).fetchone()
        if existing:
            pid = existing["id"]
            conn.execute(
                "UPDATE person SET headline = COALESCE(NULLIF(?, ''), headline), "
                "location = COALESCE(NULLIF(?, ''), location), tier = COALESCE(NULLIF(?, ''), tier), "
                "warmth = MAX(warmth, ?), approachability = COALESCE(?, approachability), "
                "verify_status = ?, profile_url = COALESCE(NULLIF(?, ''), profile_url), "
                "email = COALESCE(NULLIF(?, ''), email), notes = COALESCE(NULLIF(?, ''), notes), "
                "source_url = ?, deleted_at = NULL, updated_at = datetime('now') WHERE id = ?",
                (headline, location, tier, warmth, approachability, verify_status, profile_url, email, notes, src, pid),
            )
            op = "update"
        else:
            conn.execute(
                "INSERT INTO person (id, name, slug, profile_url, headline, location, tier, approachability, verify_status, warmth, email, notes, source_url) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    pid,
                    clean_name,
                    slug,
                    profile_url or None,
                    headline or None,
                    location or None,
                    tier or None,
                    approachability,
                    verify_status,
                    warmth,
                    email or None,
                    notes or None,
                    src,
                ),
            )
            op = "insert"

        _log_fact(conn, pid, "person", clean_name, src)
        if org.strip():
            oid = _stable_id("o_", org.strip())
            org_row = conn.execute("SELECT id FROM org WHERE id = ? OR lower(name) = lower(?)", (oid, org.strip())).fetchone()
            if org_row:
                oid = org_row["id"]
            else:
                conn.execute("INSERT INTO org (id, name, source_url) VALUES (?, ?, ?)", (oid, org.strip(), src))
            if title.strip():
                conn.execute(
                    "INSERT INTO role (person_id, org_id, org_name, title, is_current, source_url, confidence) VALUES (?, ?, ?, ?, 1, ?, 'confirmed')",
                    (pid, oid, org.strip(), title.strip(), src),
                )
            conn.execute(
                "INSERT OR REPLACE INTO edge (src_id, dst_id, edge_type, degree, confidence, source_url) VALUES (?, ?, 'role_at', 1, 'confirmed', ?)",
                (pid, oid, src),
            )
        _log_history(conn, "person", pid, op, None, {"name": clean_name, "org": org, "warmth": warmth}, actor)
    return pid


def add_room(
    brain_dir: Path,
    *,
    name: str,
    source: str,
    starts_at: str = "",
    location: str = "",
    room_kind: str = "professional",
    url: str = "",
    notes: str = "",
    actor: str = "cli",
) -> str:
    src = _require_source(source)
    if room_kind not in {"professional", "culture", "social", "academic"}:
        raise CodexError(f"invalid room_kind: {room_kind}")
    clean_name = name.strip()
    if not clean_name:
        raise CodexError("room name is required")
    rid = _stable_id("r_", f"{clean_name}|{starts_at.strip()}")
    with _write_conn(brain_dir) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO event_room (id, name, starts_at, location, room_kind, url, notes) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (rid, clean_name, starts_at or None, location or None, room_kind, url or None, notes or None),
        )
        _log_fact(conn, rid, "event_room", clean_name, src)
        _log_history(conn, "event_room", rid, "upsert", None, {"name": clean_name, "starts_at": starts_at}, actor)
    return rid


def add_edge(
    brain_dir: Path,
    *,
    src: str,
    dst: str,
    edge_type: str,
    source: str,
    degree: int = 1,
    confidence: str = "confirmed",
    actor: str = "cli",
) -> tuple[str, str]:
    src_url = _require_source(source)
    if confidence not in CONFIDENCE_MULT:
        raise CodexError(f"invalid confidence: {confidence}")
    with _write_conn(brain_dir) as conn:
        et = conn.execute("SELECT 1 FROM edge_type WHERE type = ?", (edge_type,)).fetchone()
        if not et:
            raise CodexError(f"unknown edge_type: {edge_type}")
        src_id, _, _ = _resolve_entity_in_conn(conn, src)
        dst_id, _, _ = _resolve_entity_in_conn(conn, dst)
        conn.execute(
            "INSERT OR REPLACE INTO edge (src_id, dst_id, edge_type, degree, confidence, source_url, deleted_at) "
            "VALUES (?, ?, ?, ?, ?, ?, NULL)",
            (src_id, dst_id, edge_type, max(1, degree), confidence, src_url),
        )
        _log_fact(conn, src_id, f"edge:{edge_type}", dst_id, src_url, confidence=confidence)
        _log_history(conn, "edge", f"{src_id}->{dst_id}", "upsert", None, {"type": edge_type}, actor)
    return src_id, dst_id


def log_touch(
    brain_dir: Path,
    *,
    person: str,
    channel: str,
    summary: str,
    source: str,
    touched_at: str | None = None,
    next_step: str = "",
    actor: str = "cli",
) -> int:
    src_ref = _require_source(source)
    when = touched_at or datetime.date.today().isoformat()
    with _write_conn(brain_dir) as conn:
        pid, kind, _ = _resolve_entity_in_conn(conn, person, kind="person")
        if pid == "e_self" or kind != "person":
            raise CodexError("touch target must be a person")
        cur = conn.execute(
            "INSERT INTO touch (person_id, touched_at, channel, summary, next_step, source_ref) VALUES (?, ?, ?, ?, ?, ?)",
            (pid, when, channel.strip(), summary.strip(), next_step or None, src_ref),
        )
        conn.execute("UPDATE person SET warmth = MAX(warmth, 1), updated_at = datetime('now') WHERE id = ?", (pid,))
        _log_fact(conn, pid, "touch", f"{channel}: {summary.strip()}", src_ref)
        _log_history(conn, "touch", str(cur.lastrowid), "insert", None, {"person_id": pid, "channel": channel}, actor)
        return int(cur.lastrowid)


def set_stage(
    brain_dir: Path,
    *,
    person: str,
    stage: str,
    source: str,
    next_step: str = "",
    due_date: str = "",
    confirm: bool = False,
    actor: str = "cli",
) -> dict:
    src_ref = _require_source(source)
    if stage not in VALID_STAGES:
        raise CodexError(f"invalid stage '{stage}'; expected one of {sorted(VALID_STAGES)}")
    with _write_conn(brain_dir) as conn:
        pid, _, pname = _resolve_entity_in_conn(conn, person, kind="person")
        status = "confirmed" if (confirm or stage in DIRECT_STAGES) else "candidate"
        cur = conn.execute(
            "INSERT INTO pipeline_history (entity_id, stage, status, source_ref) VALUES (?, ?, ?, ?)",
            (pid, stage, status, src_ref),
        )
        if status == "confirmed":
            conn.execute(
                "INSERT INTO pipeline (entity_id, stage, next_step, due_date, updated_at) VALUES (?, ?, ?, ?, datetime('now')) "
                "ON CONFLICT(entity_id) DO UPDATE SET stage = excluded.stage, "
                "next_step = COALESCE(NULLIF(excluded.next_step, ''), pipeline.next_step), "
                "due_date = COALESCE(NULLIF(excluded.due_date, ''), pipeline.due_date), updated_at = datetime('now')",
                (pid, stage, next_step or None, due_date or None),
            )
        else:
            # Store next_step / due_date on existing pipeline row without advancing stage yet
            conn.execute(
                "INSERT INTO pipeline (entity_id, stage, next_step, due_date, updated_at) VALUES (?, 'catalogued', ?, ?, datetime('now')) "
                "ON CONFLICT(entity_id) DO UPDATE SET "
                "next_step = COALESCE(NULLIF(excluded.next_step, ''), pipeline.next_step), "
                "due_date = COALESCE(NULLIF(excluded.due_date, ''), pipeline.due_date), updated_at = datetime('now')",
                (pid, next_step or None, due_date or None),
            )
        _log_fact(conn, pid, f"stage:{status}", stage, src_ref)
        _log_history(conn, "pipeline", pid, f"stage_{status}", None, {"stage": stage, "hist_id": cur.lastrowid}, actor)
        return {"entity_id": pid, "name": pname, "stage": stage, "status": status, "hist_id": int(cur.lastrowid)}


def confirm_stage(brain_dir: Path, hist_id: int, *, source: str, actor: str = "cli") -> dict:
    src_ref = _require_source(source)
    with _write_conn(brain_dir) as conn:
        row = conn.execute("SELECT id, entity_id, stage, status FROM pipeline_history WHERE id = ?", (hist_id,)).fetchone()
        if not row:
            raise CodexError(f"pipeline_history row {hist_id} not found")
        conn.execute("UPDATE pipeline_history SET status = 'confirmed', source_ref = ? WHERE id = ?", (src_ref, hist_id))
        conn.execute(
            "INSERT INTO pipeline (entity_id, stage, updated_at) VALUES (?, ?, datetime('now')) "
            "ON CONFLICT(entity_id) DO UPDATE SET stage = excluded.stage, updated_at = datetime('now')",
            (row["entity_id"], row["stage"]),
        )
        _log_history(conn, "pipeline", row["entity_id"], "stage_confirm", None, {"hist_id": hist_id, "stage": row["stage"]}, actor)
        return {"hist_id": hist_id, "entity_id": row["entity_id"], "stage": row["stage"], "status": "confirmed"}


def forget_person(brain_dir: Path, query: str, *, reason: str = "request", actor: str = "cli") -> dict:
    """Hard-delete a person + all plaintext facts/edges/touches and record fail-closed DNC hashes."""
    with _write_conn(brain_dir) as conn:
        pid, _, pname = _resolve_entity_in_conn(conn, query, kind="person")
        if pid == "e_self":
            raise CodexError("refused: cannot forget e_self")
        prow = conn.execute("SELECT name, email, profile_url FROM person WHERE id = ?", (pid,)).fetchone()
        hashes: list[str] = []
        if prow:
            for k, v in (("name", prow["name"] or ""), ("email", prow["email"] or ""), ("profile_url", prow["profile_url"] or "")):
                if v.strip():
                    h = dnc_hash_key(k, v)
                    hashes.append(h)
                    conn.execute("INSERT OR IGNORE INTO dnc_hash (key_sha256, reason_code) VALUES (?, ?)", (h, reason))

        conn.execute("PRAGMA secure_delete = ON")
        for sql in (
            "DELETE FROM touch WHERE person_id = ?",
            "DELETE FROM role WHERE person_id = ?",
            "DELETE FROM signal WHERE entity_id = ?",
            "DELETE FROM fact WHERE entity_id = ?",
            "DELETE FROM pipeline WHERE entity_id = ?",
            "DELETE FROM pipeline_history WHERE entity_id = ?",
            "DELETE FROM merge_queue WHERE left_id = ? OR right_id = ?",
            "DELETE FROM alias WHERE entity_id = ?",
            "DELETE FROM edge WHERE src_id = ? OR dst_id = ?",
            "DELETE FROM person WHERE id = ?",
            "DELETE FROM entity WHERE id = ?",
        ):
            params = (pid, pid) if sql.count("?") == 2 else (pid,)
            conn.execute(sql, params)
        tombstone = hashlib.sha256(f"forget:{pid}:{pname}".encode("utf-8")).hexdigest()[:16]
        _log_history(conn, "person", f"tombstone:{tombstone}", "forget", None, {"reason": reason, "dnc_count": len(hashes)}, actor)
        return {"forgotten": pname, "tombstone": tombstone, "dnc_hashes": len(hashes)}


def _build_adj(conn: sqlite3.Connection) -> tuple[dict[str, str], dict[str, list[dict]]]:
    nodes = {
        r["id"]: r["name"]
        for r in conn.execute("SELECT id, name FROM entity WHERE deleted_at IS NULL").fetchall()
    }
    adj: dict[str, list[dict]] = {}
    rows = conn.execute(
        "SELECT e.src_id, e.dst_id, e.edge_type, e.degree, e.confidence, e.source_url, COALESCE(et.weight, 2.0) AS base_w "
        "FROM edge e LEFT JOIN edge_type et ON et.type = e.edge_type "
        "WHERE e.deleted_at IS NULL AND e.edge_type != 'member_of'"
    ).fetchall()
    for r in rows:
        if r["src_id"] not in nodes or r["dst_id"] not in nodes:
            continue
        cost = float(r["base_w"]) * max(1, int(r["degree"] or 1)) * CONFIDENCE_MULT.get(r["confidence"], 1.3)
        info = {
            "edge_type": r["edge_type"],
            "confidence": r["confidence"],
            "source_url": r["source_url"],
            "cost": cost,
        }
        adj.setdefault(r["src_id"], []).append({**info, "to": r["dst_id"]})
        adj.setdefault(r["dst_id"], []).append({**info, "to": r["src_id"]})
    return nodes, adj


def _dijkstra_paths(
    nodes: dict[str, str],
    adj: dict[str, list[dict]],
    start_id: str,
    target_id: str,
    *,
    max_depth: int = 4,
    max_paths: int = 3,
) -> list[dict]:
    if start_id == target_id or start_id not in nodes or target_id not in nodes:
        return []
    pq: list[tuple[float, str, tuple[str, ...], tuple[dict, ...]]] = [(0.0, start_id, (start_id,), ())]
    visits: dict[str, int] = {}
    results: list[dict] = []
    seen_via: set[tuple[str, ...]] = set()

    while pq and len(results) < max_paths:
        cost, cur, path_ids, hops = heapq.heappop(pq)
        if cur == target_id:
            sig = tuple(path_ids[1:-1])
            if sig not in seen_via:
                seen_via.add(sig)
                results.append({"cost": round(cost, 2), "hops": list(hops)})
            continue
        cnt = visits.get(cur, 0)
        if cnt >= max_paths * 2:
            continue
        visits[cur] = cnt + 1
        if len(hops) >= max_depth:
            continue
        for e in adj.get(cur, ()):
            nxt = e["to"]
            if nxt in path_ids:
                continue
            hop = {
                "from_id": cur,
                "from_name": nodes[cur],
                "to_id": nxt,
                "to_name": nodes[nxt],
                "edge_type": e["edge_type"],
                "confidence": e["confidence"],
                "source_url": e["source_url"],
                "cost": round(e["cost"], 2),
            }
            heapq.heappush(pq, (cost + e["cost"], nxt, (*path_ids, nxt), (*hops, hop)))
    return results


def shortest_paths(
    brain_dir: Path,
    target: str,
    *,
    start: str = "e_self",
    max_depth: int = 4,
    max_paths: int = 3,
) -> list[dict]:
    """Compute top weighted warm-intro paths between start (default e_self) and target."""
    conn = _read_conn(brain_dir)
    if conn is None:
        return []
    try:
        start_id, _, _ = _resolve_entity_in_conn(conn, start)
        target_id, _, _ = _resolve_entity_in_conn(conn, target)
        nodes, adj = _build_adj(conn)
        return _dijkstra_paths(nodes, adj, start_id, target_id, max_depth=max_depth, max_paths=max_paths)
    finally:
        conn.close()


def find_gaps(brain_dir: Path, *, max_depth: int = 4) -> list[dict]:
    """Return active people with no warm-intro path from e_self within max_depth."""
    conn = _read_conn(brain_dir)
    if conn is None:
        return []
    try:
        nodes, adj = _build_adj(conn)
        people = conn.execute(
            "SELECT id, name, headline, location, tier, warmth, verify_status FROM person "
            "WHERE deleted_at IS NULL ORDER BY warmth DESC, name ASC"
        ).fetchall()
        gaps: list[dict] = []
        for p in people:
            if not _dijkstra_paths(nodes, adj, "e_self", p["id"], max_depth=max_depth, max_paths=1):
                gaps.append(
                    {
                        "id": p["id"],
                        "name": p["name"],
                        "headline": p["headline"] or "",
                        "location": p["location"] or "",
                        "tier": p["tier"] or "",
                        "warmth": p["warmth"],
                        "missing": "no warm path from Self",
                    }
                )
        return gaps
    finally:
        conn.close()


def person_brief(brain_dir: Path, query: str) -> dict:
    """Return a source-cited one-page brief for a person."""
    conn = _read_conn(brain_dir)
    if conn is None:
        raise CodexError("codex.sqlite not initialised yet")
    try:
        pid, kind, _ = _resolve_entity_in_conn(conn, query, kind="person")
        if pid == "e_self" or kind != "person":
            raise CodexError(f"not a person card: {query}")
        prow = dict(
            conn.execute(
                "SELECT id, name, slug, profile_url, headline, location, tier, approachability, verify_status, warmth, notes, source_url "
                "FROM person WHERE id = ? AND deleted_at IS NULL",
                (pid,),
            ).fetchone()
        )
        roles = [dict(r) for r in conn.execute("SELECT org_name, title, is_current, source_url FROM role WHERE person_id = ? ORDER BY is_current DESC, id DESC", (pid,)).fetchall()]
        touches = [dict(r) for r in conn.execute("SELECT touched_at, channel, summary, next_step, source_ref FROM touch WHERE person_id = ? ORDER BY touched_at DESC, id DESC LIMIT 10", (pid,)).fetchall()]
        signals = [dict(r) for r in conn.execute("SELECT kind, summary, source_url, observed_at FROM signal WHERE entity_id = ? ORDER BY observed_at DESC LIMIT 10", (pid,)).fetchall()]
        pip_row = conn.execute("SELECT stage, next_step, due_date, updated_at FROM pipeline WHERE entity_id = ?", (pid,)).fetchone()
        nodes, adj = _build_adj(conn)
        paths = _dijkstra_paths(nodes, adj, "e_self", pid, max_depth=4, max_paths=3)
        return {
            "person": prow,
            "roles": roles,
            "touches": touches,
            "signals": signals,
            "pipeline": dict(pip_row) if pip_row else None,
            "intro_paths": paths,
        }
    finally:
        conn.close()


def export_codex_snapshot(brain_dir: Path) -> dict:
    """Read brain/codex.sqlite in read-only mode for the 6-tab Codex Web UI (never exposes emails or DNC)."""
    conn = _read_conn(brain_dir)
    if conn is None:
        return {
            "present": False,
            "counts": {},
            "people": [],
            "orgs": [],
            "rooms": [],
            "touches": [],
            "pipeline": [],
            "pending_stages": [],
            "intros": [],
            "gaps": [],
        }
    try:
        nodes, adj = _build_adj(conn)
        people_rows = conn.execute(
            "SELECT p.id, p.name, p.headline, p.location, p.tier, p.approachability, p.warmth, p.verify_status, "
            "p.source_url, COALESCE(pl.stage, 'catalogued') AS stage, pl.next_step, pl.due_date "
            "FROM person p LEFT JOIN pipeline pl ON pl.entity_id = p.id "
            "WHERE p.deleted_at IS NULL ORDER BY p.warmth DESC, p.name ASC LIMIT 250"
        ).fetchall()
        people: list[dict] = []
        intros: list[dict] = []
        gaps: list[dict] = []
        for r in people_rows:
            item = dict(r)
            paths = _dijkstra_paths(nodes, adj, "e_self", r["id"], max_depth=4, max_paths=2)
            item["best_path"] = paths[0] if paths else None
            people.append(item)
            if paths:
                intros.append({"id": r["id"], "name": r["name"], "headline": r["headline"] or "", "paths": paths})
            else:
                gaps.append({"id": r["id"], "name": r["name"], "headline": r["headline"] or "", "warmth": r["warmth"]})

        orgs = [
            dict(r)
            for r in conn.execute(
                "SELECT id, name, sector, website, source_url FROM org WHERE deleted_at IS NULL ORDER BY name ASC LIMIT 200"
            ).fetchall()
        ]
        rooms = [
            dict(r)
            for r in conn.execute(
                "SELECT id, name, starts_at, location, room_kind, url FROM event_room "
                "ORDER BY COALESCE(starts_at, '') DESC, name ASC LIMIT 150"
            ).fetchall()
        ]
        touches = [
            dict(r)
            for r in conn.execute(
                "SELECT t.touched_at, p.name AS person_name, t.channel, t.summary, t.next_step, t.source_ref "
                "FROM touch t JOIN person p ON p.id = t.person_id "
                "WHERE p.deleted_at IS NULL ORDER BY t.touched_at DESC, t.id DESC LIMIT 150"
            ).fetchall()
        ]
        pending_stages = [
            dict(r)
            for r in conn.execute(
                "SELECT ph.id, e.name, ph.stage, ph.source_ref, ph.recorded_at "
                "FROM pipeline_history ph JOIN entity e ON e.id = ph.entity_id "
                "WHERE ph.status = 'candidate' AND e.deleted_at IS NULL ORDER BY ph.recorded_at DESC LIMIT 100"
            ).fetchall()
        ]
        merge_q = [
            dict(r)
            for r in conn.execute(
                "SELECT mq.id, mq.left_id, el.name AS left_name, mq.right_id, er.name AS right_name, "
                "mq.score, mq.reason, mq.status "
                "FROM merge_queue mq JOIN entity el ON el.id = mq.left_id JOIN entity er ON er.id = mq.right_id "
                "WHERE mq.status = 'open' AND el.deleted_at IS NULL AND er.deleted_at IS NULL "
                "ORDER BY mq.score DESC, mq.id ASC LIMIT 100"
            ).fetchall()
        ]
        pipeline = [
            dict(r)
            for r in conn.execute(
                "SELECT pl.entity_id, e.name, pl.stage, pl.next_step, pl.due_date, pl.updated_at "
                "FROM pipeline pl JOIN entity e ON e.id = pl.entity_id "
                "WHERE e.deleted_at IS NULL ORDER BY COALESCE(pl.due_date, '9999-99-99') ASC, e.name ASC LIMIT 200"
            ).fetchall()
        ]
        edge_count = conn.execute("SELECT COUNT(*) FROM edge WHERE deleted_at IS NULL").fetchone()[0]
        dnc_count = conn.execute("SELECT COUNT(*) FROM dnc_hash").fetchone()[0]
        counts = {
            "people": len(people),
            "orgs": len(orgs),
            "rooms": len(rooms),
            "edges": edge_count,
            "touches": len(touches),
            "intros": len(intros),
            "gaps": len(gaps),
            "pending_stages": len(pending_stages),
            "merge_queue": len(merge_q),
            "dnc_hashes": dnc_count,
        }
        return {
            "present": True,
            "counts": counts,
            "people": people,
            "orgs": orgs,
            "rooms": rooms,
            "touches": touches,
            "pipeline": pipeline,
            "pending_stages": pending_stages,
            "merge_queue": merge_q,
            "intros": intros,
            "gaps": gaps,
        }
    finally:
        conn.close()


def export_social_loop(brain_dir: Path) -> dict:
    """Summarise Warmth -> Proof -> Bridge -> Option -> Win across the local Codex graph."""
    snap = export_codex_snapshot(brain_dir)
    if not snap.get("present"):
        return {"present": False, "stages": {}, "warming": [], "bridges": [], "options": [], "wins": []}
    people = snap["people"]
    warming = [p for p in people if int(p.get("warmth") or 0) >= 2]
    bridges = snap["intros"]
    options = snap["rooms"]
    wins = [p for p in snap["pipeline"] if p.get("stage") in {"active", "outcome"}]
    return {
        "present": True,
        "stages": {
            "warmth": len(warming),
            "touches": snap["counts"].get("touches", 0),
            "bridge": len(bridges),
            "option": len(options),
            "win": len(wins),
        },
        "warming": warming[:40],
        "bridges": bridges[:40],
        "options": options[:40],
        "wins": wins[:40],
        "recent_touches": snap["touches"][:30],
    }


class _MetaHTMLParser(html.parser.HTMLParser):
    """Extract <title> and <meta name/property='description|og:description'> cleanly."""

    def __init__(self) -> None:
        super().__init__()
        self._in_title = False
        self.title_parts: list[str] = []
        self.description = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t == "title":
            self._in_title = True
        elif t == "meta" and not self.description:
            amap = {k.lower(): (v or "") for k, v in attrs}
            key = (amap.get("name") or amap.get("property") or "").strip().lower()
            if key in {"description", "og:description"} and amap.get("content", "").strip():
                self.description = " ".join(amap["content"].split())

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title_parts.append(data)

    @property
    def title(self) -> str:
        return " ".join("".join(self.title_parts).split())


def _validate_public_url(raw_url: str) -> str:
    u = raw_url.strip()
    parsed = urllib.parse.urlparse(u)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise CodexError(f"invalid or non-http(s) URL for enrichment: {raw_url}")
    host = (parsed.hostname or "").lower()
    if any(host == b or host.endswith("." + b) for b in BLOCKED_ENRICH_HOSTS):
        raise CodexError(f"refused: automated enrichment does not query {host}")
    return u


def _default_fetch(url: str, *, timeout: int = 8) -> tuple[int, str]:
    req = urllib.request.Request(url, headers={"User-Agent": POLITE_UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read(262144).decode("utf-8", errors="replace")
        return int(resp.status), raw


def enrich_entity(
    brain_dir: Path,
    query: str,
    *,
    adapter: str,
    url: str = "",
    dry_run: bool = False,
    timeout: int = 8,
    actor: str = "cli",
    fetcher: Callable[[str], tuple[int, str]] | None = None,
) -> dict:
    """Enrich an entity via polite webfetch (robots.txt aware) or Wayback CDX strictly outside write locks."""
    if adapter not in {"webfetch", "wayback"}:
        raise CodexError(f"unknown adapter '{adapter}'; expected webfetch or wayback")

    conn = _read_conn(brain_dir)
    if conn is None:
        raise CodexError("codex.sqlite not initialised yet")
    try:
        eid, ekind, ename = _resolve_entity_in_conn(conn, query)
        target_url = url.strip()
        if not target_url:
            if ekind == "person":
                row = conn.execute("SELECT profile_url FROM person WHERE id = ?", (eid,)).fetchone()
                target_url = (row["profile_url"] or "") if row else ""
            elif ekind == "org":
                row = conn.execute("SELECT website FROM org WHERE id = ?", (eid,)).fetchone()
                target_url = (row["website"] or "") if row else ""
            elif ekind == "event_room":
                row = conn.execute("SELECT url FROM event_room WHERE id = ?", (eid,)).fetchone()
                target_url = (row["url"] or "") if row else ""
    finally:
        conn.close()

    if not target_url:
        raise CodexError(f"no URL on record for '{ename}'; pass --url")
    safe_url = _validate_public_url(target_url)

    facts: list[tuple[str, str, str]] = []
    if adapter == "webfetch":
        if fetcher is None:
            parsed = urllib.parse.urlparse(safe_url)
            rp = urllib.robotparser.RobotFileParser()
            rp.set_url(f"{parsed.scheme}://{parsed.netloc}/robots.txt")
            try:
                rp.read()
                if not rp.can_fetch(POLITE_UA, safe_url):
                    raise CodexError(f"blocked by robots.txt for {safe_url}")
            except CodexError:
                raise
            except Exception:
                pass  # robots.txt unreachable; proceed conservatively on explicit user-requested public page
        status, html_text = fetcher(safe_url) if fetcher is not None else _default_fetch(safe_url, timeout=timeout)
        if status >= 400:
            raise CodexError(f"webfetch returned HTTP {status} for {safe_url}")
        parser = _MetaHTMLParser()
        parser.feed(html_text)
        if parser.title:
            facts.append(("web.title", parser.title[:240], safe_url))
        if parser.description:
            facts.append(("web.description", parser.description[:400], safe_url))
    else:
        api_url = f"https://archive.org/wayback/available?url={urllib.parse.quote(safe_url, safe='')}"
        status, body = fetcher(api_url) if fetcher is not None else _default_fetch(api_url, timeout=timeout)
        if status >= 400:
            raise CodexError(f"wayback returned HTTP {status}")
        data = json.loads(body)
        closest = ((data.get("archived_snapshots") or {}).get("closest")) or {}
        if closest.get("available") and closest.get("url"):
            ts = str(closest.get("timestamp", ""))
            facts.append(("wayback.closest", f"{closest['url']} ({ts})", api_url))

    if not dry_run and facts:
        with _write_conn(brain_dir) as wconn:
            for field, val, src in facts:
                _log_fact(wconn, eid, field, val, src, confidence="confirmed", origin="adapter")
            _log_history(wconn, ekind, eid, f"enrich:{adapter}", None, {"facts": len(facts)}, actor)

    return {
        "entity_id": eid,
        "name": ename,
        "adapter": adapter,
        "url": safe_url,
        "dry_run": dry_run,
        "facts": [{"field": f, "value": v, "source_url": s} for f, v, s in facts],
    }


def list_merge_queue(brain_dir: Path) -> list[dict]:
    """Return open candidate duplicate pairs in merge_queue."""
    conn = _read_conn(brain_dir)
    if conn is None:
        return []
    try:
        rows = conn.execute(
            "SELECT mq.id, mq.left_id, el.name AS left_name, mq.right_id, er.name AS right_name, "
            "mq.score, mq.reason, mq.status "
            "FROM merge_queue mq JOIN entity el ON el.id = mq.left_id JOIN entity er ON er.id = mq.right_id "
            "WHERE mq.status = 'open' AND el.deleted_at IS NULL AND er.deleted_at IS NULL "
            "ORDER BY mq.score DESC, mq.id ASC"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def merge_people(brain_dir: Path, keep: str, drop: str, *, source: str, actor: str = "cli") -> dict:
    """Explicitly merge drop -> keep (never silently), preserving provenance and aliases."""
    src = _require_source(source)
    with _write_conn(brain_dir) as conn:
        keep_id, _, keep_name = _resolve_entity_in_conn(conn, keep, kind="person")
        drop_id, _, drop_name = _resolve_entity_in_conn(conn, drop, kind="person")
        if keep_id == drop_id:
            raise CodexError("keep and drop resolve to the same person")
        if "e_self" in (keep_id, drop_id):
            raise CodexError("refused: cannot merge e_self")

        conn.execute("UPDATE role SET person_id = ? WHERE person_id = ?", (keep_id, drop_id))
        conn.execute("UPDATE touch SET person_id = ? WHERE person_id = ?", (keep_id, drop_id))
        conn.execute("UPDATE fact SET entity_id = ? WHERE entity_id = ?", (keep_id, drop_id))
        conn.execute("UPDATE signal SET entity_id = ? WHERE entity_id = ?", (keep_id, drop_id))

        edges = conn.execute(
            "SELECT src_id, dst_id, edge_type, degree, confidence, attrs_json, source_url, retrieved_at "
            "FROM edge WHERE (src_id = ? OR dst_id = ?) AND deleted_at IS NULL",
            (drop_id, drop_id),
        ).fetchall()
        for e in edges:
            new_src = keep_id if e["src_id"] == drop_id else e["src_id"]
            new_dst = keep_id if e["dst_id"] == drop_id else e["dst_id"]
            if new_src != new_dst:
                conn.execute(
                    "INSERT OR IGNORE INTO edge (src_id, dst_id, edge_type, degree, confidence, attrs_json, source_url, retrieved_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (new_src, new_dst, e["edge_type"], e["degree"], e["confidence"], e["attrs_json"], e["source_url"], e["retrieved_at"]),
                )
        conn.execute("DELETE FROM edge WHERE src_id = ? OR dst_id = ?", (drop_id, drop_id))

        conn.execute("INSERT OR IGNORE INTO alias (alias_key, entity_id) VALUES (?, ?)", (drop_name.lower(), keep_id))
        conn.execute("INSERT OR IGNORE INTO alias (alias_key, entity_id) VALUES (?, ?)", (drop_id, keep_id))
        conn.execute(
            "UPDATE person SET merged_into = ?, deleted_at = datetime('now'), updated_at = datetime('now') WHERE id = ?",
            (keep_id, drop_id),
        )
        conn.execute(
            "UPDATE merge_queue SET status = 'merged' WHERE (left_id = ? AND right_id = ?) OR (left_id = ? AND right_id = ?)",
            (keep_id, drop_id, drop_id, keep_id),
        )
        _log_fact(conn, keep_id, "merge", f"merged {drop_name} ({drop_id})", src)
        _log_history(conn, "person", keep_id, "merge", {"drop_id": drop_id, "drop_name": drop_name}, {"keep_id": keep_id}, actor)
        return {"kept": keep_name, "keep_id": keep_id, "dropped": drop_name, "drop_id": drop_id}


def import_people_file(brain_dir: Path, file_path: Path, *, actor: str = "import") -> dict:
    """Idempotently bulk-import CSV/JSONL people, writing unsourced or DNC rows to .rejects.csv and queuing fuzzy matches."""
    src_path = Path(file_path).expanduser().resolve()
    if not src_path.is_file():
        raise CodexError(f"import file not found: {file_path}")

    rows: list[dict[str, str]] = []
    if src_path.suffix.lower() == ".jsonl":
        for line in src_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                obj = json.loads(line)
                rows.append({str(k): ("" if v is None else str(v)) for k, v in obj.items()})
    else:
        with src_path.open("r", encoding="utf-8", newline="") as fh:
            for r in csv.DictReader(fh):
                rows.append({str(k): ("" if v is None else str(v)) for k, v in r.items()})

    init_codex(brain_dir)
    imported = 0
    merge_queued = 0
    rejects: list[dict[str, str]] = []

    for row in rows:
        name = row.get("name", "").strip()
        src = (row.get("source_url") or row.get("source") or "").strip()
        email = row.get("email", "").strip()
        purl = row.get("profile_url", "").strip()

        if not name:
            rejects.append({**row, "reject_reason": "missing name"})
            continue
        if not src:
            rejects.append({**row, "reject_reason": "missing source_url"})
            continue
        if dnc_check(brain_dir, name=name, email=email, profile_url=purl):
            rejects.append({**row, "reject_reason": "dnc_hash suppressed"})
            continue

        # Snapshot existing active people before insert to detect fuzzy near-duplicates (>= 0.88)
        conn = _read_conn(brain_dir)
        fuzzy_hits: list[tuple[str, float]] = []
        if conn is not None:
            try:
                norm_new = " ".join(name.lower().split())
                existing_people = conn.execute(
                    "SELECT id, name FROM person WHERE deleted_at IS NULL"
                ).fetchall()
                for ep in existing_people:
                    norm_ex = " ".join(ep["name"].lower().split())
                    if norm_ex == norm_new:
                        fuzzy_hits = []
                        break
                    ratio = difflib.SequenceMatcher(None, norm_ex, norm_new).ratio()
                    if ratio >= 0.88:
                        fuzzy_hits.append((ep["id"], ratio))
            finally:
                conn.close()

        warmth_raw = row.get("warmth", "").strip()
        warmth = int(warmth_raw) if warmth_raw.isdigit() else 0
        new_pid = add_person(
            brain_dir,
            name=name,
            source=src,
            headline=row.get("headline", ""),
            location=row.get("location", ""),
            org=row.get("org", ""),
            title=row.get("title", ""),
            tier=row.get("tier", ""),
            warmth=warmth,
            profile_url=purl,
            email=email,
            notes=row.get("notes", ""),
            actor=actor,
        )
        imported += 1

        if fuzzy_hits:
            with _write_conn(brain_dir) as wconn:
                for ex_id, score in fuzzy_hits:
                    if ex_id == new_pid:
                        continue
                    already = wconn.execute(
                        "SELECT 1 FROM merge_queue WHERE status = 'open' AND ((left_id = ? AND right_id = ?) OR (left_id = ? AND right_id = ?))",
                        (ex_id, new_pid, new_pid, ex_id),
                    ).fetchone()
                    if not already:
                        wconn.execute(
                            "INSERT INTO merge_queue (left_id, right_id, score, reason, status) VALUES (?, ?, ?, 'fuzzy name match', 'open')",
                            (ex_id, new_pid, round(score, 3)),
                        )
                        merge_queued += 1

    rejects_file: str | None = None
    if rejects:
        rej_path = src_path.with_suffix(".rejects.csv")
        fieldnames = list(dict.fromkeys([k for r in rejects for k in r.keys()]))
        with rej_path.open("w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rejects)
        rejects_file = str(rej_path)

    return {
        "imported": imported,
        "rejected": len(rejects),
        "rejects_file": rejects_file,
        "merge_queued": merge_queued,
    }
