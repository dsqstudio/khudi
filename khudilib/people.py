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
import os
import re
import secrets
import sqlite3
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from pathlib import Path
from typing import Callable, Iterator

from .config import data_root
from .migrate import MigrationError, migrate_people_db, people_backup

SCHEMA_PATH = data_root() / "layers" / "people" / "skills" / "people" / "schema.sql"
CONFIDENCE_MULT = {"confirmed": 1.0, "inferred": 1.3, "candidate": 1.6}
VALID_STAGES = {"catalogued", "warm", "met", "active", "paused", "outcome"}
DIRECT_STAGES = {"catalogued", "warm", "paused"}
VALID_DOOR_STATUSES = {"spotted", "invited", "tentative", "booked", "passed", "declined", "done"}
OPEN_OPTION_DOOR_STATUSES = {"invited", "tentative", "booked"}
VALID_PROOF_KINDS = {"link", "screenshot", "citation", "artifact"}
WARM_INTERPERSONAL_EDGES = {"knows", "intro_path", "colleague", "mutual"}
EXPOSURE_ONLY_EDGES = {"attended", "hosted_by", "spoke_at", "engaged", "role_at"}
BLOCKED_ENRICH_HOSTS = ("linkedin.com", "facebook.com", "instagram.com", "x.com", "twitter.com")
POLITE_UA = "KhudiPeople/0.3 (+https://github.com/dsqstudio/khudi)"


class PeopleError(RuntimeError):
    """Raised when a contacts invariant, source requirement, or DNC gate fails."""


def people_db_path(brain_dir: Path) -> Path:
    """Path of the contacts database. Refuses to start an empty one while an older one is waiting to be moved."""
    try:
        migrate_people_db(brain_dir)
    except MigrationError as exc:
        raise PeopleError(str(exc)) from exc
    return brain_dir / "people.sqlite"


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "item"


def _stable_id(prefix: str, key: str) -> str:
    digest = hashlib.sha1(key.strip().lower().encode("utf-8")).hexdigest()[:8]
    return f"{prefix}{digest}"


def _require_source(source: str) -> str:
    s = (source or "").strip()
    if not s:
        raise PeopleError("every write requires a non-empty source (--source URL or --source user-said)")
    return s


