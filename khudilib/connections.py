"""Portable MCP settings. Only trusted user configuration can authorise a server."""
from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

from .config import ConfigError, _edit, _parse_simple_toml, khudi_home, load_config
from .harnesses import HARNESSES, _put, khudi_command, resolve_harness_paths


def catalogue() -> Path:
    """Legacy groups are inventory only, never authority to install a server."""
    return Path.home() / ".cursor/mcp-fleet/fleet.json"


def _names(values: object) -> list[str]:
    if not isinstance(values, list) or any(not isinstance(x, str) or not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*", x) for x in values):
        raise ValueError
    return values


def profiles() -> dict:
    path = catalogue()
    if not path.exists():
        return {}
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
        servers = set(_names(list(doc["servers"].keys())))
        recipes = doc["profiles"]
        _names(list(recipes.keys()))
        for recipe in recipes.values():
            chosen = _names(recipe["servers"])
            if not chosen or not set(chosen) <= servers:
                raise ValueError
            if "targets" in recipe:
                _names(recipe["targets"])
        return recipes
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        raise ConfigError("Cannot read MCP catalogue. Check the profiles, targets and server names.") from None


def paths() -> dict[str, Path]:
    home = Path.home()
    return {
        "codex": Path(os.environ.get("CODEX_HOME") or home / ".codex") / "config.toml",
        "claude": Path(os.environ["CLAUDE_CONFIG_DIR"]) / ".claude.json" if os.environ.get("CLAUDE_CONFIG_DIR") else home / ".claude.json",
        "cursor": home / ".cursor/mcp.json",
        "antigravity": home / ".gemini/config/mcp_config.json",
        "hermes": Path(os.environ.get("HERMES_HOME") or home / ".hermes") / "config.yaml",
    }


def _configured(app: str, path: Path) -> set[str] | None:
    """User configuration only. Unknown formats must never look like missing servers."""
    try:
        raw = path.read_text(encoding="utf-8").strip()
        if not raw:
            return set()
        if app == "hermes":
            # Only the simple block style we can recognise without a YAML dependency.
            if raw.startswith("{"):
                doc = json.loads(raw)
            else:
                if not re.search(r"(?m)^mcp_servers:[ \t]*$", raw):
                    return None if "mcp_servers" in raw else set()
                block = re.split(r"(?m)^mcp_servers:[ \t]*$", raw, maxsplit=1)[1]
                block = re.split(r"(?m)^[^ #\n]", block)[0]
                names = re.findall(r"(?m)^  ([\w.-]+):[ \t]*$", block)
                if not names or re.search(r"(?m)^ +(?:enabled|disabled):|^  [^ #\n][^\n]*:[ \t]*\S", block):
                    return None
                return set(names)
        else:
            doc = _parse_simple_toml(raw) if app == "codex" else json.loads(raw)
        entries = doc.get("mcp_servers" if app in ("codex", "hermes") else "mcpServers", {})
        return {n for n, v in entries.items() if v.get("enabled") is not False and not v.get("disabled")}
    except FileNotFoundError:
        return set()
    except (ValueError, TypeError, OSError, AttributeError, IndexError):
        return None


def show(name: str | None = None) -> None:
    recipes = profiles()
    if not recipes:
        print("No legacy groups found. Run khudi mcp list for portable servers.")
        return
    if name and name not in recipes:
        raise ConfigError("Unknown MCP profile. Run khudi mcp profiles to see your choices.")
    print("MCP profiles · user settings only · connections untested")
    if not name:
        for key, recipe in sorted(recipes.items()):
            targets = ", ".join(recipe.get("targets", ["unrestricted"])) or "none"
            count = len(recipe["servers"])
            print(f"  {key:<20} {count} {'server' if count == 1 else 'servers'}   {targets}")
        print("Inspect a profile with khudi mcp profiles NAME.")
        return
    recipe = recipes[name]
    wanted = set(recipe["servers"])
    print(f"{name} · " + ", ".join(sorted(wanted)))
    locations = paths()
    shown = False
    for spec in HARNESSES:
        path = locations.get(spec.id)
        if not (path and path.exists()) and not resolve_harness_paths(spec)[0]:
            continue
        if "targets" in recipe and spec.id not in recipe["targets"]:
            state = "excluded by profile"
        elif not path:
            state = "unsupported"
        elif (configured := _configured(spec.id, path)) is None:
            state = "unverified settings"
        elif missing := wanted - configured:
            state = "missing " + ", ".join(sorted(missing))
        else:
            state = "all names configured"
        print(f"  {spec.label:<16} {state}")
        shown = True
    if not shown:
        print("  No supported AI apps detected.")


def declarations() -> dict:
    """A command and its arguments, or an HTTPS endpoint. Never read this from layers."""
    executable, *args = shlex.split(khudi_command())
    memory = {"command": executable, "args": [*args, "mcp"]}
    if os.environ.get("KHUDI_HOME"):
        memory["env"] = {"KHUDI_HOME": str(khudi_home().resolve())}
    servers = {"khudi": (memory, set(paths()))}
    try:
        for name, spec in load_config().get("mcp", {}).items():
            if name == "khudi" or not re.fullmatch("[a-zA-Z0-9_-]+", name):
                raise ValueError
            apps = set(_names(spec.get("apps", list(paths()))))
            if not apps or not apps <= paths().keys():
                raise ValueError
            fields = set(spec) - {"apps"}
            if fields == {"url"}:
                if not isinstance(spec["url"], str) or re.search(r"\s", spec["url"]):
                    raise ValueError
                parsed = urlsplit(spec["url"])
                if parsed.scheme != "https" or not parsed.hostname or parsed.username is not None or parsed.query or parsed.fragment:
                    raise ValueError
                entry = {"url": spec["url"]}
            elif fields in ({"command"}, {"command", "args"}):
                command, args = spec["command"], spec.get("args", [])
                if not isinstance(command, str) or not command or not isinstance(args, list) or not all(isinstance(a, str) for a in args):
                    raise ValueError
                entry = {"command": shutil.which(command) or command, "args": args}
            else:
                raise ValueError
            servers[name] = (entry, apps)
    except (ValueError, AttributeError, TypeError):
        raise ConfigError("Check [mcp.NAME] in khudi.toml. Use a public HTTPS url or command and args, plus optional apps.") from None
    return servers


def _native(app: str, entry: dict) -> dict:
    if "url" in entry:
        if app == "antigravity":
            return {"serverUrl": entry["url"]}
        if app == "claude":
            return {"type": "http", **entry}
    return entry


def _hermes(path: Path, name: str, entry: dict) -> str:
    """Let Hermes preserve comments and unrelated settings in an existing YAML file."""
    def config(*words):
        return subprocess.run(["hermes", "config", *words], cwd=path.parent, timeout=20, umask=0o077,
                              env={**os.environ, "HERMES_HOME": str(path.parent)}, stdin=subprocess.DEVNULL,
                              capture_output=True, text=True)

    def read():
        result = config("get", "mcp_servers", "--json")
        if result.returncode == 1 and result.stderr.strip() == "Config key not set: mcp_servers" and not result.stdout:
            return {}
        if result.returncode or result.stderr.strip():
            raise ValueError
        settings = json.loads(result.stdout)
        if not isinstance(settings, dict):
            raise ValueError
        return settings

    existing = read()
    if name in existing:
        return "configured" if existing[name] == entry else "kept existing"
    result = config("set", "mcp_servers." + name, json.dumps(entry))
    if result.returncode or read().get(name) != entry:
        raise ValueError
    return "added"


def _unique(pairs: list) -> dict:
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate settings key")
    return obj


def _register(app: str, path: Path, name: str, entry: dict, apply: bool) -> str:
    """Only add missing names. Never replace a disabled or differently configured server."""
    if apply and (path.is_symlink() or path.parent.is_symlink() or (path.exists() and path.stat().st_nlink != 1)):
        return "managed elsewhere"
    raw = path.read_bytes().decode("utf-8") if path.exists() else ""
    if app == "hermes" and raw.strip() and not raw.lstrip().startswith("{"):
        if apply:
            return _hermes(path, name, entry)
        names = _configured(app, path)
        if names is None:
            return "unverified"
        return "name present" if name in names else "missing"
    doc = _parse_simple_toml(raw) if app == "codex" else json.loads(raw if raw.strip() else "{}", object_pairs_hook=_unique)
    key = "mcp_servers" if app in ("codex", "hermes") else "mcpServers"
    servers = doc.setdefault(key, {})
    if not isinstance(servers, dict):
        raise ValueError
    if name in servers:
        existing = servers[name]
        if isinstance(existing, dict) and (existing.get("disabled") or existing.get("enabled") is False):
            return "disabled"
        return "configured" if existing == entry else "kept existing"
    if not apply:
        return "missing"
    if app == "codex":
        text = _edit("", (key, name), {k: v for k, v in entry.items() if k != "env"})
        if "env" in entry:
            text = _edit(text, (key, name, "env"), entry["env"])
        text = raw + ("\n" if raw else "") + text
        servers[name] = entry
        if _parse_simple_toml(text) != doc:
            raise ValueError
    else:
        servers[name] = entry
        text = json.dumps(doc, indent=2, ensure_ascii=False) + "\n"
    if (path.read_bytes().decode("utf-8") if path.exists() else "") != raw or path.is_symlink():
        raise ValueError
    _put(path, text)
    return "added"


def reconcile(*, apply: bool = False) -> tuple[list[str], bool]:
    """Describe requested registrations or add them. No tool calls or login attempts."""
    servers, locations = declarations(), paths()
    lines, failed = [], False
    for spec in HARNESSES:
        path = locations.get(spec.id)
        if not (path and path.exists()) and not resolve_harness_paths(spec)[0]:
            continue
        if not path:
            lines.append(f"{spec.label}: no MCP adapter")
            continue
        statuses = []
        for name, (entry, apps) in servers.items():
            if spec.id not in apps:
                continue
            if "command" in entry and not shutil.which(entry["command"]):
                state = "command unavailable"
            else:
                try:
                    state = _register(spec.id, path, name, _native(spec.id, entry), apply)
                except (OSError, ValueError, TypeError, AttributeError, subprocess.SubprocessError):
                    state = "check app settings"
            if apply and state in ("command unavailable", "check app settings"):
                failed = True
            statuses.append(f"{name} ({state})")
        lines.append(f"{spec.label}: " + ", ".join(statuses))
    return lines, failed
