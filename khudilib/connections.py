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

from .config import ConfigError, _edit, _parse_simple_toml, atomic_write, endpoint, khudi_home, local_state_dir, resolve_paths, server_name
from .harnesses import HARNESSES, khudi_command, resolve_harness_paths, safe_t3_home, t3_home

_SECRET_KEY = re.compile(r"^[A-Z][A-Z0-9_]{0,63}$")
_HEADER_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9-]{0,63}$")
WORKSPACE_APPS = ("claude", "codex", "cursor", "gemini")


def _secret_key(name: object) -> bool:
    return isinstance(name, str) and bool(_SECRET_KEY.fullmatch(name))


def _header_name(name: object) -> bool:
    return isinstance(name, str) and bool(_HEADER_NAME.fullmatch(name))


def _secret_https(url: object) -> bool:
    """Resolved secret URL: HTTPS with valid host, query string allowed, no whitespace/control/fragment."""
    if not isinstance(url, str) or not url.startswith("https://"):
        return False
    if any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in url) or "#" in url or "@" in url.split("/", 3)[2]:
        return False
    base = url.split("?", 1)[0]
    return endpoint(base)


def _secrets_path() -> Path:
    """Host-local secret env file (0600, never inside portable ~/.khudi)."""
    return _local_state() / "mcp-secrets.env"


@contextmanager
def _locked():
    khudi_home().mkdir(parents=True, exist_ok=True)
    with (khudi_home() / "mcp.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def _parse_env_file(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not path.exists():
        return out
    if path.is_symlink():
        raise ConfigError("Keep mcp-secrets.env local to this machine (symlinks refused).")
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip().removeprefix("export ").strip()
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in ('"', "'"):
            v = v[1:-1]
        if _secret_key(k) and v:
            out[k] = v
    return out


def _load_secrets() -> dict[str, str]:
    """Host-local mcp-secrets.env, with process env fallback for referenced keys."""
    return _parse_env_file(_secrets_path())


def _resolve_secret(key: str, secrets: dict[str, str]) -> str | None:
    if key in secrets:
        return secrets[key]
    val = os.environ.get(key)
    return val if val else None


def _save_secrets(secrets: dict[str, str]) -> Path:
    path = _secrets_path()
    if path.is_symlink():
        raise ConfigError("Keep mcp-secrets.env local to this machine (symlinks refused).")
    lines = ["# Host-local Khudi MCP secrets (0600, never synced inside ~/.khudi)."]
    for k in sorted(secrets):
        lines.append(f"{k}={json.dumps(secrets[k], ensure_ascii=False)}")
    atomic_write(path, "\n".join(lines) + "\n", private=True)
    return path


def secret_list() -> list[str]:
    return sorted(_load_secrets())


@_locked()
def secret_set(key: str, value: str) -> None:
    if not _secret_key(key):
        raise ConfigError("Secret names must be UPPER_SNAKE_CASE (for example DSQ_COMMS_URL).")
    value = value.strip()
    if not value or any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise ConfigError("Secret value cannot be empty or contain control characters.")
    secrets = _load_secrets()
    secrets[key] = value
    path = _save_secrets(secrets)
    print(f"Saved secret {key} locally in {path} (0600).")


@_locked()
def secret_unset(key: str) -> None:
    if not _secret_key(key):
        raise ConfigError("Secret names must be UPPER_SNAKE_CASE.")
    secrets = _load_secrets()
    if key not in secrets:
        print(f"Secret {key} is not set.")
        return
    del secrets[key]
    _save_secrets(secrets)
    print(f"Removed secret {key}.")


@_locked()
def secret_import_env(src: Path, *, only_referenced: bool = True) -> list[str]:
    """Import secret keys from a local .env file into host-local mcp-secrets.env (prints names only)."""
    src = src.expanduser().resolve()
    if not src.is_file():
        raise ConfigError(f"Secret file not found: {src}")
    incoming = _parse_env_file(src)
    if only_referenced:
        wanted: set[str] = set()
        for members in profiles().values():
            for entry, _ in members.values():
                if "url_env" in entry:
                    wanted.add(entry["url_env"])
                for v in entry.get("headers_env", {}).values():
                    wanted.add(v)
                for v in entry.get("env_from", []):
                    wanted.add(v)
        incoming = {k: v for k, v in incoming.items() if k in wanted}
    if not incoming:
        print("No matching secret keys found to import.")
        return []
    secrets = _load_secrets()
    secrets.update(incoming)
    path = _save_secrets(secrets)
    names = sorted(incoming)
    print(f"Imported {len(names)} secret(s) into {path} (0600): {', '.join(names)}")
    return names


def workspace_paths(project: Path) -> dict[str, Path]:
    root = project.expanduser().resolve()
    return {
        "claude": root / ".mcp.json",
        "cursor": root / ".cursor/mcp.json",
        "codex": root / ".codex/config.toml",
        "gemini": root / ".gemini/settings.json",
    }


def _git_root(project: Path) -> Path | None:
    try:
        r = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=project, capture_output=True, text=True, timeout=5)
        return Path(r.stdout.strip()).resolve() if r.returncode == 0 and r.stdout.strip() else None
    except (OSError, subprocess.SubprocessError):
        return None