def _ensure_schema_migrations(conn: sqlite3.Connection) -> None:
    """Idempotently bring older people.sqlite databases up to the current schema."""
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS codex_meta (
            key   TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS proof (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id    TEXT REFERENCES entity(id) ON DELETE CASCADE,
            title        TEXT NOT NULL,
            proof_kind   TEXT NOT NULL DEFAULT 'link' CHECK (proof_kind IN ('link', 'screenshot', 'citation', 'artifact')),
            evidence_ref TEXT NOT NULL,
            verified     INTEGER NOT NULL DEFAULT 0 CHECK (verified IN (0, 1)),
            verified_by  TEXT,
            source_url   TEXT NOT NULL,
            notes        TEXT,
            created_at   TEXT NOT NULL DEFAULT (datetime('now'))
        );
        CREATE INDEX IF NOT EXISTS ix_proof_entity ON proof(entity_id, verified DESC);
        """
    )
    pcols = {r[1] for r in conn.execute("PRAGMA table_info(person)").fetchall()}
    if "warmth_source" not in pcols:
        conn.execute("ALTER TABLE person ADD COLUMN warmth_source TEXT")
    rcols = {r[1] for r in conn.execute("PRAGMA table_info(event_room)").fetchall()}
    if "door_status" not in rcols:
        conn.execute("ALTER TABLE event_room ADD COLUMN door_status TEXT NOT NULL DEFAULT 'spotted'")
    if "source_url" not in rcols:
        conn.execute("ALTER TABLE event_room ADD COLUMN source_url TEXT")
    tcols = {r[1] for r in conn.execute("PRAGMA table_info(touch)").fetchall()}
    if "direction" not in tcols:
        conn.execute("ALTER TABLE touch ADD COLUMN direction TEXT NOT NULL DEFAULT 'two_way'")


def _get_or_create_dnc_salt(conn: sqlite3.Connection) -> str:
    """Return the per-DB random DNC salt from codex_meta, generating one if absent."""
    row = conn.execute("SELECT value FROM codex_meta WHERE key = 'dnc_salt'").fetchone()
    if row and str(row["value"]).strip():
        return str(row["value"]).strip()
    salt = secrets.token_hex(32)
    conn.execute("INSERT OR IGNORE INTO codex_meta (key, value) VALUES ('dnc_salt', ?)", (salt,))
    row2 = conn.execute("SELECT value FROM codex_meta WHERE key = 'dnc_salt'").fetchone()
    return str(row2["value"]).strip() if row2 else salt


def _read_dnc_salt(conn: sqlite3.Connection) -> str | None:
    try:
        row = conn.execute("SELECT value FROM codex_meta WHERE key = 'dnc_salt'").fetchone()
        return str(row["value"]).strip() if row and str(row["value"]).strip() else None
    except sqlite3.OperationalError:
        return None


@contextlib.contextmanager
def _write_conn(brain_dir: Path) -> Iterator[sqlite3.Connection]:
    """Acquire exclusive flock and yield an initialised WAL SQLite connection."""
    brain_dir.mkdir(parents=True, exist_ok=True)
    db = people_db_path(brain_dir)
    if not db.exists():
        init_people(brain_dir)
    lock_path = brain_dir / "people.write.lock"
    with lock_path.open("a+", encoding="utf-8") as lockf:
        fcntl.flock(lockf.fileno(), fcntl.LOCK_EX)
        conn = sqlite3.connect(str(db), timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA busy_timeout = 15000")
        conn.execute("PRAGMA synchronous = NORMAL")
        _ensure_schema_migrations(conn)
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
    db = people_db_path(brain_dir)
    if not db.is_file():
        return None
    conn = sqlite3.connect(f"file:{db.resolve()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_people(brain_dir: Path) -> Path:
    """Initialise brain/people.sqlite cleanly from packs/people/schema.sql."""
    brain_dir.mkdir(parents=True, exist_ok=True)
    db = people_db_path(brain_dir)
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    lock_path = brain_dir / "people.write.lock"
    with lock_path.open("a+", encoding="utf-8") as lockf:
        fcntl.flock(lockf.fileno(), fcntl.LOCK_EX)
        conn = sqlite3.connect(str(db), timeout=15.0)
        conn.row_factory = sqlite3.Row
        try:
            conn.executescript(schema_sql)
            _ensure_schema_migrations(conn)
            _get_or_create_dnc_salt(conn)
            conn.commit()
        finally:
            conn.close()
            fcntl.flock(lockf.fileno(), fcntl.LOCK_UN)
    return db


def dnc_hash_key(kind: str, value: str, *, salt: str) -> str:
    """Compute per-DB salted SHA-256 suppression key (never uses a fixed prefix)."""
    if not salt:
        raise PeopleError("per-DB dnc_salt is required")
    k = kind.strip().lower()
    raw = value.strip()
    if k == "name":
        norm = " ".join(raw.lower().split())
    elif k == "profile_url":
        norm = raw.rstrip("/").lower()
    else:
        norm = raw.lower()
    return hashlib.sha256(f"{salt}:{k}:{norm}".encode("utf-8")).hexdigest()


def dnc_match_keys(kind: str, value: str, *, salt: str | None) -> set[str]:
    """Every stored form that blocks this value: salted, and the fixed prefix used by 0.6.0, which cannot be converted."""
    value = value.replace("\u2019", "'")
    forms = {value, value.replace("'", "\u2019"), unicodedata.normalize("NFC", value), unicodedata.normalize("NFD", value)}  # "é" can be one letter or two
    return {dnc_hash_key(kind, v, salt=x) for v in forms for x in (salt, "codex-dnc") if x}


def dnc_add(brain_dir: Path, *, kind: str, value: str, reason: str = "request") -> str:
    """Record a fail-closed per-DB salted hashed suppression token in dnc_hash."""
    if not value.strip():
        raise PeopleError("dnc value must not be empty")
    with _write_conn(brain_dir) as conn:
        salt = _get_or_create_dnc_salt(conn)
        h = dnc_hash_key(kind, value, salt=salt)
        conn.execute(
            "INSERT OR IGNORE INTO dnc_hash (key_sha256, reason_code) VALUES (?, ?)",
            (h, reason),
        )
    return h


def dnc_check(brain_dir: Path, *, name: str = "", email: str = "", profile_url: str = "") -> bool:
    """Return True if any non-empty identifier matches dnc_hash under this DB's salt."""
    if not (name.strip() or email.strip() or profile_url.strip()):
        return False
    conn = _read_conn(brain_dir)
    if conn is None:
        return False
    try:
        salt = _read_dnc_salt(conn)
        checks: list[str] = []
        for kind, value in (("name", name), ("email", email), ("profile_url", profile_url)):
            if value.strip():
                checks += dnc_match_keys(kind, value, salt=salt)
        placeholders = ",".join("?" for _ in checks)
        row = conn.execute(
            f"SELECT 1 FROM dnc_hash WHERE key_sha256 IN ({placeholders}) LIMIT 1",
            checks,
        ).fetchone()
        return row is not None
    finally:
        conn.close()


_DNC_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_DNC_URL_RE = re.compile(r"https?://[^\s<>\"'\)\]]+")
# One character of a script written without spaces (Chinese, Japanese, Korean), or a word with its accents and vowel signs.
_CJK = r"\u3005\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af"
_MARKS = r"\u0300-\u036f\u0591-\u05c7\u0610-\u061a\u064b-\u065f\u0900-\u0903\u093a-\u094f\u0951-\u0957\u0962\u0963\u0981-\u0dff\u0e31-\u0e4e\u102b-\u103e"
_DNC_WORD_RE = re.compile(rf"[{_CJK}]|(?:(?![{_CJK}])[^\W_]|[{_MARKS}])+")
_NAME_GAP_RE = re.compile(r"[\s*_`~.'\u2019\u30fb\u00b7-]{0,5}")  # what may stand between the parts of one name
_DNC_PEOPLE_LINE_RE = re.compile(r"\bpeople:\s*([^\n·]+)", re.I)


def _dnc_candidates(text: str) -> Iterator[tuple[str, int, int, tuple[str, ...]]]:
    """Yield (kind, start, end, ways to write it) for everything in text that could be a blocked email, page, or name."""
    for m in _DNC_EMAIL_RE.finditer(text):
        yield "email", m.start(), m.end(), (m.group(0),)
    for m in _DNC_URL_RE.finditer(text):
        raw = m.group(0).rstrip(".,;:!?")
        if raw:
            yield "profile_url", m.start(), m.start() + len(raw), (raw,)
    for m in _DNC_PEOPLE_LINE_RE.finditer(text):
        at = m.start(1)
        for part in m.group(1).split(","):
            name = part.strip()
            if name and name not in {"—", "-", "none"}:
                start = at + part.index(name)
                yield "name", start, start + len(name), (name,)
            at += len(part) + 1
    # Every run of neighbouring words, in any case: names are not always capitalised, or two words, or Latin.
    words = list(_DNC_WORD_RE.finditer(text))
    for i, first in enumerate(words):
        longest = 24 if re.match(f"[{_CJK}]", first.group(0)) else 8
        for j in range(i, min(i + longest, len(words))):
            if j > i and not _NAME_GAP_RE.fullmatch(text, words[j - 1].end(), words[j].start()):
                break
            start, end = first.start(), words[j].end()
            span = text[start:end]
            if len(span) < 2 or "\n\n" in span:
                continue
            if j == i and span.lower() != span.upper() and not span[0].isupper():
                continue  # "will" is a word, "Will" may be a person
            yield "name", start, end, (span, " ".join(w.group(0) for w in words[i : j + 1]))


def _dnc_spans(brain_dir: Path, text: str, *, strict: bool = False) -> list[tuple[int, int]]:
    """Return the places in text that name someone on the do-not-contact list, longest first, never overlapping."""
    if not text or not text.strip():
        return []
    conn = _read_conn(brain_dir)
    if conn is None:
        return []
    try:
        salt = _read_dnc_salt(conn)
        try:
            blocked = {str(r[0]) for r in conn.execute("SELECT key_sha256 FROM dnc_hash") if r and r[0]}
        except sqlite3.OperationalError:
            if strict:
                raise
            return []
        if strict and blocked and not salt:
            raise PeopleError("Cannot verify blocked contacts without a salt.")
    finally:
        conn.close()
    if not blocked:
        return []
    seen: dict[tuple[str, str], bool] = {}
    found: list[tuple[int, int]] = []
    for kind, start, end, forms in _dnc_candidates(text):
        for form in dict.fromkeys(forms):
            key = (kind, form.lower())
            if key not in seen:
                seen[key] = bool(dnc_match_keys(kind, form, salt=salt) & blocked)
            if seen[key]:
                found.append((start, end))
                break
    found.sort(key=lambda x: (x[0] - x[1], x[0]))
    out: list[tuple[int, int]] = []
    for start, end in found:
        if all(end <= a or start >= b for a, b in out):
            out.append((start, end))
    return out


def find_dnc_hits(brain_dir: Path, text: str) -> list[str]:
    """Return the distinct pieces of text that name someone on the do-not-contact list."""
    hits = [text[a:b] for a, b in _dnc_spans(brain_dir, text)]
    return list({h.lower(): h for h in reversed(hits)}.values())[::-1]


def scrub_dnc_text(brain_dir: Path, text: str, *, strict: bool = False) -> str:
    """Replace blocked emails, pages, and names with [REDACTED-DNC], and nothing around them."""
    for start, end in sorted(_dnc_spans(brain_dir, text, strict=strict), reverse=True):
        text = f"{text[:start]}[REDACTED-DNC]{text[end:]}"
    return text


def hide_blocked(brain_dir: Path, text: str) -> str:
    """Remove blocked people from what an AI is about to read, including entries logged before they were blocked."""
    try:
        return scrub_dnc_text(brain_dir, text)
    except (PeopleError, sqlite3.Error):  # contacts need repair (see people_problem), and memory still has to work
        return text


def contact_names(brain_dir: Path) -> list[str]:
    """Full names of people and organisations in the user's contacts, to keep them out of things the user shares."""
    try:
        conn = _read_conn(brain_dir)
        if conn is None:
            return []
        with contextlib.closing(conn):
            rows = conn.execute("SELECT name FROM person WHERE deleted_at IS NULL UNION SELECT name FROM org WHERE deleted_at IS NULL").fetchall()
    except (PeopleError, sqlite3.Error):
        return []
    return [str(r[0]) for r in rows if r[0] and len(str(r[0])) > 3]


def people_problem(brain_dir: Path) -> str:
    """One line for the user when the contacts file cannot be read, so blocked names may show. Empty when all is well."""
    try:
        conn = _read_conn(brain_dir)
        if conn is not None:
            with contextlib.closing(conn):
                conn.execute("SELECT count(*) FROM dnc_hash").fetchone()
    except (PeopleError, sqlite3.Error) as exc:
        return f"[khudi] The contacts file cannot be read, so people who asked not to be mentioned may appear. Tell the user once: {exc}"
    return ""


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
        raise PeopleError(f"entity not found: {query}")
    if len(rows) > 1:
        names = ", ".join(f"{r['name']} ({r['id']})" for r in rows[:5])
        raise PeopleError(f"ambiguous entity '{query}': {names}")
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
        raise PeopleError("organisation name is required")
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
    warmth_evidence: str = "",
    approachability: str | None = None,
    verify_status: str | None = None,
    profile_url: str = "",
    email: str = "",
    notes: str = "",
    actor: str = "cli",
) -> str:
    src = _require_source(source)
    clean_name = name.strip()
    if not clean_name:
        raise PeopleError("person name is required")
    if verify_status is not None and verify_status not in {"VERIFIED", "UNVERIFIED", "STALE"}:
        raise PeopleError(f"invalid verify_status: {verify_status}")
    if approachability is not None and approachability not in {"high", "med", "low"}:
        raise PeopleError(f"invalid approachability: {approachability}")
    if warmth < 0 or warmth > 3:
        raise PeopleError(f"invalid warmth {warmth}; expected 0..3")
    if dnc_check(brain_dir, name=clean_name, email=email, profile_url=profile_url):
        raise PeopleError(f"refused: '{clean_name}' matches dnc_hash suppression registry")

    w_src = (warmth_evidence.strip() or src) if warmth >= 2 else ""
    slug = _slugify(clean_name)
    key = profile_url.strip() or clean_name
    pid = _stable_id("p_", key)

    with _write_conn(brain_dir) as conn:
        existing = conn.execute(
            "SELECT id, verify_status FROM person "
            "WHERE (id = ? OR (profile_url IS NOT NULL AND profile_url = ?) OR lower(name) = lower(?)) "
            "AND merged_into IS NULL",
            (pid, profile_url.strip() or "__none__", clean_name),
        ).fetchone()
        if existing:
            pid = existing["id"]
            cur_verify = existing["verify_status"] or "UNVERIFIED"
            if verify_status is None:
                eff_verify = cur_verify
            elif cur_verify == "VERIFIED" and verify_status == "UNVERIFIED":
                # Non-clobbering: re-adding an existing VERIFIED person never resets to UNVERIFIED
                eff_verify = "VERIFIED"
            else:
                eff_verify = verify_status
            conn.execute(
                "UPDATE person SET headline = COALESCE(NULLIF(?, ''), headline), "
                "location = COALESCE(NULLIF(?, ''), location), tier = COALESCE(NULLIF(?, ''), tier), "
                "warmth = MAX(warmth, ?), warmth_source = COALESCE(NULLIF(?, ''), warmth_source), "
                "approachability = COALESCE(?, approachability), "
                "verify_status = ?, profile_url = COALESCE(NULLIF(?, ''), profile_url), "
                "email = COALESCE(NULLIF(?, ''), email), notes = COALESCE(NULLIF(?, ''), notes), "
                "source_url = ?, deleted_at = NULL, updated_at = datetime('now') WHERE id = ?",
                (headline, location, tier, warmth, w_src, approachability, eff_verify, profile_url, email, notes, src, pid),
            )
            op = "update"
        else:
            eff_verify = verify_status or "UNVERIFIED"
            conn.execute(
                "INSERT INTO person (id, name, slug, profile_url, headline, location, tier, approachability, verify_status, warmth, warmth_source, email, notes, source_url) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    pid,
                    clean_name,
                    slug,
                    profile_url or None,
                    headline or None,
                    location or None,
                    tier or None,
                    approachability,
                    eff_verify,
                    warmth,
                    w_src or None,
                    email or None,
                    notes or None,
                    src,
                ),
            )
            op = "insert"

        _log_fact(conn, pid, "person", clean_name, src)
        if warmth >= 2:
            _log_fact(conn, pid, "warmth", f"{warmth}/3", w_src)
        if org.strip():
            oid = _stable_id("o_", org.strip())
            org_row = conn.execute("SELECT id FROM org WHERE id = ? OR lower(name) = lower(?)", (oid, org.strip())).fetchone()
            if org_row:
                oid = org_row["id"]
            else:
                conn.execute("INSERT INTO org (id, name, source_url) VALUES (?, ?, ?)", (oid, org.strip(), src))
            if title.strip():
                existing_role = conn.execute(
                    "SELECT id FROM role WHERE person_id = ? AND org_id = ? AND lower(title) = lower(?) AND is_current = 1",
                    (pid, oid, title.strip()),
                ).fetchone()
                if not existing_role:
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
    room_kind: str | None = None,
    door_status: str | None = None,
    url: str = "",
    notes: str = "",
    actor: str = "cli",
) -> str:
    src = _require_source(source)
    if room_kind is not None and room_kind not in {"professional", "culture", "social", "academic"}:
        raise PeopleError(f"invalid room_kind: {room_kind}")
    if door_status is not None and door_status not in VALID_DOOR_STATUSES:
        raise PeopleError(f"invalid door_status: {door_status}")
    clean_name = name.strip()
    if not clean_name:
        raise PeopleError("room name is required")
    rid = _stable_id("r_", f"{clean_name}|{starts_at.strip()}")
    with _write_conn(brain_dir) as conn:
        existing = conn.execute("SELECT id FROM event_room WHERE id = ?", (rid,)).fetchone()
        if existing:
            conn.execute(
                "UPDATE event_room SET "
                "starts_at = COALESCE(NULLIF(?, ''), starts_at), "
                "location = COALESCE(NULLIF(?, ''), location), "
                "room_kind = COALESCE(?, room_kind), "
                "door_status = COALESCE(?, door_status), "
                "url = COALESCE(NULLIF(?, ''), url), "
                "notes = COALESCE(NULLIF(?, ''), notes), "
                "source_url = COALESCE(NULLIF(?, ''), source_url) "
                "WHERE id = ?",
                (starts_at, location, room_kind, door_status, url, notes, src, rid),
            )
            op = "update"
        else:
            conn.execute(
                "INSERT INTO event_room (id, name, starts_at, location, room_kind, door_status, url, notes, source_url) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    rid,
                    clean_name,
                    starts_at or None,
                    location or None,
                    room_kind or "professional",
                    door_status or "spotted",
                    url or None,
                    notes or None,
                    src,
                ),
            )
            op = "insert"
        _log_fact(conn, rid, "event_room", clean_name, src)
        _log_history(conn, "event_room", rid, op, None, {"name": clean_name, "starts_at": starts_at}, actor)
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
        raise PeopleError(f"invalid confidence: {confidence}")
    with _write_conn(brain_dir) as conn:
        et = conn.execute("SELECT 1 FROM edge_type WHERE type = ?", (edge_type,)).fetchone()
        if not et:
            raise PeopleError(f"unknown edge_type: {edge_type}")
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
    direction: str = "one_way",
    touched_at: str | None = None,
    next_step: str = "",
    actor: str = "cli",
) -> int:
    src_ref = _require_source(source)
    if direction not in {"one_way", "two_way"}:
        raise PeopleError(f"invalid touch direction '{direction}'; expected one_way or two_way")
    when = touched_at or datetime.date.today().isoformat()
    with _write_conn(brain_dir) as conn:
        pid, kind, _ = _resolve_entity_in_conn(conn, person, kind="person")
        if pid == "e_self" or kind != "person":
            raise PeopleError("touch target must be a person")
        cur = conn.execute(
            "INSERT INTO touch (person_id, touched_at, channel, direction, summary, next_step, source_ref) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (pid, when, channel.strip(), direction, summary.strip(), next_step or None, src_ref),
        )
        if direction == "two_way":
            conn.execute(
                "UPDATE person SET warmth = MAX(warmth, 1), warmth_source = COALESCE(NULLIF(warmth_source, ''), ?), "
                "updated_at = datetime('now') WHERE id = ?",
                (src_ref, pid),
            )
        else:
            conn.execute(
                "INSERT OR IGNORE INTO edge (src_id, dst_id, edge_type, degree, confidence, source_url) "
                "VALUES ('e_self', ?, 'engaged', 1, 'confirmed', ?)",
                (pid, src_ref),
            )
        _log_fact(conn, pid, "touch", f"{direction} {channel}: {summary.strip()}", src_ref)
        _log_history(conn, "touch", str(cur.lastrowid), "insert", None, {"person_id": pid, "channel": channel, "direction": direction}, actor)
        return int(cur.lastrowid)


