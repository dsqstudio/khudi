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
from .layers import list_installed_layers
from .nudges import backup_status, dreaming_status
from .wisdoms import lint as run_lint

UI_ROOT = Path(__file__).resolve().parent / "ui"
WHITELIST_MD = frozenset({"WISDOM.md", "playbooks.md", "log.md", "index.md", "dreams.md"})

mimetypes.add_type("font/woff2", ".woff2")
mimetypes.add_type("image/svg+xml", ".svg")


def _export_hub_json(brain_dir: Path, prof_cfg: dict) -> dict:
    """Build live read-only app cards for the `/` Hub launcher."""
    try:
        warns, ids = run_lint(
            brain_dir,
            read_only=True,
            pronoun_name=prof_cfg.get("pronoun_name"),
            preferred_pronouns=prof_cfg.get("pronouns", "they/them"),
        )
    except FileNotFoundError:
        warns, ids = ["core brain files missing"], set()
    dream = dreaming_status(brain_dir) if brain_dir.is_dir() else {"due": False, "last_dream": None, "new_entries": 0}
    bk = backup_status(brain_dir) if brain_dir.is_dir() else {"due": False, "detail": "n/a"}
    cx = export_codex_snapshot(brain_dir)
    soc = export_social_loop(brain_dir)

    apps = [
        {
            "slug": "wisdoms",
            "name": "Wisdoms",
            "badge": "Two-Voice",
            "health": "warn" if warns else "up",
            "description": "Your verbatim decisions, corrections, and tastes alongside each agent's labelled read, playbooks, and dreaming passes.",
            "summary": f"{len(ids)} log entries · {len(warns)} lint warning(s)",
            "links": [{"label": "Open Wisdoms", "path": "/wisdoms/"}],
        },
        {
            "slug": "codex",
            "name": "Codex",
            "badge": "6-tab Graph",
            "health": "up" if cx.get("present") else "warn",
            "description": "Local SQLite relationship, organisation, Dijkstra warm-intro path, pipeline confirmation, and event-room explorer.",
            "summary": (
                f"{cx['counts'].get('people', 0)} people · {cx['counts'].get('orgs', 0)} orgs · "
                f"{cx['counts'].get('rooms', 0)} rooms · {cx['counts'].get('intros', 0)} intros"
                if cx.get("present")
                else "Not initialised yet (run ./khudi codex init)"
            ),
            "links": [
                {"label": "People", "path": "/codex/#/people"},
                {"label": "Intros", "path": "/codex/#/intro"},
                {"label": "Rooms", "path": "/codex/#/rooms"},
            ],
        },
        {
            "slug": "social",
            "name": "Social Loop",
            "badge": "Warmth → Win",
            "health": "up" if soc.get("present") else "warn",
            "description": "Platform-agnostic Social Capital Loop tracking Warmth, Proof, Bridge, Option, and Win without false claims.",
            "summary": (
                f"{soc['stages'].get('warmth') if soc['stages'].get('warmth') is not None else '—'} warmth · "
                f"{soc['stages'].get('proof') if soc['stages'].get('proof') is not None else '—'} proof · "
                f"{soc['stages'].get('bridge') if soc['stages'].get('bridge') is not None else '—'} bridges · "
                f"{soc['stages'].get('option') if soc['stages'].get('option') is not None else '—'} options · "
                f"{soc['stages'].get('win') if soc['stages'].get('win') is not None else '—'} wins"
                if soc.get("present")
                else "Waiting for Codex database (run ./khudi codex init)"
            ),
            "links": [{"label": "Open Social Loop", "path": "/social/"}],
        },
        {
            "slug": "health",
            "name": "Dreaming & Hygiene",
            "badge": "Reflection",
            "health": "warn" if (dream["due"] or bk["due"] or warns) else "up",
            "description": "Separate self-reflective Dreaming cadence, weekly backup posture, lint health, and local brain integrity.",
            "summary": (
                f"Dreaming {'due' if dream['due'] else 'clean'} ({dream['new_entries']} new) · Backup: {bk['detail']}"
            ),
            "links": [{"label": "Dreams & Lint", "path": "/wisdoms/#health"}],
        },
    ]
    for layer in list_installed_layers():
        ui_dir = layer.get("ui_dir")
        if not ui_dir:
            continue
        ui_meta = layer.get("ui") or {}
        missing_bins = (layer.get("deps") or {}).get("missing") or []
        summary_bits = [f"{len(layer.get('skills') or ())} skill(s)"]
        if missing_bins:
            summary_bits.append(f"missing bin: {', '.join(m['bin'] for m in missing_bins)}")
        title = ui_meta.get("title") or layer["slug"]
        apps.append(
            {
                "slug": f"layer-{layer['slug']}",
                "name": title,
                "badge": ui_meta.get("badge") or "Layer",
                "health": "warn" if missing_bins else "up",
                "description": ui_meta.get("description") or layer.get("description") or f"{title} layer view.",
                "summary": " · ".join(summary_bits),
                "links": [{"label": f"Open {title}", "path": f"/layers/{layer['slug']}/"}],
            }
        )
    return {"apps": apps}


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

        if path in ("/wisdoms", "/wisdoms/", "/wisdoms/index.html"):
            self._send_bytes((UI_ROOT / "wisdoms.html").read_bytes(), "text/html; charset=utf-8")
            return

        if path in ("/codex", "/codex/", "/codex/index.html"):
            self._send_bytes((UI_ROOT / "codex.html").read_bytes(), "text/html; charset=utf-8")
            return

        if path in ("/social", "/social/", "/social/index.html"):
            self._send_bytes((UI_ROOT / "social.html").read_bytes(), "text/html; charset=utf-8")
            return

        if path == "/api/hub.json":
            payload = json.dumps(_export_hub_json(self.brain_dir, self.prof_cfg), sort_keys=True).encode("utf-8")
            self._send_bytes(payload, "application/json; charset=utf-8")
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

        if path.startswith("/layers/"):
            rest = path[len("/layers/"):]
            parts = rest.split("/", 1)
            slug = parts[0]
            subpath = parts[1] if len(parts) > 1 else ""
            layer = next((l for l in list_installed_layers() if l.get("slug") == slug and l.get("ui_dir")), None)
            if layer is None:
                self._send_bytes(b"Not found\n", "text/plain; charset=utf-8", HTTPStatus.NOT_FOUND)
                return
            ui_root = Path(layer["ui_dir"]).resolve()
            rel = subpath.lstrip("/") or "index.html"
            if path.endswith("/"):
                rel = subpath.lstrip("/") + "index.html" if subpath.lstrip("/") else "index.html"
            candidate = (ui_root / rel).resolve()
            try:
                candidate.relative_to(ui_root)
            except ValueError:
                self._send_bytes(b"Not found\n", "text/plain; charset=utf-8", HTTPStatus.NOT_FOUND)
                return
            if not candidate.is_file():
                self._send_bytes(b"Not found\n", "text/plain; charset=utf-8", HTTPStatus.NOT_FOUND)
                return
            ctype, _ = mimetypes.guess_type(str(candidate))
            if ctype and ctype.startswith("text/"):
                ctype += "; charset=utf-8"
            self._send_bytes(candidate.read_bytes(), ctype or "application/octet-stream")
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
