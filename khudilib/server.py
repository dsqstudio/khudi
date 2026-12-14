"""Read-only HTTP server for the Khudi Two-Voice Hub UI & Codex UI (zero external deps)."""
from __future__ import annotations

import functools
import json
import mimetypes
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

from . import codex as codex_mod
from .codex import export_codex_snapshot, export_social_loop
from .layers import list_installed_layers
from .nudges import backup_status, dreaming_status
from .wisdoms import lint as run_lint

UI_ROOT = Path(__file__).resolve().parent / "ui"
WHITELIST_MD = frozenset({"WISDOM.md", "playbooks.md", "log.md", "index.md", "dreams.md", "open-loops.md", "week-ahead.md"})

mimetypes.add_type("font/woff2", ".woff2")
mimetypes.add_type("image/svg+xml", ".svg")


def _scrub_dnc(brain_dir: Path, text: str) -> str:
    """Apply DNC scrubbing defensively when codex.scrub_dnc_text is available."""
    fn = getattr(codex_mod, "scrub_dnc_text", None)
    return fn(brain_dir, text) if callable(fn) else text


def _count_live_open_loops(brain_dir: Path) -> int | None:
    """Count active table rows under `## Live` in open-loops.md (excluding DONE / QUALIFIED OUT)."""
    p = brain_dir / "open-loops.md"
    if not p.is_file():
        return None
    in_live = False
    seen_header = False
    count = 0
    for raw in p.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if line.startswith("## "):
            if in_live:
                break
            if line[3:].strip().lower() == "live":
                in_live = True
            continue
        if not in_live or not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if not seen_header:
            seen_header = True
            continue
        if all(set(c) <= set("-: ") for c in cells):
            continue
        if not any(cells):
            continue
        status = cells[0].strip("`* ").upper()
        if status in {"DONE", "QUALIFIED OUT"}:
            continue
        count += 1
    return count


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
                else "Not initialised yet (run khudi codex init)"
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
                else "Waiting for Codex database (run khudi codex init)"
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
    live_loops = _count_live_open_loops(brain_dir)
    if live_loops is not None:
        apps.append(
            {
                "slug": "open-loops",
                "name": "Live Tasks",
                "badge": "Open Loops",
                "health": "up",
                "description": "Active keep-up board for pending tickets, buys, hunts, diary holds, sends, and waits.",
                "summary": f"{live_loops} active loop(s) in open-loops.md",
                "links": [{"label": "Open Live Tasks", "path": "/wisdoms/#open-loops"}],
            }
        )
    layers_summary: list[dict] = []
    for layer in list_installed_layers():
        ui_dir = layer.get("ui_dir")
        missing_bins = (layer.get("deps") or {}).get("missing") or []
        skills = list(layer.get("skills") or ())
        layers_summary.append(
            {
                "slug": layer.get("slug", ""),
                "name": layer.get("name") or layer.get("slug", ""),
                "spec": layer.get("spec") or layer.get("slug", ""),
                "version": layer.get("version") or "",
                "description": layer.get("description") or "",
                "skills": skills,
                "has_ui": bool(ui_dir),
                "has_tools": bool(layer.get("tools_dir")),
                "missing_bins": [m["bin"] for m in missing_bins],
            }
        )
        if not ui_dir:
            continue
        ui_meta = layer.get("ui") or {}
        summary_bits = [f"{len(skills)} skill(s)"]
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
    return {"apps": apps, "layers": layers_summary}


class KhudiUIHandler(BaseHTTPRequestHandler):
    """Serve static Hub UI + Codex UI assets + whitelisted read-only brain data."""

    def __init__(self, *args, brain_dir: Path, prof_cfg: dict, **kwargs) -> None:
        self.brain_dir = brain_dir
        self.prof_cfg = prof_cfg
        super().__init__(*args, **kwargs)

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        return  # quiet by default

    def _send_bytes(self, body: bytes, content_type: str, status: int = HTTPStatus.OK, extra: dict | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        for key, val in (extra or {}).items():
            self.send_header(key, val)
        self.end_headers()
        self.wfile.write(body)

    def _host_allowed(self) -> bool:
        """On a loopback bind, accept only loopback names so a website cannot reach the Hub by DNS rebinding."""
        loopback = ("127.0.0.1", "localhost", "::1")
        if self.server.server_address[0] not in loopback:
            return True
        host = (self.headers.get("Host") or "").strip().lower()
        return host.rsplit(":", 1)[0].strip("[]") in loopback or host in loopback

    def do_GET(self) -> None:  # noqa: N802
        if not self._host_allowed():
            self._send_bytes(b"Forbidden host\n", "text/plain; charset=utf-8", HTTPStatus.FORBIDDEN)
            return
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
            scrubbed = _scrub_dnc(self.brain_dir, target.read_text(encoding="utf-8", errors="replace"))
            self._send_bytes(scrubbed.encode("utf-8"), "text/markdown; charset=utf-8")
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
            # The sandbox gives layer pages their own origin: they load their own files but cannot read brain data.
            self._send_bytes(
                candidate.read_bytes(),
                ctype or "application/octet-stream",
                extra={"Content-Security-Policy": "sandbox allow-scripts allow-popups", "Access-Control-Allow-Origin": "*"},
            )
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