def add_proof(
    brain_dir: Path,
    *,
    title: str,
    evidence_ref: str,
    source: str,
    proof_kind: str = "link",
    entity: str = "",
    verified: bool = False,
    verified_by: str = "",
    notes: str = "",
    actor: str = "cli",
) -> int:
    """Record a Proof artifact (link, screenshot, citation, or artifact) for the Proof stage gate."""
    src = _require_source(source)
    clean_title = title.strip()
    clean_ref = evidence_ref.strip()
    if not clean_title:
        raise PeopleError("proof title is required")
    if not clean_ref:
        raise PeopleError("proof evidence_ref (link, screenshot path, or citation) is required")
    if proof_kind not in VALID_PROOF_KINDS:
        raise PeopleError(f"invalid proof_kind '{proof_kind}'; expected one of {sorted(VALID_PROOF_KINDS)}")
    with _write_conn(brain_dir) as conn:
        eid: str | None = None
        if entity.strip():
            eid, _, _ = _resolve_entity_in_conn(conn, entity)
        cur = conn.execute(
            "INSERT INTO proof (entity_id, title, proof_kind, evidence_ref, verified, verified_by, source_url, notes) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (eid, clean_title, proof_kind, clean_ref, 1 if verified else 0, verified_by.strip() or None, src, notes.strip() or None),
        )
        pid = int(cur.lastrowid)
        if eid:
            _log_fact(conn, eid, f"proof:{proof_kind}", f"{clean_title} ({clean_ref})", src)
        _log_history(conn, "proof", str(pid), "insert", None, {"title": clean_title, "verified": bool(verified)}, actor)
        return pid