def _git_is_ignored(git_root: Path, target: Path) -> bool:
    try:
        rel = str(target.resolve().relative_to(git_root))
    except ValueError:
        return True
    try:
        r = subprocess.run(["git", "check-ignore", "-q", rel], cwd=git_root, capture_output=True, timeout=5)
        return r.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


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
        "t3": t3_home() / "userdata/settings.json",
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


def _memory_server() -> dict:
    executable, *args = shlex.split(khudi_command())
    memory = {"command": executable, "args": [*args, "mcp"]}
    if os.environ.get("KHUDI_HOME"):
        memory["env"] = {"KHUDI_HOME": str(khudi_home().resolve())}
    return memory


# T3 makes a shared server available alongside each agent's own settings.
T3_PROVIDERS = ("codex", "claude", "antigravity")


def _settings(path: Path, *, toml: bool = False) -> dict:
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        if path.is_symlink():
            raise ValueError
        return {}
    data = _parse_simple_toml(text) if toml else json.loads(text, object_pairs_hook=_unique)
    if not isinstance(data, dict):
        raise ValueError
    return data


def _t3_server(server: dict) -> dict | None:
    """A future T3 session may have a different environment or active profile."""
    if not khudi_home().is_absolute() or any(os.environ.get(k) for k in ("KHUDI_PROFILE", "KHUDI_DIR", "WISDOMS_DIR")):
        return None
    profile, brain, _, _ = resolve_paths(use_overrides=False)
    if not isinstance(profile, str) or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", profile):
        return None
    args = [*server["args"], "--profile", profile, "--dir", str(brain)]
    root = str(khudi_home().resolve())
    if any("$" in s or not s.isprintable() for s in (root, server["command"], *args)):
        return None  # T3 expands environment variables in settings.
    return {"command": server["command"], "args": args, "env": {"KHUDI_HOME": root}}


def _route(entries: dict, expected: dict, pinned: dict | None = None) -> str:
    """Inspect the local launcher only. Never run configured commands or echo settings."""
    if not isinstance(entries, dict) or any(not isinstance(v, dict) for v in entries.values()):
        raise ValueError
    aliases = []
    for name, item in entries.items():
        cmd, args = item.get("command"), item.get("args", [])
        if name == "khudi" or not isinstance(cmd, str) or not isinstance(args, list):
            continue
        # Also recognise uvx, uv tool run, pipx, python -m and script launchers.
        words = [cmd, *args]
        if any(arg == "mcp" and Path(str(words[i])).name.split("@")[0] in ("khudi", "khudilib")
               for i, arg in enumerate(args)):
            aliases.append(name)
    if aliases:
        return "alias" if "khudi" not in entries and len(aliases) == 1 else "duplicate"
    if "khudi" not in entries:
        return "absent"
    item = entries["khudi"]
    if item.get("enabled", True) is not True or item.get("disabled", False) is not False:
        return "disabled"
    cmd = item.get("command")
    if pinned and item.get("args") == pinned["args"]:
        expected = pinned
    if not isinstance(cmd, str) or item.get("args") != expected["args"] or "url" in item:
        return "different"
    env = item.get("env", {})
    if not isinstance(env, dict) or {"KHUDI_PROFILE", "KHUDI_DIR", "WISDOMS_DIR", "HOME"} & env.keys():
        return "different"
    root = env.get("KHUDI_HOME") or str(Path.home() / ".khudi")
    launcher = shutil.which(cmd)
    local = shutil.which(expected["command"])
    if (isinstance(root, str) and Path(root).is_absolute() and Path(root).resolve() == khudi_home().resolve()
            and launcher and local and Path(launcher).resolve() == Path(local).resolve()):
        return "matching"
    return "different"


