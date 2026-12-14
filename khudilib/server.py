"""Read-only HTTP server for the Khudi Khudi Hub (zero external deps)."""
from __future__ import annotations

import functools
import hmac
import json
import mimetypes
import secrets
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote

from . import people as people_mod
from .people import PeopleError, export_people, export_social_loop
from .evals import tested
from .layers import layer_on, list_installed_layers
from .nudges import backup_status, dreaming_status
from .wisdoms import lint as run_lint

_PAGE_SECRET = secrets.token_bytes(32)
UI_ROOT = Path(__file__).resolve().parent / "ui"
WHITELIST_MD = frozenset({"WISDOM.md", "playbooks.md", "log.md", "index.md", "dreams.md", "open-loops.md", "week-ahead.md"})

mimetypes.add_type("font/woff2", ".woff2")
mimetypes.add_type("image/svg+xml", ".svg")


def _scrub_dnc(brain_dir: Path, text: str) -> str:
    """Apply DNC scrubbing defensively when people.scrub_dnc_text is available."""
    try:
        return people_mod.scrub_dnc_text(brain_dir, text)
    except PeopleError as exc:
        return f"Hidden: the do-not-contact list cannot be read. {exc}\n"


def layer_page_key(slug: str) -> str:
    """This run's secret part of one layer's page address. Each layer has its own, so they cannot read each other."""
    return hmac.new(_PAGE_SECRET, slug.encode("utf-8"), "sha256").hexdigest()[:32]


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
    bk = backup_status(brain_dir) if brain_dir.is_dir() else {"due": False, "detail": "n/a", "last_backup": None}
    try:
        cx, soc = export_people(brain_dir), export_social_loop(brain_dir)
    except PeopleError:  # an old contacts file is waiting to be repaired; `khudi doctor` explains
        cx, soc = {"present": False}, {"present": False, "stages": {}}

    def stage(name: str) -> str:
        n = soc["stages"].get(name)
        return "—" if n is None else str(n)

    apps = [
        {
            "slug": "wisdoms",
            "name": "Memory",
            "badge": "Two voices",
            "health": "warn" if warns else "up",
            "description": "Your own words on one side, your AI's reading on the other, and the principles they add up to.",
            "summary": f"{len(ids)} entries" + (f" · {len(warns)} to tidy" if warns else ""),
            "links": [{"label": "Open memory", "path": "/wisdoms/"}],
        },
    ]
    if layer_on("people"):
        apps += [
            {
                "slug": "people",
                "name": "People",
                "badge": "People layer",
                "health": "up" if cx.get("present") else "warn",
                "description": "Who you know, how you met, and who can introduce you.",
                "summary": (
                    f"{cx['counts'].get('people', 0)} people · {cx['counts'].get('orgs', 0)} organisations · {cx['counts'].get('rooms', 0)} event{'' if cx['counts'].get('rooms') == 1 else 's'}"
                    if cx.get("present")
                    else "Nobody yet. Tell your AI about someone you met"
                ),
                "links": [
                    {"label": "People", "path": "/people/#/people"},
                    {"label": "Introductions", "path": "/people/#/intro"},
                    {"label": "Events", "path": "/people/#/rooms"},
                ],
            },
            {
                "slug": "social",
                "name": "Social loop",
                "badge": "People layer",
                "health": "up" if soc.get("present") else "warn",
                "description": "Warmth, proof, bridges, options, and wins, each with its own evidence.",
                "summary": (
                    " · ".join(f"{stage(k)} {label}" for k, label in (("warmth", "warm"), ("proof", "proof"), ("bridge", "bridges"), ("option", "options"), ("win", "wins")))
                    if soc.get("present")
                    else "Starts with your first contact"
                ),
                "links": [{"label": "Open the loop", "path": "/social/"}],
            },
        ]
    apps.append(
        {
            "slug": "health",
            "name": "Dreaming and upkeep",
            "badge": "Reflection",
            "health": "warn" if (dream["due"] or bk["due"] or warns) else "up",
            "description": "When your AI last looked for patterns, and when you last backed up.",
            "summary": f"{'reflection due' if dream['due'] else 'last reflection ' + dream['last_dream'] if dream['last_dream'] else 'no reflection yet'} · {dream['new_entries']} new · {'backed up' if bk['last_backup'] else 'never backed up'}",
            "links": [{"label": "See details", "path": "/wisdoms/#health"}],
        }
    )
    live_loops = _count_live_open_loops(brain_dir) if layer_on("day") else None
    if live_loops is not None:
        apps.append(
            {
                "slug": "open-loops",
                "name": "Open loops",
                "badge": "Day layer",
                "health": "up",
                "description": "Errands, tickets, and replies you are waiting on.",
                "summary": f"{live_loops} open",
                "links": [{"label": "Open the list", "path": "/wisdoms/#open-loops"}],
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
                "tested": tested(Path(layer["path"])) if layer.get("exists") else "",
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
    """Serve static the Hub + whitelisted read-only brain data."""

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
        if path == "/codex" or path.startswith("/codex/"):  # bookmarks from before 0.7
            self.send_response(HTTPStatus.MOVED_PERMANENTLY)
            self.send_header("Location", "/people/")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return

        if path in ("/", "/index.html"):
            self._send_bytes((UI_ROOT / "index.html").read_bytes(), "text/html; charset=utf-8")
            return

        if path in ("/wisdoms", "/wisdoms/", "/wisdoms/index.html"):
            self._send_bytes((UI_ROOT / "wisdoms.html").read_bytes(), "text/html; charset=utf-8")
            return

        if path in ("/people", "/people/", "/people/index.html"):
            self._send_bytes((UI_ROOT / "people.html").read_bytes(), "text/html; charset=utf-8")
            return

        if path in ("/social", "/social/", "/social/index.html"):
            self._send_bytes((UI_ROOT / "social.html").read_bytes(), "text/html; charset=utf-8")
            return

        if path == "/api/hub.json":
            payload = json.dumps(_export_hub_json(self.brain_dir, self.prof_cfg), sort_keys=True).encode("utf-8")
            self._send_bytes(payload, "application/json; charset=utf-8")
            return

        if path == "/api/people.json":
            payload = json.dumps(export_people(self.brain_dir), sort_keys=True).encode("utf-8")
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
            # A layer page is sandboxed, so its requests look like any other website's. What tells them apart is this
            # run's secret in the address: opening the page adds it, and only the page itself can see it.
            if not hmac.compare_digest(subpath.split("/", 1)[0].encode("utf-8"), layer_page_key(slug).encode("utf-8")):
                opening = self.headers.get("Sec-Fetch-Mode", "navigate") == "navigate" and not self.headers.get("Origin")
                if not opening:
                    self._send_bytes(b"Forbidden\n", "text/plain; charset=utf-8", HTTPStatus.FORBIDDEN)
                    return
                self.send_response(HTTPStatus.FOUND)
                self.send_header("Location", f"/layers/{quote(slug)}/{layer_page_key(slug)}/{quote(subpath)}")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            subpath = subpath.partition("/")[2]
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
    """Start the local Hub until Ctrl-C."""
    handler = functools.partial(KhudiUIHandler, brain_dir=brain_dir, prof_cfg=prof_cfg)
    httpd = ThreadingHTTPServer((host, port), handler)
    print(f"Khudi Hub: http://{host}:{port}/ (brain: {brain_dir})")
    print("Read-only view. Press Ctrl-C to stop.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        httpd.server_close()
    return 0