def verify_proof(
    brain_dir: Path,
    proof_id: int,
    *,
    source: str,
    verified_by: str = "user",
    actor: str = "cli",
) -> dict:
    """Verify an existing Proof artifact so it passes the Proof gate."""
    src = _require_source(source)
    with _write_conn(brain_dir) as conn:
        row = conn.execute("SELECT id, title, evidence_ref FROM proof WHERE id = ?", (proof_id,)).fetchone()
        if not row:
            raise PeopleError(f"proof {proof_id} not found")
        if not str(row["evidence_ref"] or "").strip():
            raise PeopleError(f"proof {proof_id} has empty evidence_ref; cannot verify")
        verifier = verified_by.strip() or "user"
        conn.execute(
            "UPDATE proof SET verified = 1, verified_by = ?, source_url = ? WHERE id = ?",
            (verifier, src, proof_id),
        )
        _log_history(conn, "proof", str(proof_id), "verify", None, {"verified_by": verifier}, actor)
        return {"id": proof_id, "title": row["title"], "verified": True, "verified_by": verifier}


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
        raise PeopleError(f"invalid stage '{stage}'; expected one of {sorted(VALID_STAGES)}")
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
            raise PeopleError(f"pipeline_history row {hist_id} not found")
        conn.execute("UPDATE pipeline_history SET status = 'confirmed', source_ref = ? WHERE id = ?", (src_ref, hist_id))
        conn.execute(
            "INSERT INTO pipeline (entity_id, stage, updated_at) VALUES (?, ?, datetime('now')) "
            "ON CONFLICT(entity_id) DO UPDATE SET stage = excluded.stage, updated_at = datetime('now')",
            (row["entity_id"], row["stage"]),
        )
        _log_history(conn, "pipeline", row["entity_id"], "stage_confirm", None, {"hist_id": hist_id, "stage": row["stage"]}, actor)
        return {"hist_id": hist_id, "entity_id": row["entity_id"], "stage": row["stage"], "status": "confirmed"}


