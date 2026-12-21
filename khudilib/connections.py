"""Portable MCP settings. Only trusted user configuration can authorise a server."""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
from pathlib import Path

from .config import ConfigError, _edit, _parse_simple_toml, atomic_write, endpoint, khudi_home, load_config, server_name, update_config
from .layers import list_installed_layers
from .harnesses import HARNESSES, khudi_command, resolve_harness_paths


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
        "gemini": Path(os.environ.get("GEMINI_CLI_HOME") or home) / ".gemini/settings.json",
        "t3": Path(os.environ.get("T3CODE_HOME") or home / ".t3") / "userdata/settings.json",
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
    # T3 forwards servers to multiple agents. Gemini can share a folder with Antigravity.
    servers = {"khudi": (memory, set(paths()) - {"t3", "gemini"})}
    try:
        for name, spec in load_config().get("mcp", {}).items():
            if not server_name(name):
                raise ValueError
            apps = set(_names(spec.get("apps")))
            if not apps or not apps <= paths().keys():
                raise ValueError
            fields = set(spec) - {"apps"}
            if fields == {"url"}:
                if not endpoint(spec["url"]):
                    raise ValueError
                entry = {"url": spec["url"]}
            elif fields in ({"command"}, {"command", "args"}):
                command, args = spec["command"], spec.get("args", [])
                if (not isinstance(command, str) or not command or not isinstance(args, list)
                        or any(not isinstance(a, str) or not a.isprintable() or "$" in a for a in [command, *args])
                        or (not Path(command).is_absolute() and "/" in command)):
                    raise ValueError
                found = shutil.which(command)
                if found and not Path(found).is_absolute():
                    raise ValueError
                entry = {"command": found or command, "args": args}
            else:
                raise ValueError
            servers[name] = (entry, apps)
    except (ValueError, AttributeError, TypeError):
        raise ConfigError("Check [mcp.NAME] in khudi.toml. Use a public HTTPS url or command and args, and an explicit apps list.") from None
    return servers


def add(name: str, url: str, apps: list[str]) -> None:
    """The user supplies the actual URL. There is no command to trust a layer by name."""
    if not server_name(name) or not endpoint(url) or not apps or not set(apps) <= paths().keys():
        raise ConfigError("Choose a lowercase name, literal HTTPS URL and app IDs: " + ", ".join(paths()))
    if name in declarations():
        raise ConfigError("That name is already in use. Review khudi.toml and the app before making changes.")
    update_config("mcp." + name, url=url, apps=apps)


def suggestions() -> list[str]:
    """Never use a suggested endpoint as input to a connection or print its path."""
    chosen = declarations()
    lines = []
    for layer in list_installed_layers():
        for name, offer in layer["mcp"].items():
            state = "unapproved"
            if name in chosen:
                state = "matches your URL" if chosen[name][0] == offer else "differs from your setup"
            lines.append(f"{layer['slug']} suggests {name} ({state}). Verify with the provider before connecting.")
    return lines


def _native(app: str, entry: dict) -> dict:
    if "url" in entry:
        if app == "gemini":
            return {"httpUrl": entry["url"]}
        if app == "antigravity":
            return {"serverUrl": entry["url"]}
        if app == "claude":
            return {"type": "http", **entry}
    return entry


def _digest(entry: dict) -> str:
    return hashlib.sha256(json.dumps(entry, sort_keys=True).encode()).hexdigest()


def _action(servers: dict, name: str, entry: dict | None, receipt: str | None) -> str:
    """Never claim an existing setting, redirect an account, or delete a user's edits."""
    if name not in servers:
        return "add" if entry else "absent"
    old = servers[name]
    if isinstance(old, dict) and (old.get("disabled") or old.get("enabled") is False):
        return "disabled"
    if entry:
        return "configured" if old == entry else "kept existing"
    return "remove" if receipt == _digest(old) else "kept edited"


def _hermes(path: Path, name: str, entry: dict | None, receipt: str | None) -> str:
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

    verb = _action(read(), name, entry, receipt)
    if verb not in ("add", "remove"):
        return verb
    key = "mcp_servers." + name
    result = config("set", key, json.dumps(entry)) if entry else config("unset", key)
    if result.returncode or read().get(name) != entry:
        raise ValueError
    return "added" if entry else "removed"


def _unique(pairs: list) -> dict:
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate settings key")
    return obj


