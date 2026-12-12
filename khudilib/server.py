"""Read-only HTTP server for the Khudi Two-Voice Hub UI & Codex UI (zero external deps)."""
from __future__ import annotations

import functools
import json
import mimetypes
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

from .codex import export_codex_snapshot, export_social_loop
from .wisdoms import lint as run_lint

UI_ROOT = Path(__file__).resolve().parent / "ui"
WHITELIST_MD = frozenset({"WISDOM.md", "playbooks.md", "log.md", "index.md", "dreams.md"})

mimetypes.add_type("font/woff2", ".woff2")
mimetypes.add_type("image/svg+xml", ".svg")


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

        if path in ("/social", "/social/", "/social/index.html"):
            self._send_bytes((UI_ROOT / "social.html").read_bytes(), "text/html; charset=utf-8")
            return

        if path == "/api/codex.json":
            payload = json.dumps(export_codex_snapshot(self.brain_dir), sort_keys=True).encode("utf-8")
            self._send_bytes(payload, "application/json; charset=utf-8")
            return

        if path == "/api/social.json":
            payload = json.dumps(export_social_loop(self.brain_dir), sort_keys=True).encode("utf-8")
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
    print(f"khudi ui listening on http://{host}:{port}/ (codex: http://{host}:{port}/codex/ · social: http://{host}:{port}/social/ · brain: {brain_dir})")
    print("Read-only view. Press Ctrl-C to stop.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        httpd.server_close()
    return 0
