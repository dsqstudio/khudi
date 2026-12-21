"""MCP profile discovery. Never start a server, load credentials or change app settings."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

from .config import ConfigError, _parse_simple_toml, khudi_home
from .harnesses import HARNESSES, resolve_harness_paths


def catalogue() -> Path:
    """A private, explicit catalogue takes precedence over a pre-existing MCP fleet."""
    own = khudi_home() / "mcp.json"
    old = Path.home() / ".cursor/mcp-fleet/fleet.json"
    return own if own.exists() or not old.is_file() else old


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
        print("No MCP profiles found. Define profiles and server names in ~/.khudi/mcp.json.")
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
