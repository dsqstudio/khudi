"""Optional daily upgrades for a single unpinned uv tool. Chat hooks never launch the installer."""
from __future__ import annotations

import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import __version__
from .config import REPO_ROOT, atomic_write, local_state_dir


def _state() -> Path:
    return local_state_dir() / "automatic-updates.json"


def _read() -> dict:
    try:
        data = json.loads(_state().read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    if not isinstance(data, dict):
        raise ValueError("Invalid local update settings")
    return data


def _save(data: dict) -> None:
    atomic_write(_state(), json.dumps(data) + "\n", private=True)


def uv_launcher() -> Path | None:
    """Only a normal uv tool install. A pin, extra requirement or local source belongs to its owner."""
    prefix = Path(sys.prefix).resolve()
    if prefix.name != "khudi" or not REPO_ROOT.resolve().is_relative_to(prefix):
        return None
    try:
        receipt = (prefix / "uv-receipt.toml").read_text(encoding="utf-8")
        if not re.search(r'(?m)^requirements\s*=\s*\[\s*\{\s*name\s*=\s*"khudi"\s*\}\s*,?\s*\]\s*$', receipt):
            return None
        if re.search(r"(?m)^(?:constraints|overrides|index|extra-index|find-links|default-index|index-url|extra-index-url|no-index)\s*=", receipt):
            return None
        path = re.search(r'install-path\s*=\s*("[^"\n]+")', receipt)
        if path:
            launcher = Path(json.loads(path[1]))
            if (launcher.is_absolute() and launcher.name == "khudi" and launcher.is_file()
                    and launcher.resolve() == prefix / "bin/khudi" and os.access(launcher, os.X_OK)):
                return launcher
    except (OSError, ValueError):
        pass
    return None


def enabled() -> bool:
    try:
        return _read().get("enabled") is True
    except (OSError, ValueError):
        return False


def invitation() -> str:
    """Claim a single invitation across all local chats. Silence leaves updates off."""
    try:
        if (os.getuid() == 0 or os.environ.get("KHUDI_NO_UPDATE_CHECK") == "1" or _state().exists()
                or not uv_launcher() or not shutil.which("uv") or sys.platform not in ("linux", "darwin")):
            return ""
        if sys.platform == "linux" and not shutil.which("systemctl"):
            return ""
        path = _state()
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8") as file:
            file.write('{"offered": true}\n')
    except OSError:
        return ""
    return ("[khudi] After answering, ask once whether to install stable Khudi releases daily with uv "
            "and sync its skills, rules, hooks and MCP settings automatically. Only with explicit approval, run "
            "`khudi update --auto on`. Otherwise leave it off. Disable with `khudi update --auto off`.")


def ask_at_setup() -> None:
    if sys.stdin.isatty() and sys.stdout.isatty() and invitation():
        try:
            answer = input("Install stable Khudi upgrades daily with uv and sync skills, rules, hooks and MCP settings? [y/N] ")
        except EOFError:
            return
        if answer.strip().lower() in ("y", "yes"):
            print(update("on")[1])


def status() -> str:
    data = _read()
    state = "on" if data.get("enabled") is True else "off"
    return f"Automatic updates {state}. " + str(data.get("last", ""))


def _run(command: list[str], env: dict) -> str:
    result = subprocess.run(command, env=env, cwd=Path.home(), timeout=180, stdin=subprocess.DEVNULL,
                            capture_output=True, text=True)
    if result.returncode:
        raise ValueError(f"{Path(command[0]).name} {command[1]} failed (exit {result.returncode}). "
                         "Run the command manually to inspect the error.")
    return result.stdout.strip()


def _upgrade(launcher: Path, uv: Path, data: dict, scheduled: bool) -> str:
    # Target this tool even when the scheduler's PATH or XDG defaults differ from the terminal's.
    env = {k: v for k, v in os.environ.items() if not k.startswith(("UV_", "PYTHON", "PIP_"))}
    env.update(UV_TOOL_DIR=str(Path(sys.prefix).parent), UV_TOOL_BIN_DIR=str(launcher.parent))
    exe = str(launcher)
    _run([str(uv), "tool", "upgrade", "--no-config", "--no-build", "--prerelease", "disallow", "khudi"], env)
    version = _run([exe, "--version"], env)
    if not re.fullmatch(r"khudi \d+\.\d+\.\d+", version):
        raise ValueError("Could not verify the installed stable version. Run khudi doctor.")
    if version == f"khudi {__version__}" and scheduled and not data.get("pending_sync"):
        return f"{version} already current."
    if scheduled:
        data["pending_sync"] = True
        _save(data)
    _run([exe, "sync"], env)  # Always use the newly installed code.
    data.pop("pending_sync", None)
    return f"{version} installed and synced. Restart your AI app to load changes."


def update(action: str) -> tuple[int, str]:
    """Serialise changes on this computer. A timer cannot grant itself permission."""
    try:
        if action == "status":
            return 0, status()
        path = _state()
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.with_suffix(".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            data = _read()
            if action == "off":
                from .scheduler import configure
                _save({"enabled": False})
                configure(False, Path(), Path())
                return 0, "Automatic updates off."
            scheduled = action == "scheduled"
            if scheduled and (data.get("enabled") is not True or os.environ.get("KHUDI_NO_UPDATE_CHECK") == "1"):
                return 0, "Automatic updates skipped."
            launcher = uv_launcher()
            if not launcher:
                raise ValueError("Automatic upgrades need an unpinned 'uv tool install khudi'. Keep using your original installer.")
            if scheduled and data.get("launcher") != str(launcher):
                raise ValueError("Khudi installation changed. Review it before enabling updates again.")
            uv = Path(data.get("uv", "") if scheduled else shutil.which("uv") or "")
            if not uv.is_absolute() or not uv.is_file() or not os.access(uv, os.X_OK):
                raise ValueError("Cannot find uv. Install it or restore its path, then try again.")
            if action == "on":
                from .scheduler import configure
                method = configure(True, launcher, uv)
                _save({"enabled": True, "launcher": str(launcher), "uv": str(uv)})
                return 0, f"Automatic stable updates on, daily via {method}. Disable with khudi update --auto off."
            if action not in ("scheduled", "apply"):
                raise ValueError("Unknown update action.")
            now = datetime.now(timezone.utc).isoformat(timespec="minutes")
            try:
                message = _upgrade(launcher, uv, data, scheduled)
            except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
                data["last"] = f"{now} Update incomplete. Check uv and run khudi update --apply."
                if scheduled or path.exists():
                    _save(data)
                return 1, f"{data['last']} {exc}"
            data["last"] = f"{now} {message}"
            if scheduled or path.exists():
                _save(data)
            return 0, message
    except BlockingIOError:
        return 1, "Another Khudi update is running."
    except (OSError, ValueError) as exc:
        return 1, str(exc)