def t3_report(project_id: str | None = None, environment: bool = False) -> dict:
    """Local preflight only. The T3 client owns consent, live checks and changes."""
    if project_id is not None and not re.fullmatch(r"[a-zA-Z0-9_.:-]{1,200}", project_id):
        raise ConfigError("Give a T3 project ID, not a folder or a thread.")
    home, locations, server = t3_home(), paths(), _memory_server()
    detected = safe_t3_home(home) and home.is_dir()
    shared, project, other, providers = "absent", None, 0, {}
    errors = (OSError, ValueError, AttributeError, TypeError, IndexError, RuntimeError)
    pinned = None
    if detected:
        try:
            pinned = _t3_server(server)
            settings = _settings(locations["t3"])
            shared = _route(settings.get("mcpServers", {}), server, pinned)
            overrides = settings.get("projectSettingsOverrides", {})
            for key, config in overrides.items():
                state = _route(config.get("mcpServers", {}), server, pinned)
                if key == project_id:
                    project = state
                elif state != "absent":
                    other += 1
        except errors:
            shared = "unknown"
        for app in T3_PROVIDERS:
            try:
                doc = _settings(locations[app], toml=app == "codex")
                providers[app] = _route(doc.get("mcp_servers" if app == "codex" else "mcpServers", {}), server)
            except errors:
                providers[app] = "unknown"
    proposal = None
    if not detected:
        message = "T3 Code not detected at a safe local home. Check T3CODE_HOME."
    elif shared != "absent" or project not in (None, "absent") or (not project_id and other):
        message = "Review existing or unreadable T3 settings. Keep existing connections and opt-outs."
    elif any(state != "absent" for state in providers.values()):
        message = "Check the agents’ own connections first. A shared server could duplicate or override them."
    elif not (project_id or environment):
        message = "To preview sharing, select --project-id ID or --environment."
    elif not pinned:
        message = "Use an absolute Khudi home and the active profile without directory or profile overrides."
    elif not shutil.which(server["command"]):
        message = "The local Khudi command is unavailable."
    else:
        proposal = {"name": "khudi", "server": pinned}
        if project_id:
            proposal["projectId"] = project_id
        message = "Check live T3 settings and get explicit approval before adding this server."
    return {"detected": detected, "shared": shared, "project": project, "project_entries": other,
            "providers": providers, "proposal": proposal, "message": message}


def t3_native_hold(report: dict, app: str) -> bool:
    """Never add another route over a connection or bypass a possible opt-out."""
    if app not in T3_PROVIDERS:
        return False
    if not report["detected"]:
        return not safe_t3_home(t3_home())
    return (report["shared"] != "absent" or bool(report["project_entries"])
            or report["providers"].get(app, "absent") != "absent")


def t3_summary(report: dict) -> str:
    return f"T3 Code memory · {report['message']} Run khudi mcp t3 for details. Delivery untested."