def _register(app: str, path: Path, name: str, entry: dict | None, receipt: str | None, apply: bool) -> str:
    if apply and (path.is_symlink() or path.parent.is_symlink() or (path.exists() and path.stat().st_nlink != 1)):
        return "managed elsewhere"
    raw = path.read_bytes().decode("utf-8") if path.exists() else ""
    if app == "hermes" and raw.strip() and not raw.lstrip().startswith("{"):
        if apply:
            return _hermes(path, name, entry, receipt)
        names = _configured(app, path)
        if names is None:
            return "unverified"
        return "name present" if name in names else "missing"
    doc = _parse_simple_toml(raw) if app == "codex" else json.loads(raw if raw.strip() else "{}", object_pairs_hook=_unique)
    key = "mcp_servers" if app in ("codex", "hermes") else "mcpServers"
    servers = doc.setdefault(key, {})
    if not isinstance(servers, dict):
        raise ValueError
    verb = _action(servers, name, entry, receipt)
    if verb not in ("add", "remove"):
        return verb
    if not apply:
        return "missing" if entry else "pending removal"
    if entry:
        servers[name] = entry
    else:
        del servers[name]
    if app == "codex":
        if entry:
            text = _edit("", (key, name), {k: v for k, v in entry.items() if k != "env"})
            if "env" in entry:
                text = _edit(text, (key, name, "env"), entry["env"])
            text = raw + ("\n" if raw else "") + text
        else:
            # Only remove the simple top-level table we wrote. Prove the rest is unchanged.
            text = re.sub(r"(?m)^\[mcp_servers\." + re.escape(name) + r"\]\r?\n(?:^(?:url|command|args) = .*\n?)+", "", raw, count=1)
            if not servers and key not in _parse_simple_toml(text):
                del doc[key]
        if _parse_simple_toml(text) != doc:
            raise ValueError
    else:
        text = json.dumps(doc, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    if (path.read_bytes().decode("utf-8") if path.exists() else "") != raw or path.is_symlink():
        raise ValueError
    atomic_write(path, text)
    return "added" if entry else "removed"


def reconcile(*, apply: bool = False, only: str | None = None) -> tuple[list[str], bool]:
    """No tool calls or logins. A preview does not even create the lock file."""
    if not apply:
        return _reconcile(False, only)
    khudi_home().mkdir(parents=True, exist_ok=True)
    with (khudi_home() / "mcp.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _reconcile(True, only)


def _reconcile(apply: bool, only: str | None) -> tuple[list[str], bool]:
    servers, locations = declarations(), paths()
    if only:
        servers = {only: servers[only]}
    ledger = khudi_home() / "mcp-installed.json"
    if ledger.is_symlink():
        raise ConfigError("Keep mcp-installed.json local to this machine.")
    try:
        records = json.loads(ledger.read_text(), object_pairs_hook=_unique) if ledger.exists() else {}
        if not all(isinstance(row, dict) and all(server_name(n) and isinstance(v, str) for n, v in row.items())
                   for row in records.values()):
            raise ValueError
    except (ValueError, AttributeError):
        raise ConfigError("Check mcp-installed.json. Cannot verify which entries Khudi owns.") from None
    lines, failed = [], False
    labels = {spec.id: spec.label for spec in HARNESSES if resolve_harness_paths(spec)[0] or
              (spec.id in locations and locations[spec.id].exists())}
    for app, var in (("codex", "CODEX_HOME"), ("hermes", "HERMES_HOME"), ("claude", "CLAUDE_CONFIG_DIR")):
        if os.environ.get(var) and locations[app].parent.is_dir():
            labels[app] = next(spec.label for spec in HARNESSES if spec.id == app)
    if os.environ.get("T3CODE_HOME") and locations["t3"].parent.parent.is_dir():
        labels["t3"] = "T3 Code"
    if locations["gemini"].exists() or os.environ.get("GEMINI_CLI_HOME"):
        labels["gemini"] = "Gemini CLI"
    for app, label in labels.items():
        if only and app not in servers[only][1]:
            continue
        path = locations.get(app)
        if not path:
            lines.append(f"{label}: no MCP adapter")
            continue
        owned = records.setdefault(str(path), {})
        wanted = {name: _native(app, entry) for name, (entry, apps) in servers.items() if app in apps}
        statuses = []
        stale = [] if only else sorted(owned.keys() - wanted.keys())
        for name in [*wanted, *stale]:
            entry = wanted.get(name)
            if entry and "command" in entry and not shutil.which(entry["command"]):
                state = "command unavailable"
            else:
                try:
                    state = _register(app, path, name, entry, owned.get(name), apply)
                except (OSError, ValueError, TypeError, AttributeError, subprocess.SubprocessError):
                    state = "check app settings"
            if only and state not in ("added", "configured"):
                failed = True
            if apply and (state in ("command unavailable", "check app settings") or
                          (not entry and state not in ("removed", "absent"))):
                failed = True
            if apply and name != "khudi" and state in ("added", "removed", "absent"):
                if entry:
                    owned[name] = _digest(entry)
                else:
                    owned.pop(name, None)
                atomic_write(ledger, json.dumps(records, indent=2) + "\n", private=True)
            statuses.append(f"{name} ({state})")
        lines.append(f"{label}: " + (", ".join(statuses) or "no servers selected"))
    for name, (_, apps) in servers.items():
        if name != "khudi" and (missing := apps - labels.keys()):
            if only:
                failed = True
            lines.append(f"{name}: app not detected ({', '.join(sorted(missing))})")
    return lines, failed
