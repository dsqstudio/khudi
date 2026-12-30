"""Per-user scheduling for the opted-in stable updater. No shell or project cwd."""
from __future__ import annotations

import json
import os
import plistlib
import subprocess
import sys
from pathlib import Path

from .config import atomic_write

_LABEL = "studio.dsq.khudi.update"
_TIMER = "khudi-update.timer"
_MARKER = "Managed by khudi update"
_PATHS = (
    "KHUDI_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME", "UV_TOOL_DIR", "UV_TOOL_BIN_DIR",
    "DSH_HOME", "CODEX_HOME", "HERMES_HOME", "CLAUDE_CONFIG_DIR", "GEMINI_CLI_HOME", "T3CODE_HOME",
)
_TIMER_TEXT = f"""# {_MARKER}
[Timer]
OnCalendar=*-*-* 10:00:00
RandomizedDelaySec=1h
Persistent=true

[Install]
WantedBy=timers.target
"""


def _absolute(name: str, value: str) -> str:
    if not Path(value).is_absolute() or not value.isprintable():
        raise ValueError(f"{name} needs an absolute path without control characters")
    return value


def _run(*args: str, missing_ok: bool = False) -> None:
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=30)
    except subprocess.TimeoutExpired as exc:
        raise OSError(f"{args[0]} timed out") from exc
    # launchctl bootout returns 113 for an absent label and 3 for no such process.
    if result.returncode and not (missing_ok and result.returncode in (3, 113)):
        raise OSError(result.stderr.strip() or f"{args[0]} exited with {result.returncode}")


def _service(launcher: str, env: dict[str, str]) -> str:
    # systemd rejects these in executable names even inside quoted strings.
    if any(c in launcher for c in ("'", '"', "\\")):
        raise ValueError("systemd cannot run a launcher with quotes or backslashes in its path")

    def quoted(value: str) -> str:
        return json.dumps(value.replace("%", "%%"), ensure_ascii=False)

    lines = [f"# {_MARKER}", "[Service]", "Type=oneshot", "WorkingDirectory=/"]
    lines.extend("Environment=" + quoted(f"{k}={v}") for k, v in env.items())
    # The ':' executable prefix disables systemd's expansion of dollar signs.
    lines.append(f'ExecStart={quoted(":" + launcher)} update --scheduled')
    return "\n".join(lines) + "\n"


def _agent(launcher: str, env: dict[str, str]) -> str:
    xml = plistlib.dumps({
        "Label": _LABEL,
        "ProgramArguments": [launcher, "update", "--scheduled"],
        "EnvironmentVariables": env,
        "WorkingDirectory": "/",
        "StartCalendarInterval": {"Hour": 10, "Minute": 0},
    }).decode()
    return xml.replace("<plist ", f"<!-- {_MARKER} -->\n<plist ", 1)


def configure(enabled: bool, launcher: Path, uv: Path) -> str:
    """Install or remove our daily job. The caller owns consent and install checks."""
    linux = sys.platform.startswith("linux")
    if not linux and sys.platform != "darwin":
        raise ValueError("Automatic updates need Linux with user systemd or macOS")
    if os.getuid() == 0:
        raise ValueError("Configure automatic updates as your own user, without sudo")

    if linux:
        kind = "systemd user timer"
        base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
        folder = Path(_absolute("XDG_CONFIG_HOME", base)) / "systemd/user"
        job = folder / _TIMER
        files = [job.with_suffix(".service"), job]
        control = ("systemctl", "--user")
    else:
        kind = "macOS LaunchAgent"
        job = Path.home() / "Library/LaunchAgents" / f"{_LABEL}.plist"
        files = [job]
        domain = f"gui/{os.getuid()}"

    previous = {}
    marker = f"# {_MARKER}" if linux else f"<!-- {_MARKER} -->"
    for path in files:
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise ValueError(f"Refusing to replace {path}")
        if path.exists():
            text = path.read_text(encoding="utf-8")
            if marker not in text.splitlines()[:3]:
                raise ValueError(f"Khudi does not manage {path}")
            previous[path] = text

    if enabled:
        exe = _absolute("khudi", str(launcher))
        _absolute("uv", str(uv))  # Stored by the caller with the user's consent.
        env = {k: _absolute(k, os.path.expanduser(os.environ[k])) for k in _PATHS if os.environ.get(k)}
        if linux:
            contents = [_service(exe, env), _TIMER_TEXT]
        else:
            contents = [_agent(exe, env)]
    elif not previous:
        return kind

    if job in previous and not linux:
        _run("launchctl", "bootout", f"{domain}/{_LABEL}", missing_ok=True)
    if job in previous and linux and not enabled:
        _run(*control, "disable", "--now", job.name)

    activating = False
    try:
        if enabled:
            for path, text in zip(files, contents):
                atomic_write(path, text, private=True)
        else:
            for path in previous:
                path.unlink()
        if linux:
            _run(*control, "daemon-reload")
            if enabled:
                activating = True
                _run(*control, "enable", "--now", job.name)
        elif enabled:
            _run("launchctl", "bootstrap", domain, str(job))
    except (ValueError, OSError):
        # Never leave a failed first install set to run on the next login.
        try:
            if activating and job not in previous:
                _run(*control, "disable", "--now", job.name)
        finally:
            for path in files:
                if path in previous:
                    atomic_write(path, previous[path], private=True)
                else:
                    path.unlink(missing_ok=True)
            if linux:
                _run(*control, "daemon-reload")
                if job in previous and not enabled:
                    _run(*control, "enable", "--now", job.name)
            elif job in previous:
                _run("launchctl", "bootstrap", domain, str(job))
        raise
    return kind