def show_t3(project_id: str | None, environment: bool, as_json: bool) -> None:
    report = t3_report(project_id, environment)
    if as_json:
        print(json.dumps(report, indent=2))
        return
    print("T3 Code memory · preview only · no changes · delivery untested")
    if report["detected"]:
        print("Environment:", report["shared"])
        if project_id:
            print(f"Project {project_id}:", report["project"] or "no override")
        if report["project_entries"]:
            print("Other project settings to review:", report["project_entries"])
        print("Agent settings:", ", ".join(f"{k} ({v})" for k, v in report["providers"].items()))
    print(report["message"])
    if report["proposal"]:
        scope = f"project {project_id}" if project_id else "every project in this environment"
        print(f"Agents in {scope}, including future delegates, could read and change your personal memory.")
        print("The approved profile and memory folder stay fixed even if you switch profiles.")
        print("The ‘No project’ area can include unrelated chats. Verify the name and scope in Settings → Tools.")
        print(json.dumps(report["proposal"], indent=2))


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
            if fields <= {"url", "url_env", "headers_env"} and bool("url" in fields) != bool("url_env" in fields):
                entry: dict = {}
                if "url" in fields:
                    if not endpoint(spec["url"]):
                        raise ValueError
                    entry["url"] = spec["url"]
                else:
                    if not _secret_key(spec["url_env"]):
                        raise ValueError
                    entry["url_env"] = spec["url_env"]
                if "headers_env" in fields:
                    hmap = spec["headers_env"]
                    if not isinstance(hmap, dict) or not hmap or any(not _header_name(hk) or not _secret_key(hv) for hk, hv in hmap.items()):
                        raise ValueError
                    entry["headers_env"] = dict(hmap)
            elif fields <= {"command", "args", "env_from"} and "command" in fields:
                command, args = spec["command"], spec.get("args", [])
                if (not isinstance(command, str) or not command or not isinstance(args, list)
                        or any(not isinstance(a, str) or not a.isprintable() or "$" in a for a in [command, *args])
                        or (not Path(command).is_absolute() and "/" in command)):
                    raise ValueError
                found = shutil.which(command)
                if found and not Path(found).is_absolute():
                    raise ValueError
                entry = {"command": found or command, "args": args}
                if "env_from" in fields:
                    ef = spec["env_from"]
                    if not isinstance(ef, list) or not ef or any(not _secret_key(k) for k in ef):
                        raise ValueError
                    entry["env_from"] = list(ef)
            else:
                raise ValueError
            for group in names:
                groups.setdefault(group, {})[name] = (entry, apps)
    except (ValueError, AttributeError, TypeError, IndexError):
        raise ConfigError("Check [servers.NAME] in mcp.toml. Use url/url_env (optional headers_env) or command/args (optional env_from), plus apps and optional profiles.") from None
    return groups


def _has_secret_ref(entry: dict) -> bool:
    return any(k in entry for k in ("url_env", "headers_env", "env_from"))


def _resolve_entry(entry: dict, secrets: dict[str, str]) -> tuple[dict | None, list[str]]:
    """Resolve url_env/headers_env/env_from using host-local secrets. Returns (resolved, missing_keys)."""
    missing: list[str] = []
    if "url" in entry or "url_env" in entry:
        out: dict = {}
        if "url" in entry:
            out["url"] = entry["url"]
        else:
            val = _resolve_secret(entry["url_env"], secrets)
            if not val:
                missing.append(entry["url_env"])
            elif not _secret_https(val):
                raise ConfigError(f"Secret {entry['url_env']} must be a valid HTTPS URL.")
            else:
                out["url"] = val
        if "headers_env" in entry:
            hdrs: dict[str, str] = {}
            for hk, sk in entry["headers_env"].items():
                val = _resolve_secret(sk, secrets)
                if not val:
                    missing.append(sk)
                else:
                    hdrs[hk] = val
            if hdrs:
                out["headers"] = hdrs
        return (None, missing) if missing else (out, [])
    out = {"command": entry["command"], "args": list(entry.get("args", []))}
    if "env" in entry:
        out["env"] = dict(entry["env"])
    if "env_from" in entry:
        env_map = dict(out.get("env", {}))
        for sk in entry["env_from"]:
            val = _resolve_secret(sk, secrets)
            if not val:
                missing.append(sk)
            else:
                env_map[sk] = val
        if env_map:
            out["env"] = env_map
    return (None, missing) if missing else (out, [])


def _preview_target(entry: dict, secrets: dict[str, str]) -> str:
    """Redacted preview string: never prints secret URLs, headers, or env values."""
    parts: list[str] = []
    if "url" in entry:
        parts.append(entry["url"])
    elif "url_env" in entry:
        k = entry["url_env"]
        state = "set" if _resolve_secret(k, secrets) else "unset"
        parts.append(f"<secret:{k} ({state})>")
    else:
        parts.append(shlex.join([entry["command"], *entry.get("args", [])]))
    if "headers_env" in entry:
        hdesc = ", ".join(
            f"{hk}=<secret:{sk} ({'set' if _resolve_secret(sk, secrets) else 'unset'})>"
            for hk, sk in entry["headers_env"].items()
        )
        parts.append(f"headers[{hdesc}]")
    if "env_from" in entry:
        edesc = ", ".join(f"{sk}({'set' if _resolve_secret(sk, secrets) else 'unset'})" for sk in entry["env_from"])
        parts.append(f"env[{edesc}]")
    return " · ".join(parts)