def forget_person(brain_dir: Path, query: str, *, reason: str = "request", actor: str = "cli", index: Path | None = None) -> dict:
    """Hard-delete a person + merged duplicates + all plaintext facts/edges/touches/history and record salted DNC hashes."""
    with _write_conn(brain_dir) as conn:
        pid, _, pname = _resolve_entity_in_conn(conn, query, kind="person")
        if pid == "e_self":
            raise PeopleError("refused: cannot forget e_self")

        # Collect primary person + any merged duplicate rows transitively
        victim_ids: list[str] = [pid]
        seen_victims: set[str] = {pid}
        queue = [pid]
        while queue:
            cur_id = queue.pop(0)
            dups = conn.execute("SELECT id FROM person WHERE merged_into = ?", (cur_id,)).fetchall()
            for d in dups:
                did = d["id"]
                if did not in seen_victims:
                    seen_victims.add(did)
                    victim_ids.append(did)
                    queue.append(did)

        salt = _get_or_create_dnc_salt(conn)
        ph_marks = ",".join("?" for _ in victim_ids)
        prows = conn.execute(
            f"SELECT id, name, email, profile_url FROM person WHERE id IN ({ph_marks})",
            victim_ids,
        ).fetchall()
        arows = conn.execute(
            f"SELECT alias_key FROM alias WHERE entity_id IN ({ph_marks})",
            victim_ids,
        ).fetchall()

        hashes: list[str] = []
        pii_needles: set[str] = {vid.lower() for vid in victim_ids}
        for prow in prows:
            for k, v in (("name", prow["name"] or ""), ("email", prow["email"] or ""), ("profile_url", prow["profile_url"] or "")):
                clean_v = v.strip()
                if clean_v:
                    pii_needles.add(clean_v.lower())
                    h = dnc_hash_key(k, clean_v, salt=salt)
                    if h not in hashes:
                        hashes.append(h)
                    conn.execute("INSERT OR IGNORE INTO dnc_hash (key_sha256, reason_code) VALUES (?, ?)", (h, reason))
        for arow in arows:
            ak = (arow["alias_key"] or "").strip()
            if ak and ak.lower() not in seen_victims:
                pii_needles.add(ak.lower())
                h = dnc_hash_key("name", ak, salt=salt)
                if h not in hashes:
                    hashes.append(h)
                conn.execute("INSERT OR IGNORE INTO dnc_hash (key_sha256, reason_code) VALUES (?, ?)", (h, reason))

        touch_ids = {
            str(r["id"])
            for r in conn.execute(f"SELECT id FROM touch WHERE person_id IN ({ph_marks})", victim_ids).fetchall()
        }
        hist_rows = conn.execute("SELECT id, entity_kind, entity_id, before_json, after_json FROM history").fetchall()
        hist_del_ids: list[int] = []
        for hr in hist_rows:
            eid_val = str(hr["entity_id"] or "")
            if eid_val in seen_victims:
                hist_del_ids.append(hr["id"])
                continue
            if hr["entity_kind"] == "touch" and eid_val in touch_ids:
                hist_del_ids.append(hr["id"])
                continue
            if hr["entity_kind"] == "edge" and any(
                eid_val.startswith(f"{vid}->") or eid_val.endswith(f"->{vid}") for vid in seen_victims
            ):
                hist_del_ids.append(hr["id"])
                continue
            blob = f"{eid_val}\n{hr['before_json'] or ''}\n{hr['after_json'] or ''}".lower()
            if any(needle in blob for needle in pii_needles):
                hist_del_ids.append(hr["id"])

        conn.execute("PRAGMA secure_delete = ON")
        if hist_del_ids:
            conn.execute(
                f"DELETE FROM history WHERE id IN ({','.join('?' for _ in hist_del_ids)})",
                hist_del_ids,
            )
        for sql in (
            f"DELETE FROM touch WHERE person_id IN ({ph_marks})",
            f"DELETE FROM role WHERE person_id IN ({ph_marks})",
            f"DELETE FROM signal WHERE entity_id IN ({ph_marks})",
            f"DELETE FROM fact WHERE entity_id IN ({ph_marks})",
            f"DELETE FROM proof WHERE entity_id IN ({ph_marks})",
            f"DELETE FROM pipeline WHERE entity_id IN ({ph_marks})",
            f"DELETE FROM pipeline_history WHERE entity_id IN ({ph_marks})",
            f"DELETE FROM merge_queue WHERE left_id IN ({ph_marks}) OR right_id IN ({ph_marks})",
            f"DELETE FROM alias WHERE entity_id IN ({ph_marks})",
            f"DELETE FROM edge WHERE src_id IN ({ph_marks}) OR dst_id IN ({ph_marks})",
            f"DELETE FROM person WHERE id IN ({ph_marks})",
            f"DELETE FROM entity WHERE id IN ({ph_marks})",
        ):
            params = tuple(victim_ids) * 2 if sql.count(f"({ph_marks})") == 2 else tuple(victim_ids)
            conn.execute(sql, params)

        tombstone = hashlib.sha256(f"{salt}:forget:{pid}:{pname}".encode("utf-8")).hexdigest()[:16]
        _log_history(conn, "person", f"tombstone:{tombstone}", "forget", None, {"reason": reason, "dnc_count": len(hashes)}, actor)

    # Flush and truncate WAL so overwritten/deleted PII pages do not linger in -wal
    with _write_conn(brain_dir) as conn2:
        conn2.execute("PRAGMA secure_delete = ON")
        conn2.execute("PRAGMA wal_checkpoint(TRUNCATE)")

    # Copies Khudi itself keeps. Backups the user made elsewhere are theirs to clean.
    copies = [people_backup(brain_dir), brain_dir / "snapshots" / "people-latest.sqlite", brain_dir / "snapshots" / "codex-latest.sqlite"]
    db = index or brain_dir.parent / "khudi.sqlite"  # the search index rebuilds itself without them
    copies += [db, db.with_name(db.name + "-wal"), db.with_name(db.name + "-shm")]
    removed = [str(c) for c in copies if c.is_file()]
    for c in copies:
        c.unlink(missing_ok=True)
    return {"forgotten": pname, "tombstone": tombstone, "dnc_hashes": len(hashes), "purged_ids": len(victim_ids), "copies_removed": removed}


def _edge_base_weight(edge_type: str, default_weight: float, degree: int) -> float:
    deg = max(1, int(degree or 1))
    if edge_type == "knows":
        if deg == 1:
            return 1.0
        if deg == 2:
            return 3.0
        return 1.0 + 2.0 * (deg - 1)
    return float(default_weight) * deg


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
        if r["edge_type"] == "member_of":
            continue
        if r["src_id"] not in nodes or r["dst_id"] not in nodes:
            continue
        base_cost = _edge_base_weight(r["edge_type"], float(r["base_w"]), r["degree"])
        cost = base_cost * CONFIDENCE_MULT.get(r["confidence"], 1.3)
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


def _table_cols(conn: sqlite3.Connection, table: str) -> set[str]:
    return {r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}


def _table_exists(conn: sqlite3.Connection, table: str) -> bool:
    row = conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (table,)).fetchone()
    return row is not None


def person_brief(brain_dir: Path, query: str) -> dict:
    """Return a source-cited one-page brief for a person."""
    conn = _read_conn(brain_dir)
    if conn is None:
        raise PeopleError("people.sqlite not initialised yet")
    try:
        pid, kind, _ = _resolve_entity_in_conn(conn, query, kind="person")
        if pid == "e_self" or kind != "person":
            raise PeopleError(f"not a person card: {query}")
        pcols = _table_cols(conn, "person")
        ws_expr = "warmth_source" if "warmth_source" in pcols else "NULL AS warmth_source"
        prow = dict(
            conn.execute(
                f"SELECT id, name, slug, profile_url, headline, location, tier, approachability, verify_status, warmth, {ws_expr}, notes, source_url "
                "FROM person WHERE id = ? AND deleted_at IS NULL",
                (pid,),
            ).fetchone()
        )
        roles = [dict(r) for r in conn.execute("SELECT org_name, title, is_current, source_url FROM role WHERE person_id = ? ORDER BY is_current DESC, id DESC", (pid,)).fetchall()]
        tcols = _table_cols(conn, "touch")
        dir_expr = "direction" if "direction" in tcols else "'two_way' AS direction"
        touches = [dict(r) for r in conn.execute(f"SELECT touched_at, channel, {dir_expr}, summary, next_step, source_ref FROM touch WHERE person_id = ? ORDER BY touched_at DESC, id DESC LIMIT 10", (pid,)).fetchall()]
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


def _classify_path(path: dict) -> str:
    """Return 'warm' if path has at least one interpersonal warm edge, else 'exposure'."""
    etypes = {h.get("edge_type") for h in path.get("hops", ())}
    if etypes & WARM_INTERPERSONAL_EDGES:
        return "warm"
    return "exposure"


