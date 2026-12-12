"""Read-only HTTP server for the Khudi Two-Voice Hub UI & Codex UI (zero external deps)."""
from __future__ import annotations

import functools
import json
import mimetypes
import sqlite3
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

from .wisdoms import lint as run_lint

UI_ROOT = Path(__file__).resolve().parent / "ui"
WHITELIST_MD = frozenset({"WISDOM.md", "playbooks.md", "log.md", "index.md", "dreams.md"})

mimetypes.add_type("font/woff2", ".woff2")
mimetypes.add_type("image/svg+xml", ".svg")


def _export_codex_json(brain_dir: Path) -> dict:
    """Read brain/codex.sqlite in read-only mode; never expose emails or dnc_hash."""
    db = brain_dir / "codex.sqlite"
    if not db.is_file():
        return {"present": False, "counts": {}, "people": [], "orgs": [], "rooms": [], "touches": []}
    conn = sqlite3.connect(f"file:{db.resolve()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        people = [
            dict(r)
            for r in conn.execute(
                "SELECT id, name, headline, location, warmth, verify_status FROM person "
                "WHERE deleted_at IS NULL ORDER BY warmth DESC, name ASC LIMIT 200"
            ).fetchall()
        ]
        orgs = [
            dict(r)
            for r in conn.execute(
                "SELECT id, name, sector, website FROM org "
                "WHERE deleted_at IS NULL ORDER BY name ASC LIMIT 200"
            ).fetchall()
        ]
        rooms = [
            dict(r)
            for r in conn.execute(
                "SELECT id, name, starts_at, location, room_kind FROM event_room "
                "ORDER BY COALESCE(starts_at, '') DESC, name ASC LIMIT 100"
            ).fetchall()
        ]
        touches = [
            dict(r)
            for r in conn.execute(
                "SELECT t.touched_at, p.name AS person_name, t.channel, t.summary "
                "FROM touch t JOIN person p ON p.id = t.person_id "
                "WHERE p.deleted_at IS NULL ORDER BY t.touched_at DESC, t.id DESC LIMIT 100"
            ).fetchall()
        ]
        edge_count = conn.execute("SELECT COUNT(*) FROM edge WHERE deleted_at IS NULL").fetchone()[0]
        counts = {
            "people": conn.execute("SELECT COUNT(*) FROM person WHERE deleted_at IS NULL").fetchone()[0],
            "orgs": conn.execute("SELECT COUNT(*) FROM org WHERE deleted_at IS NULL").fetchone()[0],
            "rooms": conn.execute("SELECT COUNT(*) FROM event_room").fetchone()[0],
            "edges": edge_count,
            "touches": conn.execute("SELECT COUNT(*) FROM touch").fetchone()[0],
        }
        return {"present": True, "counts": counts, "people": people, "orgs": orgs, "rooms": rooms, "touches": touches}
    finally:
        conn.close()


class KhudiUIHandler(BaseHTTPRequestHandler):
    """Serve static Hub UI + Codex UI assets + whitelisted read-only brain data."""

    def __init__(self, *args, brain_dir: Path, prof_cfg: dict, **kwargs) -> None:
        self.brain_dir = brain_dir
        self.prof_cfg = prof_cfg
        super().__init__(*args, **kwargs)

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        return  # quiet by default

    def _send_bytes(self, body: bytes, content_type: str, status: int = HTTPStatus.OK) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        path = unquote(self.path.split("?", 1)[0])

        if path in ("/", "/index.html"):
            self._send_bytes((UI_ROOT / "index.html").read_bytes(), "text/html; charset=utf-8")
            return

        if path in ("/codex", "/codex/", "/codex/index.html"):
            self._send_bytes((UI_ROOT / "codex.html").read_bytes(), "text/html; charset=utf-8")
            return

        if path == "/api/codex.json":
            payload = json.dumps(_export_codex_json(self.brain_dir), sort_keys=True).encode("utf-8")
            self._send_bytes(payload, "application/json; charset=utf-8")
            return

        if path == "/lint.json":
            warns, _ = run_lint(
                self.brain_dir,
                read_only=True,
                pronoun_name=self.prof_cfg.get("pronoun_name"),
                preferred_pronouns=self.prof_cfg.get("pronouns", "they/them"),
            )
            payload = json.dumps({"warnings": len(warns), "tool": "khudi lint"}, sort_keys=True).encode("utf-8")
            self._send_bytes(payload, "application/json; charset=utf-8")
            return

        if path.startswith("/md/"):
            fname = path[len("/md/"):]
            if fname not in WHITELIST_MD:
                self._send_bytes(b"Not found\n", "text/plain; charset=utf-8", HTTPStatus.NOT_FOUND)
                return
            target = self.brain_dir / fname
            if not target.exists():
                self._send_bytes(b"", "text/markdown; charset=utf-8")
                return
            self._send_bytes(target.read_bytes(), "text/markdown; charset=utf-8")
            return

        # Confine static asset reads strictly to UI_ROOT
        rel = path.lstrip("/")
        candidate = (UI_ROOT / rel).resolve()
        try:
            candidate.relative_to(UI_ROOT.resolve())
        except ValueError:
            self._send_bytes(b"Forbidden\n", "text/plain; charset=utf-8", HTTPStatus.FORBIDDEN)
            return
        if not candidate.is_file():
            self._send_bytes(b"Not found\n", "text/plain; charset=utf-8", HTTPStatus.NOT_FOUND)
            return
        ctype, _ = mimetypes.guess_type(str(candidate))
        if ctype and ctype.startswith("text/"):
            ctype += "; charset=utf-8"
        self._send_bytes(candidate.read_bytes(), ctype or "application/octet-stream")


def serve_ui(brain_dir: Path, prof_cfg: dict, *, host: str = "127.0.0.1", port: int = 8420) -> int:
    """Start the local Two-Voice Hub & Codex UI HTTP server until Ctrl-C."""
    handler = functools.partial(KhudiUIHandler, brain_dir=brain_dir, prof_cfg=prof_cfg)
    httpd = ThreadingHTTPServer((host, port), handler)
    print(f"khudi ui listening on http://{host}:{port}/ (codex: http://{host}:{port}/codex/ · brain: {brain_dir})")
    print("Read-only view. Press Ctrl-C to stop.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        httpd.server_close()
    return 0