@_locked()
def add(
    name: str,
    url: str | None,
    apps: list[str],
    group: str,
    *,
    url_env: str | None = None,
    headers_env: dict[str, str] | None = None,
) -> None:
    """Save a service for review. Never activate other pending edits."""
    if not server_name(name):
        raise ConfigError("Choose a lowercase server name (letters, digits, - or _).")
    if bool(url) == bool(url_env):
        raise ConfigError("Provide either --url (public HTTPS URL) or --url-env (host-local secret variable name).")
    if url and not endpoint(url):
        raise ConfigError("Choose a literal HTTPS URL without credentials, or use --url-env for a signed URL.")
    if url_env and not _secret_key(url_env):
        raise ConfigError("--url-env must be an UPPER_SNAKE_CASE variable name (for example DSQ_COMMS_URL).")
    if headers_env:
        for hk, sk in headers_env.items():
            if not _header_name(hk) or not _secret_key(sk):
                raise ConfigError("Use --header-env HeaderName=SECRET_VAR (for example Authorization=CONSENSUS_AUTH).")
    path = profile_path()
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    if any(name in group_servers for group_servers in profiles(text).values()):
        raise ConfigError("That name is in use. Edit its profiles in mcp.toml.")
    vals: dict[str, object] = {"apps": apps, "profiles": [group]}
    if url:
        vals["url"] = url
    else:
        vals["url_env"] = url_env
    new = _edit(text, ("servers", name), vals)
    if headers_env:
        new = _edit(new, ("servers", name, "headers_env"), headers_env)
    profiles(new)
    if path.is_symlink() or (path.exists() and (path.stat().st_nlink != 1 or path.read_text(encoding="utf-8") != text)):
        raise ConfigError("mcp.toml changed or is managed elsewhere. Review it there.")
    atomic_write(path, new, private=True)
    print(f"Saved in {path}. Review with khudi mcp use {group}.")


def _local_state() -> Path:
    """A copy of ~/.khudi must never authorise a tool or claim an app entry."""
    return local_state_dir()


def _ws_state_dir(project: Path) -> Path:
    root = str(project.expanduser().resolve())
    h = _digest({"workspace": root})[:16]
    return _local_state() / "workspaces" / h


def _selection(project: Path | None = None) -> tuple[str, str]:
    path = (_ws_state_dir(project) if project else _local_state()) / "mcp-active.json"
    if not path.exists():
        return "off", _digest({})
    try:
        state = json.loads(path.read_text())
        return _names([state["name"]])[0], state["digest"]
    except (ValueError, KeyError, TypeError):
        raise ConfigError("Check mcp-active.json or choose a profile with khudi mcp use NAME.") from None


def show(project: Path | None = None) -> None:
    selected, digest = _selection(project)
    groups = profiles()
    if project:
        print(f"Workspace MCP profiles ({project.expanduser().resolve()}) · khudi mcp use NAME --here")
    else:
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
        hdrs = entry.get("headers")
        if app == "gemini":
            out = {"httpUrl": entry["url"]}
            if hdrs:
                out["headers"] = dict(hdrs)
            return out
        if app == "antigravity":
            out = {"serverUrl": entry["url"]}
            if hdrs:
                out["headers"] = dict(hdrs)
            return out
        if app == "claude":
            out = {"type": "http", "url": entry["url"]}
            if hdrs:
                out["headers"] = dict(hdrs)
            return out
        if app == "codex":
            out = {"url": entry["url"]}
            if hdrs:
                out["http_headers"] = dict(hdrs)
            return out
        out = {"url": entry["url"]}
        if hdrs:
            out["headers"] = dict(hdrs)
        return out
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
            text = _edit("", (key, name), {k: v for k, v in entry.items() if k not in ("env", "http_headers")})
            if "http_headers" in entry:
                text = _edit(text, (key, name, "http_headers"), entry["http_headers"])
            if "env" in entry:
                text = _edit(text, (key, name, "env"), entry["env"])
            text = raw + ("\n" if raw else "") + text
        else:
            # Remove the top-level table and any Khudi-written http_headers/env subtable. Prove the rest is unchanged.
            sub = r"(?:\r?\n\[mcp_servers\." + re.escape(name) + r"\.(?:http_headers|env)\]\r?\n(?:^(?!\[)[^\n]+\n?)*)*"
            text = re.sub(
                r"(?m)^\[mcp_servers\." + re.escape(name) + r"\]\r?\n(?:^(?:url|command|args) = .*\n?)+" + sub,
                "",
                raw,
                count=1,
            )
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