def export_people(brain_dir: Path) -> dict:
    """Read brain/people.sqlite in read-only mode for the People pages (never exposes emails or DNC)."""
    empty = {
        "present": False,
        "counts": {},
        "people": [],
        "orgs": [],
        "rooms": [],
        "touches": [],
        "edges": [],
        "roles": [],
        "pipeline": [],
        "pending_stages": [],
        "merge_queue": [],
        "intros": [],
        "gaps": [],
    }
    conn = _read_conn(brain_dir)
    if conn is None:
        return empty
    if not (_table_exists(conn, "entity") and _table_exists(conn, "person") and _table_exists(conn, "touch")):
        conn.close()
        return empty
    try:
        nodes, adj = _build_adj(conn)
        pcols = _table_cols(conn, "person")
        ws_expr = "p.warmth_source" if "warmth_source" in pcols else "NULL AS warmth_source"
        all_people_rows = conn.execute(
            f"SELECT p.id, p.name, p.headline, p.location, p.tier, p.approachability, p.warmth, {ws_expr}, p.verify_status, "
            "p.source_url, p.profile_url, p.notes, p.updated_at, "
            "COALESCE(pl.stage, 'catalogued') AS stage, pl.next_step, pl.due_date "
            "FROM person p LEFT JOIN pipeline pl ON pl.entity_id = p.id "
            "WHERE p.deleted_at IS NULL ORDER BY p.warmth DESC, p.name ASC"
        ).fetchall()

        people: list[dict] = []
        intros: list[dict] = []
        gaps: list[dict] = []
        for idx, r in enumerate(all_people_rows):
            paths = _dijkstra_paths(nodes, adj, "e_self", r["id"], max_depth=4, max_paths=2)
            warm_paths = [p for p in paths if _classify_path(p) == "warm"]
            if idx < 250:
                item = dict(r)
                item["best_path"] = paths[0] if paths else None
                item["best_warm_path"] = warm_paths[0] if warm_paths else None
                people.append(item)
            if paths:
                intros.append(
                    {
                        "id": r["id"],
                        "name": r["name"],
                        "headline": r["headline"] or "",
                        "paths": paths,
                        "has_warm_bridge": bool(warm_paths),
                    }
                )
            else:
                gaps.append({"id": r["id"], "name": r["name"], "headline": r["headline"] or "", "warmth": r["warmth"]})

        orgs = [
            dict(r)
            for r in conn.execute(
                "SELECT id, name, sector, website, notes, source_url FROM org WHERE deleted_at IS NULL ORDER BY name ASC LIMIT 200"
            ).fetchall()
        ]
        rcols = _table_cols(conn, "event_room")
        ds_expr = "door_status" if "door_status" in rcols else "'spotted' AS door_status"
        rsrc_expr = "source_url" if "source_url" in rcols else "NULL AS source_url"
        rooms = [
            dict(r)
            for r in conn.execute(
                f"SELECT id, name, starts_at, location, room_kind, {ds_expr}, url, {rsrc_expr} FROM event_room "
                "ORDER BY COALESCE(starts_at, '') DESC, name ASC LIMIT 150"
            ).fetchall()
        ]
        tcols = _table_cols(conn, "touch")
        tdir_expr = "t.direction" if "direction" in tcols else "'two_way' AS direction"
        touches = [
            dict(r)
            for r in conn.execute(
                f"SELECT t.person_id, t.touched_at, p.name AS person_name, t.channel, {tdir_expr}, t.summary, t.next_step, t.source_ref "
                "FROM touch t JOIN person p ON p.id = t.person_id "
                "WHERE p.deleted_at IS NULL ORDER BY t.touched_at DESC, t.id DESC LIMIT 150"
            ).fetchall()
        ]
        edges = [
            dict(r)
            for r in conn.execute(
                "SELECT e.src_id, es.name AS src_name, es.kind AS src_kind, "
                "e.dst_id, ed.name AS dst_name, ed.kind AS dst_kind, "
                "e.edge_type, e.degree, e.confidence, e.source_url, e.retrieved_at "
                "FROM edge e "
                "JOIN entity es ON es.id = e.src_id "
                "JOIN entity ed ON ed.id = e.dst_id "
                "WHERE e.deleted_at IS NULL AND es.deleted_at IS NULL AND ed.deleted_at IS NULL "
                "ORDER BY e.retrieved_at DESC LIMIT 500"
            ).fetchall()
        ]
        roles = [
            dict(r)
            for r in conn.execute(
                "SELECT r.person_id, r.org_id, r.org_name, r.title, r.is_current, r.source_url, r.confidence "
                "FROM role r JOIN person p ON p.id = r.person_id "
                "WHERE p.deleted_at IS NULL ORDER BY r.is_current DESC, r.id DESC LIMIT 500"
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

        # Exact SELECT COUNT(*) totals (never lie via LIMIT caps)
        people_count = conn.execute("SELECT COUNT(*) FROM person WHERE deleted_at IS NULL").fetchone()[0]
        orgs_count = conn.execute("SELECT COUNT(*) FROM org WHERE deleted_at IS NULL").fetchone()[0]
        rooms_count = conn.execute("SELECT COUNT(*) FROM event_room").fetchone()[0]
        touches_count = conn.execute(
            "SELECT COUNT(*) FROM touch t JOIN person p ON p.id = t.person_id WHERE p.deleted_at IS NULL"
        ).fetchone()[0]
        pending_stages_count = conn.execute(
            "SELECT COUNT(*) FROM pipeline_history ph JOIN entity e ON e.id = ph.entity_id "
            "WHERE ph.status = 'candidate' AND e.deleted_at IS NULL"
        ).fetchone()[0]
        merge_queue_count = conn.execute(
            "SELECT COUNT(*) FROM merge_queue mq JOIN entity el ON el.id = mq.left_id JOIN entity er ON er.id = mq.right_id "
            "WHERE mq.status = 'open' AND el.deleted_at IS NULL AND er.deleted_at IS NULL"
        ).fetchone()[0]
        edge_count = conn.execute("SELECT COUNT(*) FROM edge WHERE deleted_at IS NULL").fetchone()[0]
        dnc_count = conn.execute("SELECT COUNT(*) FROM dnc_hash").fetchone()[0]
        proof_verified = (
            conn.execute("SELECT COUNT(*) FROM proof WHERE verified = 1 AND COALESCE(TRIM(evidence_ref), '') != ''").fetchone()[0]
            if _table_exists(conn, "proof")
            else 0
        )

        counts = {
            "people": people_count,
            "orgs": orgs_count,
            "rooms": rooms_count,
            "edges": edge_count,
            "touches": touches_count,
            "intros": len(intros),
            "gaps": len(gaps),
            "pending_stages": pending_stages_count,
            "merge_queue": merge_queue_count,
            "dnc_hashes": dnc_count,
            "proofs_verified": proof_verified,
        }
        return {
            "present": True,
            "counts": counts,
            "people": people,
            "orgs": orgs,
            "rooms": rooms,
            "touches": touches,
            "edges": edges,
            "roles": roles,
            "pipeline": pipeline,
            "pending_stages": pending_stages,
            "merge_queue": merge_q,
            "intros": intros[:250],
            "gaps": gaps[:250],
        }
    finally:
        conn.close()


def export_social_loop(brain_dir: Path) -> dict:
    """Summarise Warmth -> Proof -> Bridge -> Option -> Win across the local people graph."""
    empty = {
        "present": False,
        "stages": {"warmth": None, "proof": None, "bridge": None, "option": None, "win": None},
        "stage_reasons": {
            "warmth": "No people recorded yet",
            "proof": "No people recorded yet",
            "bridge": "No people recorded yet",
            "option": "No people recorded yet",
            "win": "No people recorded yet",
        },
        "warming": [],
        "engaged": [],
        "unverified_warmth": [],
        "proofs": [],
        "pending_proofs": [],
        "bridges": [],
        "bridge_breakdown": {"intros_made": [], "potential_warm_routes": [], "exposure": []},
        "options": [],
        "raw_rooms": [],
        "wins": [],
        "active_pipeline": [],
        "recent_touches": [],
    }
    conn = _read_conn(brain_dir)
    if conn is None:
        return empty
    if not (_table_exists(conn, "entity") and _table_exists(conn, "person") and _table_exists(conn, "touch")):
        conn.close()
        return empty
    try:
        pcols = _table_cols(conn, "person")
        ws_expr = "p.warmth_source" if "warmth_source" in pcols else "NULL AS warmth_source"
        tcols = _table_cols(conn, "touch")
        tdir_expr = "direction" if "direction" in tcols else "'two_way' AS direction"

        # 1. Warmth (two-way, sourced) vs Engaged (one-way)
        two_way_touch_pids = {
            r["person_id"]
            for r in conn.execute(
                "SELECT DISTINCT person_id FROM touch WHERE COALESCE(TRIM(source_ref), '') != '' "
                + ("AND direction = 'two_way'" if "direction" in tcols else "")
            ).fetchall()
        }
        warmth_fact_pids = {
            r["entity_id"]
            for r in conn.execute(
                "SELECT DISTINCT entity_id FROM fact WHERE field = 'warmth' AND COALESCE(TRIM(source_url), '') != ''"
            ).fetchall()
        }

        people_rows = conn.execute(
            f"SELECT p.id, p.name, p.headline, p.warmth, {ws_expr}, p.verify_status "
            "FROM person p WHERE p.deleted_at IS NULL ORDER BY p.warmth DESC, p.name ASC"
        ).fetchall()
        warming: list[dict] = []
        unverified_warmth: list[dict] = []
        for r in people_rows:
            item = dict(r)
            w = int(item.get("warmth") or 0)
            has_evidence = bool((item.get("warmth_source") or "").strip()) or (item["id"] in two_way_touch_pids) or (item["id"] in warmth_fact_pids)
            if w >= 2:
                if has_evidence:
                    warming.append(item)
                else:
                    unverified_warmth.append(
                        {**item, "reason": "warmth >= 2 lacks sourced two-way evidence (touch or warmth_source)"}
                    )

        engaged_by_id: dict[str, dict] = {}
        for r in conn.execute(
            "SELECT p.id, p.name, p.headline, e.source_url AS source_ref, 'engaged_edge' AS kind "
            "FROM edge e JOIN person p ON p.id = e.dst_id "
            "WHERE e.edge_type = 'engaged' AND e.deleted_at IS NULL AND p.deleted_at IS NULL"
        ).fetchall():
            engaged_by_id[r["id"]] = dict(r)
        if "direction" in tcols:
            for r in conn.execute(
                "SELECT p.id, p.name, p.headline, t.source_ref, t.channel AS kind "
                "FROM touch t JOIN person p ON p.id = t.person_id "
                "WHERE t.direction = 'one_way' AND p.deleted_at IS NULL ORDER BY t.touched_at DESC, t.id DESC"
            ).fetchall():
                engaged_by_id.setdefault(r["id"], dict(r))
        engaged = list(engaged_by_id.values())

        # 2. Proof (verified links/screenshots/citations gate)
        proofs: list[dict] = []
        pending_proofs: list[dict] = []
        if _table_exists(conn, "proof"):
            for r in conn.execute(
                "SELECT pr.id, pr.entity_id, e.name AS entity_name, pr.title, pr.proof_kind, pr.evidence_ref, "
                "pr.verified, pr.verified_by, pr.source_url, pr.created_at "
                "FROM proof pr LEFT JOIN entity e ON e.id = pr.entity_id "
                "ORDER BY pr.verified DESC, pr.id DESC"
            ).fetchall():
                pitem = dict(r)
                if pitem["verified"] == 1 and str(pitem["evidence_ref"] or "").strip():
                    proofs.append(pitem)
                else:
                    pending_proofs.append(pitem)

        # 3. Bridge: separate intros_made, potential_warm_routes, and exposure
        intros_made: list[dict] = []
        seen_intro_keys: set[tuple[str, str]] = set()
        for r in conn.execute(
            "SELECT e.src_id, es.name AS src_name, e.dst_id, ed.name AS dst_name, e.source_url, 'intro_path' AS kind "
            "FROM edge e JOIN entity es ON es.id = e.src_id JOIN entity ed ON ed.id = e.dst_id "
            "WHERE e.edge_type = 'intro_path' AND e.deleted_at IS NULL AND es.deleted_at IS NULL AND ed.deleted_at IS NULL"
        ).fetchall():
            key = (r["src_id"], r["dst_id"])
            if key not in seen_intro_keys:
                seen_intro_keys.add(key)
                intros_made.append(dict(r))
        for r in conn.execute(
            "SELECT 'e_self' AS src_id, 'Self' AS src_name, p.id AS dst_id, p.name AS dst_name, t.source_ref AS source_url, 'intro_touch' AS kind "
            "FROM touch t JOIN person p ON p.id = t.person_id "
            "WHERE lower(t.channel) = 'intro' AND COALESCE(TRIM(t.source_ref), '') != '' AND p.deleted_at IS NULL"
        ).fetchall():
            key = (r["src_id"], r["dst_id"])
            if key not in seen_intro_keys:
                seen_intro_keys.add(key)
                intros_made.append(dict(r))

        nodes, adj = _build_adj(conn)
        potential_warm_routes: list[dict] = []
        exposure: list[dict] = []
        for r in people_rows:
            paths = _dijkstra_paths(nodes, adj, "e_self", r["id"], max_depth=4, max_paths=2)
            if not paths:
                continue
            warm_paths = [p for p in paths if _classify_path(p) == "warm"]
            if warm_paths:
                uses_shared_org = any(any(h.get("edge_type") == "role_at" for h in p.get("hops", ())) for p in warm_paths)
                potential_warm_routes.append(
                    {
                        "id": r["id"],
                        "name": r["name"],
                        "headline": r["headline"] or "",
                        "paths": warm_paths,
                        "uses_shared_org": uses_shared_org,
                    }
                )
            else:
                exposure.append(
                    {
                        "id": r["id"],
                        "name": r["name"],
                        "headline": r["headline"] or "",
                        "paths": paths,
                        "reason": "attended or shared org alone (not a warm Bridge)",
                    }
                )

        # 4. Option: qualified doors/opportunities (never raw spotted rooms)
        rcols = _table_cols(conn, "event_room")
        ds_expr = "door_status" if "door_status" in rcols else "'spotted' AS door_status"
        rsrc_expr = "source_url" if "source_url" in rcols else "NULL AS source_url"
        room_rows = [
            dict(r)
            for r in conn.execute(
                f"SELECT id, name, starts_at, location, room_kind, {ds_expr}, url, {rsrc_expr} FROM event_room "
                "ORDER BY COALESCE(starts_at, '') DESC, name ASC"
            ).fetchall()
        ]
        options: list[dict] = [r for r in room_rows if r.get("door_status") in OPEN_OPTION_DOOR_STATUSES]
        raw_rooms: list[dict] = [r for r in room_rows if r.get("door_status") not in OPEN_OPTION_DOOR_STATUSES]
        for op_row in conn.execute(
            "SELECT id, name, attrs_json FROM entity WHERE kind = 'opportunity' AND deleted_at IS NULL ORDER BY name ASC"
        ).fetchall():
            options.append({"id": op_row["id"], "name": op_row["name"], "starts_at": None, "room_kind": "opportunity", "door_status": "opportunity"})

        # 5. Win: confirmed outcomes ONLY (never active pipeline or unconfirmed outcomes)
        wins = [
            dict(r)
            for r in conn.execute(
                "SELECT pl.entity_id, e.name, pl.stage, pl.next_step, pl.due_date, ph.source_ref "
                "FROM pipeline pl JOIN entity e ON e.id = pl.entity_id "
                "JOIN pipeline_history ph ON ph.entity_id = pl.entity_id "
                "WHERE e.deleted_at IS NULL AND pl.stage = 'outcome' "
                "AND ph.stage = 'outcome' AND ph.status = 'confirmed' AND COALESCE(TRIM(ph.source_ref), '') != '' "
                "GROUP BY pl.entity_id ORDER BY pl.updated_at DESC, e.name ASC"
            ).fetchall()
        ]
        win_ids = {w["entity_id"] for w in wins}
        active_pipeline = [
            dict(r)
            for r in conn.execute(
                "SELECT pl.entity_id, e.name, pl.stage, pl.next_step, pl.due_date, pl.updated_at "
                "FROM pipeline pl JOIN entity e ON e.id = pl.entity_id "
                "WHERE e.deleted_at IS NULL ORDER BY COALESCE(pl.due_date, '9999-99-99') ASC, e.name ASC"
            ).fetchall()
            if r["entity_id"] not in win_ids
        ]

        touches_count = conn.execute(
            "SELECT COUNT(*) FROM touch t JOIN person p ON p.id = t.person_id WHERE p.deleted_at IS NULL"
        ).fetchone()[0]
        recent_touches = [
            dict(r)
            for r in conn.execute(
                f"SELECT t.touched_at, p.name AS person_name, t.channel, {tdir_expr}, t.summary, t.next_step, t.source_ref "
                "FROM touch t JOIN person p ON p.id = t.person_id "
                "WHERE p.deleted_at IS NULL ORDER BY t.touched_at DESC, t.id DESC LIMIT 30"
            ).fetchall()
        ]

        bridge_total = len(intros_made) + len(potential_warm_routes)
        stages = {
            "warmth": len(warming) if warming else None,
            "touches": touches_count,
            "proof": len(proofs) if proofs else None,
            "bridge": bridge_total if bridge_total > 0 else None,
            "option": len(options) if options else None,
            "win": len(wins) if wins else None,
        }
        stage_reasons = {
            "warmth": (
                f"{len(warming)} verified two-way warm contact(s)"
                if warming
                else (
                    f"{len(unverified_warmth)} warmth record(s) lack sourced two-way evidence"
                    if unverified_warmth
                    else "No sourced two-way warmth (>=2) recorded yet"
                )
            ),
            "proof": (
                f"{len(proofs)} verified proof artifact(s)"
                if proofs
                else (
                    f"{len(pending_proofs)} proof candidate(s) awaiting verification"
                    if pending_proofs
                    else "No verified proof artifacts (links, screenshots, or citations) recorded yet"
                )
            ),
            "bridge": (
                f"{len(intros_made)} intro(s) made · {len(potential_warm_routes)} potential warm route(s)"
                if bridge_total > 0
                else (
                    f"{len(exposure)} exposure-only contact(s) — attended or shared org alone is not a warm Bridge"
                    if exposure
                    else "No intros made or warm interpersonal routes recorded yet"
                )
            ),
            "option": (
                f"{len(options)} qualified option(s) (invited/tentative/booked)"
                if options
                else (
                    f"{len(raw_rooms)} raw room(s) spotted — raw rooms are not Options until invited/tentative/booked"
                    if raw_rooms
                    else "No qualified options or doors recorded yet"
                )
            ),
            "win": (
                f"{len(wins)} confirmed outcome(s)"
                if wins
                else (
                    f"{len(active_pipeline)} active/pending pipeline item(s) — active pipeline is not a Win"
                    if active_pipeline
                    else "No confirmed outcomes recorded yet"
                )
            ),
        }

        return {
            "present": True,
            "stages": stages,
            "stage_reasons": stage_reasons,
            "warming": warming[:40],
            "engaged": engaged[:40],
            "unverified_warmth": unverified_warmth[:40],
            "proofs": proofs[:40],
            "pending_proofs": pending_proofs[:40],
            "bridges": potential_warm_routes[:40],
            "bridge_breakdown": {
                "intros_made": intros_made[:40],
                "potential_warm_routes": potential_warm_routes[:40],
                "exposure": exposure[:40],
            },
            "options": options[:40],
            "raw_rooms": raw_rooms[:40],
            "wins": wins[:40],
            "active_pipeline": active_pipeline[:40],
            "recent_touches": recent_touches,
        }
    finally:
        conn.close()


def snapshot_people(brain_dir: Path, *, out_path: Path | None = None) -> dict:
    """Create a verified atomic SQLite backup snapshot for safe Syncthing syncing."""
    db = people_db_path(brain_dir)
    if not db.is_file():
        raise PeopleError("people.sqlite not initialised yet")
    dest = Path(out_path).expanduser() if out_path else (brain_dir / "snapshots" / "people-latest.sqlite")
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".tmp")
    if tmp.exists():
        tmp.unlink()

    src_conn = sqlite3.connect(f"file:{db.resolve()}?mode=ro", uri=True, timeout=15.0)
    dst_conn = sqlite3.connect(str(tmp), timeout=15.0)
    try:
        src_conn.backup(dst_conn)
        qc = dst_conn.execute("PRAGMA quick_check").fetchone()
        if not qc or str(qc[0]).lower() != "ok":
            raise PeopleError(f"snapshot failed PRAGMA quick_check: {qc[0] if qc else 'no result'}")
    except Exception:
        dst_conn.close()
        if tmp.exists():
            tmp.unlink()
        raise
    finally:
        src_conn.close()
    dst_conn.close()
    os.replace(tmp, dest)
    return {
        "snapshot": str(dest),
        "size_bytes": dest.stat().st_size,
        "quick_check": "ok",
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
        raise PeopleError(f"invalid or non-http(s) URL for enrichment: {raw_url}")
    host = (parsed.hostname or "").lower()
    if any(host == b or host.endswith("." + b) for b in BLOCKED_ENRICH_HOSTS):
        raise PeopleError(f"refused: automated enrichment does not query {host}")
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
        raise PeopleError(f"unknown adapter '{adapter}'; expected webfetch or wayback")

    conn = _read_conn(brain_dir)
    if conn is None:
        raise PeopleError("people.sqlite not initialised yet")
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
        raise PeopleError(f"no URL on record for '{ename}'; pass --url")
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
                    raise PeopleError(f"blocked by robots.txt for {safe_url}")
            except PeopleError:
                raise
            except Exception:
                pass  # robots.txt unreachable; proceed conservatively on explicit user-requested public page
        status, html_text = fetcher(safe_url) if fetcher is not None else _default_fetch(safe_url, timeout=timeout)
        if status >= 400:
            raise PeopleError(f"webfetch returned HTTP {status} for {safe_url}")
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
            raise PeopleError(f"wayback returned HTTP {status}")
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
            raise PeopleError("keep and drop resolve to the same person")
        if "e_self" in (keep_id, drop_id):
            raise PeopleError("refused: cannot merge e_self")

        conn.execute("UPDATE role SET person_id = ? WHERE person_id = ?", (keep_id, drop_id))
        conn.execute("UPDATE touch SET person_id = ? WHERE person_id = ?", (keep_id, drop_id))
        conn.execute("UPDATE fact SET entity_id = ? WHERE entity_id = ?", (keep_id, drop_id))
        conn.execute("UPDATE signal SET entity_id = ? WHERE entity_id = ?", (keep_id, drop_id))
        conn.execute("UPDATE proof SET entity_id = ? WHERE entity_id = ?", (keep_id, drop_id))
        conn.execute("UPDATE pipeline_history SET entity_id = ? WHERE entity_id = ?", (keep_id, drop_id))
        keep_pipe = conn.execute("SELECT 1 FROM pipeline WHERE entity_id = ?", (keep_id,)).fetchone()
        if keep_pipe:
            conn.execute("DELETE FROM pipeline WHERE entity_id = ?", (drop_id,))
        else:
            conn.execute("UPDATE pipeline SET entity_id = ? WHERE entity_id = ?", (keep_id, drop_id))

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
        raise PeopleError(f"import file not found: {file_path}")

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

    init_people(brain_dir)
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
