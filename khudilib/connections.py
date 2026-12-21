"""Portable MCP settings. Only trusted user configuration can authorise a server."""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
import re
import shlex
import shutil
import socket
import subprocess
from contextlib import contextmanager
from pathlib import Path

from .config import ConfigError, _edit, _parse_simple_toml, atomic_write, endpoint, khudi_home, server_name
from .harnesses import HARNESSES, khudi_command, resolve_harness_paths


def catalogue() -> Path:
    """Legacy groups are inventory only, never authority to install a server."""
    return Path.home() / ".cursor/mcp-fleet/fleet.json"


def _names(values: object) -> list[str]:
    if not isinstance(values, list) or any(not isinstance(x, str) or not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*", x) for x in values):
        raise ValueError
    return values


def legacy_profiles() -> dict:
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


def show_legacy(name: str | None = None) -> None:
    recipes = legacy_profiles()
    if not recipes:
        print("No legacy groups found. Run khudi mcp list for portable servers.")
        return
    if name and name not in recipes:
        raise ConfigError("Unknown MCP profile. Run khudi mcp legacy to see your choices.")
    print("MCP profiles · user settings only · connections untested")
    if not name:
        for key, recipe in sorted(recipes.items()):
            targets = ", ".join(recipe.get("targets", ["unrestricted"])) or "none"
            count = len(recipe["servers"])
            print(f"  {key:<20} {count} {'server' if count == 1 else 'servers'}   {targets}")
        print("Inspect a profile with khudi mcp legacy NAME.")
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


def _memory() -> dict:
    executable, *args = shlex.split(khudi_command())
    memory = {"command": executable, "args": [*args, "mcp"]}
    if os.environ.get("KHUDI_HOME"):
        memory["env"] = {"KHUDI_HOME": str(khudi_home().resolve())}
    # T3 forwards servers to multiple agents. Gemini can share a folder with Antigravity.
    return {"khudi": (memory, set(paths()) - {"t3", "gemini"})}


def profile_path() -> Path:
    return khudi_home() / "mcp.toml"


def profiles(text: str | None = None) -> dict:
    """One definition per server. A service can belong to several named sets."""
    path = profile_path()
    groups: dict = {"off": {}}
    if text is None:
        text = path.read_text(encoding="utf-8") if path.exists() else ""
    try:
        data = _parse_simple_toml(text)
        if set(data) - {"servers"}:
            raise ValueError
        for name, spec in data.get("servers", {}).items():
            if not server_name(name):
                raise ValueError
            names = _names(spec.get("profiles", ["default"]))
            apps = sorted(set(_names(spec.get("apps"))))
            if not names or "off" in names or not apps or not set(apps) <= paths().keys():
                raise ValueError
            fields = set(spec) - {"apps", "profiles"}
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
            for group in names:
                groups.setdefault(group, {})[name] = (entry, apps)
    except (ValueError, AttributeError, TypeError, IndexError):
        raise ConfigError("Check [servers.NAME] in mcp.toml. Use an HTTPS url or command and args, plus apps and optional profiles.") from None
    return groups


@contextmanager
def _locked():
    khudi_home().mkdir(parents=True, exist_ok=True)
    with (khudi_home() / "mcp.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


@_locked()
def add(name: str, url: str, apps: list[str], group: str) -> None:
    """Save a service for review. Never activate other pending edits."""
    if not server_name(name) or not endpoint(url):
        raise ConfigError("Choose a lowercase server name and a literal HTTPS URL.")
    path = profile_path()
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    if any(name in group_servers for group_servers in profiles(text).values()):
        raise ConfigError("That name is in use. Edit its profiles in mcp.toml.")
    new = _edit(text, ("servers", name), {"url": url, "apps": apps, "profiles": [group]})
    profiles(new)
    if path.is_symlink() or (path.exists() and (path.stat().st_nlink != 1 or path.read_text(encoding="utf-8") != text)):
        raise ConfigError("mcp.toml changed or is managed elsewhere. Review it there.")
    atomic_write(path, new, private=True)
    print(f"Saved in {path}. Review with khudi mcp use {group}.")


def _local_state() -> Path:
    """A copy of ~/.khudi must never authorise a tool or claim an app entry."""
    base = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state")
    if not base.is_absolute():
        base = Path.home() / ".local/state"
    scope = _digest({"host": socket.gethostname(), "root": str(khudi_home().resolve())})
    return base / "khudi" / scope[:16]


def _selection() -> tuple[str, str]:
    path = _local_state() / "mcp-active.json"
    if not path.exists():
        return "off", _digest({})
    try:
        state = json.loads(path.read_text())
        return _names([state["name"]])[0], state["digest"]
    except (ValueError, KeyError, TypeError):
        raise ConfigError("Check mcp-active.json or choose a profile with khudi mcp use NAME.") from None


def show() -> None:
    selected, digest = _selection()
    groups = profiles()
    print("Your MCP profiles · khudi mcp use NAME")
    print(f"Local state · {_local_state()}")
    for name, members in groups.items():
        state = " *" if selected == name else ""
        if state and digest != _digest(members):
            state = " (review changes)"
        print(f"  {name}{state} · " + (", ".join(sorted(members)) or "no third-party servers"))
    if selected not in groups:
        print("  Selected profile missing. Review with khudi mcp use off.")
    if len(groups) == 1:
        print("  Start with khudi mcp add --help.")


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
        # Hermes can print a toolchain warning before *every* command, including config get.
        first, _, rest = result.stderr.strip().partition("\n")
        error = rest if first.startswith("⚠ install out of sync (") else result.stderr.strip()
        if result.returncode == 1 and error == "Config key not set: mcp_servers" and not result.stdout:
            return {}
        if result.returncode or error:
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


def reconcile(*, apply: bool = False, pick: str | None = None, review: str | None = None) -> tuple[list[str], bool, str]:
    """No tool calls or logins. A preview does not even create the lock file."""
    if not apply:
        return _reconcile(False, pick, None)
    with _locked():
        return _reconcile(True, pick, review)


def _reconcile(apply: bool, pick: str | None, review: str | None) -> tuple[list[str], bool, str]:
    locations = paths()
    groups = {"off": {}} if pick == "off" else profiles()
    if pick is None:
        selected, digest = _selection()
        if selected not in groups or digest != _digest(groups[selected]):
            return ["Profile changed. Review mcp.toml, then run khudi mcp use NAME. App settings unchanged."], apply, ""
    else:
        selected = pick
        if selected not in groups:
            raise ConfigError("Unknown MCP profile. Run khudi mcp profiles.")
    chosen = groups[selected]
    servers = chosen if pick else {**_memory(), **chosen}
    ledger = _local_state() / "mcp-installed.json"
    if ledger.is_symlink():
        raise ConfigError("Keep mcp-installed.json local to this machine.")
    try:
        records = json.loads(ledger.read_text(), object_pairs_hook=_unique) if ledger.exists() else {}
        if not all(isinstance(row, dict) and all(server_name(n) and isinstance(v, str) for n, v in row.items())
                   for row in records.values()):
            raise ValueError
    except (ValueError, AttributeError):
        raise ConfigError("Check mcp-installed.json. Cannot verify which entries Khudi owns.") from None
    code = _digest({"profile": selected, "servers": chosen, "paths": {a: str(p) for a, p in locations.items()},
                    "owned": records, "state": str(_local_state())})[:16]
    if pick and apply:
        if code != review:
            raise ConfigError("The profile or its targets changed. Preview again with khudi mcp use NAME.")
        # Save intent first so a failed switch cannot silently restore the previous profile.
        atomic_write(_local_state() / "mcp-active.json",
                     json.dumps({"name": selected, "digest": _digest(chosen)}) + "\n", private=True)
    lines, failed = [f"MCP profile · {selected}"], False
    if pick and not apply:
        for name, (entry, apps) in chosen.items():
            target = entry.get("url") or shlex.join([entry["command"], *entry["args"]])
            lines.append(f"{name} · {target} · {', '.join(apps)}")
    if pick is None and selected == "off" and len(groups) > 1:
        lines.append("Local profiles available. Run khudi mcp profiles.")
    labels = {spec.id: spec.label for spec in HARNESSES if resolve_harness_paths(spec)[0] or
              (spec.id in locations and locations[spec.id].exists())}
    for app, var in (("codex", "CODEX_HOME"), ("hermes", "HERMES_HOME"), ("claude", "CLAUDE_CONFIG_DIR")):
        if os.environ.get(var) and locations[app].parent.is_dir():
            labels[app] = next(spec.label for spec in HARNESSES if spec.id == app)
    if os.environ.get("T3CODE_HOME") and locations["t3"].parent.parent.is_dir():
        labels["t3"] = "T3 Code"
    if locations["gemini"].exists() or os.environ.get("GEMINI_CLI_HOME"):
        labels["gemini"] = "Gemini CLI"
    unmatched = [row for path, row in records.items() if row and path not in {str(locations[a]) for a in labels if a in locations}]
    if unmatched:
        names = sorted({name for row in unmatched for name in row})
        lines.append("Previous app settings outside this environment. Review separately: " + ", ".join(names))
        failed = apply
    for app, label in labels.items():
        path = locations.get(app)
        if not path:
            lines.append(f"{label}: no MCP adapter")
            continue
        owned = records.setdefault(str(path), {})
        wanted = {name: _native(app, entry) for name, (entry, apps) in servers.items() if app in apps}
        statuses = []
        stale = sorted(owned.keys() - wanted.keys())
        if pick and not wanted and not stale:
            continue
        for name in [*wanted, *stale]:
            entry = wanted.get(name)
            if entry and "command" in entry and not shutil.which(entry["command"]):
                state = "command unavailable"
            else:
                try:
                    state = _register(app, path, name, entry, owned.get(name), apply)
                except (OSError, ValueError, TypeError, AttributeError, subprocess.SubprocessError):
                    state = "check app settings"
            if apply and name != "khudi" and entry and state not in ("added", "configured"):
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
            lines.append(f"{name}: app not detected ({', '.join(sorted(missing))})")
    return lines, failed, code