def reconcile(
    *,
    apply: bool = False,
    pick: str | None = None,
    review: str | None = None,
    project: Path | None = None,
) -> tuple[list[str], bool, str]:
    """No tool calls or logins. A preview does not even create the lock file."""
    if not apply:
        return _reconcile(False, pick, None, project)
    with _locked():
        return _reconcile(True, pick, review, project)


def _reconcile(apply: bool, pick: str | None, review: str | None, project: Path | None) -> tuple[list[str], bool, str]:
    ws_root = project.expanduser().resolve() if project else None
    if ws_root is not None and not ws_root.is_dir():
        raise ConfigError(f"Workspace folder does not exist: {ws_root}")
    locations = workspace_paths(ws_root) if ws_root else paths()
    state_dir = _ws_state_dir(ws_root) if ws_root else _local_state()
    groups = {"off": {}} if pick == "off" else profiles()
    if pick is None:
        selected, digest = _selection(ws_root)
        if selected not in groups or digest != _digest(groups[selected]):
            cmd = "khudi mcp use NAME --here" if ws_root else "khudi mcp use NAME"
            return [f"Profile changed. Review mcp.toml, then run {cmd}. App settings unchanged."], apply, ""
    else:
        selected = pick
        if selected not in groups:
            raise ConfigError("Unknown MCP profile. Run khudi mcp profiles.")
    chosen = groups[selected]
    servers = dict(chosen)
    t3 = None
    if not (pick or ws_root):
        # T3 forwards servers to several agents. Gemini can share a home with Antigravity.
        native = set(locations) - {"t3", "gemini"}
        if not safe_t3_home(t3_home()) or t3_home().is_dir():
            t3 = t3_report()
            native = {app for app in native if not t3_native_hold(t3, app)}
        servers["khudi"] = (_memory_server(), native)
    secrets = _load_secrets()
    ledger = state_dir / "mcp-installed.json"
    if ledger.is_symlink():
        raise ConfigError("Keep mcp-installed.json local to this machine.")
    try:
        records = json.loads(ledger.read_text(), object_pairs_hook=_unique) if ledger.exists() else {}
        if not all(isinstance(row, dict) and all(server_name(n) and isinstance(v, str) for n, v in row.items())
                   for row in records.values()):
            raise ValueError
    except (ValueError, AttributeError):
        raise ConfigError("Check mcp-installed.json. Cannot verify which entries Khudi owns.") from None

    # Resolve secret-backed entries for digest & apply (never printed!).
    resolved_servers: dict[str, tuple[dict | None, list[str], list[str], bool]] = {}
    secret_digests: dict[str, str] = {}
    for name, (entry, apps) in servers.items():
        if _has_secret_ref(entry):
            res, missing = _resolve_entry(entry, secrets)
            resolved_servers[name] = (res, apps, missing, True)
            if res is not None:
                secret_digests[name] = _digest(res)[:16]
        else:
            resolved_servers[name] = (entry, apps, [], False)

    code = _digest({"profile": selected, "servers": chosen, "secret_digests": secret_digests,
                    "paths": {a: str(p) for a, p in locations.items()},
                    "owned": records, "state": str(state_dir)})[:16]
    if pick and apply:
        if code != review:
            cmd = "khudi mcp use NAME --here" if ws_root else "khudi mcp use NAME"
            raise ConfigError(f"The profile, secrets, or targets changed. Preview again with {cmd}.")
        # Save intent first so a failed switch cannot silently restore the previous profile.
        atomic_write(state_dir / "mcp-active.json",
                     json.dumps({"name": selected, "digest": _digest(chosen), **({"workspace": str(ws_root)} if ws_root else {})}) + "\n",
                     private=True)
    header = f"Workspace MCP profile ({ws_root}) · {selected}" if ws_root else f"MCP profile · {selected}"
    lines, failed = [header], False
    if pick and not apply:
        for name, (entry, apps) in chosen.items():
            lines.append(f"{name} · {_preview_target(entry, secrets)} · {', '.join(apps)}")
    if pick is None and selected == "off" and len(groups) > 1:
        lines.append("Local profiles available. Run khudi mcp profiles.")
    if ws_root:
        labels = {
            "claude": "Claude Code",
            "codex": "Codex",
            "cursor": "Cursor",
            "gemini": "Gemini CLI",
        }
    else:
        labels = {spec.id: spec.label for spec in HARNESSES if resolve_harness_paths(spec)[0] or
                  (spec.id in locations and locations[spec.id].exists())}
        for app, var in (("codex", "CODEX_HOME"), ("hermes", "HERMES_HOME"), ("claude", "CLAUDE_CONFIG_DIR")):
            if os.environ.get(var) and locations[app].parent.is_dir():
                labels[app] = next(spec.label for spec in HARNESSES if spec.id == app)
        if not safe_t3_home(t3_home()):
            labels.pop("t3", None)
            lines.append("Skipped unsafe T3 Code home. Check T3CODE_HOME.")
        if locations["gemini"].exists() or os.environ.get("GEMINI_CLI_HOME"):
            labels["gemini"] = "Gemini CLI"
    unmatched = [row for path, row in records.items() if row and path not in {str(locations[a]) for a in labels if a in locations}]
    if unmatched:
        names = sorted({name for row in unmatched for name in row})
        lines.append("Previous app settings outside this environment. Review separately: " + ", ".join(names))
        failed = apply
    git_top = _git_root(ws_root) if ws_root else None
    for app, label in labels.items():
        path = locations.get(app)
        if not path:
            lines.append(f"{label}: no MCP adapter")
            continue
        owned = records.setdefault(str(path), {})
        wanted_meta = {name: (res, missing, has_sec) for name, (res, apps, missing, has_sec) in resolved_servers.items() if app in apps}
        statuses = []
        stale = sorted(owned.keys() - wanted_meta.keys())
        if (pick or ws_root) and not wanted_meta and not stale:
            continue
        for name in [*wanted_meta, *stale]:
            if name in wanted_meta:
                res, missing, has_sec = wanted_meta[name]
                entry = _native(app, res) if res is not None else None
            else:
                res, missing, has_sec, entry = None, [], False, None
            if name in wanted_meta and missing:
                state = f"missing secret: {', '.join(missing)}"
            elif ws_root and git_top and has_sec and entry is not None and not _git_is_ignored(git_top, path):
                rel = path.relative_to(git_top).as_posix()
                state = f"refused: add {rel} to .gitignore first"
            elif entry and "command" in entry and not shutil.which(entry["command"]):
                state = "command unavailable"
            else:
                try:
                    state = _register(app, path, name, entry, owned.get(name), apply)
                except (OSError, ValueError, TypeError, AttributeError, subprocess.SubprocessError):
                    state = "check app settings"
            if apply and name != "khudi" and name in wanted_meta and state not in ("added", "configured"):
                failed = True
            if apply and (state in ("command unavailable", "check app settings") or
                          state.startswith(("missing secret:", "refused:")) or
                          (name not in wanted_meta and state not in ("removed", "absent"))):
                failed = True
            if apply and name != "khudi" and state in ("added", "removed", "absent"):
                if entry:
                    owned[name] = _digest(entry)
                else:
                    owned.pop(name, None)
                atomic_write(ledger, json.dumps(records, indent=2) + "\n", private=True)
            statuses.append(f"{name} ({state})")
        lines.append(f"{label}: " + (", ".join(statuses) or "no servers selected"))
    if t3:
        lines.append(t3_summary(t3_report() if apply else t3))
    for name, (_, apps) in servers.items():
        if name != "khudi":
            if ws_root:
                user_only = sorted(a for a in apps if a not in locations)
                if user_only:
                    lines.append(f"{name}: user-scope only ({', '.join(user_only)}) — use khudi mcp use {selected} without --here")
            elif (missing_apps := apps - labels.keys()):
                lines.append(f"{name}: app not detected ({', '.join(sorted(missing_apps))})")
    return lines, failed, code


@_locked()
def import_legacy(*, apps: list[str] | None = None, apply: bool = False) -> list[str]:
    """Preview or import server/profile definitions from ~/.cursor/mcp-fleet/fleet.json into mcp.toml (never imports secrets)."""
    cat = catalogue()
    if not cat.exists():
        raise ConfigError(f"No legacy mcp-fleet catalogue found at {cat}.")
    recipes = legacy_profiles()
    doc = json.loads(cat.read_text(encoding="utf-8"))
    raw_servers = doc.get("servers", {})
    default_apps = sorted(set(apps)) if apps else ["claude", "codex", "cursor", "antigravity"]
    if not set(default_apps) <= paths().keys():
        raise ConfigError(f"Unknown app in --apps. Choose from: {', '.join(sorted(paths()))}")

    # Collect profiles and target restrictions per server.
    srv_profiles: dict[str, list[str]] = {}
    srv_targets: dict[str, set[str]] = {}
    srv_unrestricted: set[str] = set()
    for pname, rec in sorted(recipes.items()):
        has_targets = "targets" in rec
        ptargets = set(rec.get("targets", [])) & set(paths())
        for sname in rec.get("servers", []):
            srv_profiles.setdefault(sname, []).append(pname)
            if has_targets:
                srv_targets.setdefault(sname, set()).update(ptargets)
            else:
                srv_unrestricted.add(sname)

    path = profile_path()
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    existing = {n for g in profiles(text).values() for n in g}
    added_names: list[str] = []
    skipped: list[str] = []
    new_text = text

    for raw_name, spec in sorted(raw_servers.items()):
        norm = re.sub(r"[^a-z0-9_-]+", "-", raw_name.lower()).strip("-")
        if not server_name(norm) or norm in existing:
            skipped.append(f"{raw_name} ({'already in mcp.toml' if norm in existing else 'invalid name'})")
            continue
        pnames = sorted(set(srv_profiles.get(raw_name, [])))
        if not pnames:
            skipped.append(f"{raw_name} (not in any profile)")
            continue
        chosen_apps = sorted(default_apps if raw_name in srv_unrestricted else (srv_targets.get(raw_name) or default_apps))
        vals: dict[str, object] = {"apps": chosen_apps, "profiles": pnames}
        if spec.get("defaultUrl") and endpoint(spec["defaultUrl"]):
            vals["url"] = spec["defaultUrl"]
        elif spec.get("urlEnv") and _secret_key(spec["urlEnv"]):
            vals["url_env"] = spec["urlEnv"]
        else:
            skipped.append(f"{raw_name} (no valid url/urlEnv)")
            continue
        hdr_env: dict[str, str] = {}
        raw_hdrs = spec.get("headersEnv")
        if isinstance(raw_hdrs, dict):
            for hk, sk in raw_hdrs.items():
                if _header_name(hk) and _secret_key(sk):
                    hdr_env[hk] = sk
        elif isinstance(raw_hdrs, list):
            # Legacy mcp-fleet list convention: ["Authorization"] -> <SERVER>_AUTH
            prefix = re.sub(r"[^A-Z0-9]+", "_", raw_name.upper()).strip("_")
            for hk in raw_hdrs:
                sk = f"{prefix}_AUTH" if hk.lower() == "authorization" else f"{prefix}_{hk.upper().replace('-', '_')}"
                if _header_name(hk) and _secret_key(sk):
                    hdr_env[hk] = sk
        new_text = _edit(new_text, ("servers", norm), vals)
        if hdr_env:
            new_text = _edit(new_text, ("servers", norm, "headers_env"), hdr_env)
        added_names.append(norm)

    if added_names:
        profiles(new_text)
    if apply and added_names:
        if path.is_symlink():
            raise ConfigError("mcp.toml is a symlink. Review it where it lives.")
        atomic_write(path, new_text, private=True)
    out = [f"{'Imported' if apply else 'Would import'} {len(added_names)} server(s) into {path} (zero secrets copied):"]
    if added_names:
        out.append("  servers: " + ", ".join(added_names))
    if skipped:
        out.append("  skipped: " + ", ".join(skipped))
    if not apply and added_names:
        out.append("Preview only. Run khudi mcp import-legacy --apply to write mcp.toml.")
    elif apply and added_names:
        out.append("Next: load host-local secrets with `khudi mcp secret import-env ~/.cursor/mcp-fleet/urls.env`, then review with `khudi mcp use NAME`.")
    return out
