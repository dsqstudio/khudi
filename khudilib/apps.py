"""Ask any AI app one thing, in a closed room. Everything that is different about each app is in APPS, and nowhere else.

The room is Khudi's own: the app gets its sign-in and an empty home folder, so the tester's files, memory, rules, and
skills are not there, whichever app it is. To use an app that is not listed, describe it in khudi.toml:

    [apps.myapp]
    command = "myapp run --model {model} {prompt}"   # without {prompt}, the request goes in on stdin
    sign_in = ["~/.config/myapp/auth.json"]          # what it needs to know who you are, and nothing else
    keep = ["MYAPP_API_KEY"]                         # or the environment variable it signs in with
"""
from __future__ import annotations

import functools
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from .config import REPO_ROOT, data_root, load_config
from .layers import LayerError

TIMEOUT = 420
STOP = threading.Event()


@dataclass(frozen=True)
class App:
    name: str
    work: tuple[str, ...]  # the command for a request, with {root}, {model}, and {prompt} where the app wants them
    think: tuple[str, ...] = ()  # the command for a question that needs no tools. Empty: the same one
    model: tuple[str, ...] = ("--model", "{model}")
    sign_in: tuple[str, ...] = ()
    judge: str = ""  # the model that grades, unless the user picks one
    inside: str = ""  # set in the environment when Khudi is started from inside this app
    keep: tuple[str, ...] = ()  # environment the app signs in with
    events: bool = False  # it reports what it did as JSON lines
    closes_itself: bool = False  # it can shut out the home folder by its own settings
    cloud: tuple[tuple[str, str], ...] = ()  # (if this is set, names that start with this are needed to sign in)
    nests: bool = True  # it can sign in, and its own sandbox works, inside Khudi's room
    account_rules: bool = False  # it also fetches rules from the user's online account, which no local wall can stop

    @property
    def program(self) -> str:
        return self.work[0]


APPS: dict[str, App] = {
    "agy": App("Antigravity", ("agy", "--sandbox", "--print={prompt}"), nests=False),
    "claude": App(
        "Claude Code",
        ("claude", "-p", "--output-format", "stream-json", "--verbose", "--no-session-persistence", "--setting-sources", "project", "--strict-mcp-config", "--settings", "{settings}"),
        ("claude", "-p", "--output-format", "stream-json", "--verbose", "--no-session-persistence", "--setting-sources", "project", "--strict-mcp-config", "--settings", "{settings}", "--tools", ""),
        judge="sonnet",
        inside="CLAUDECODE",
        keep=("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL", "CLAUDE_CONFIG_DIR", "CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX", "CLAUDE_CODE_USE_FOUNDRY"),
        cloud=(("CLAUDE_CODE_USE_BEDROCK", "AWS_"), ("CLAUDE_CODE_USE_VERTEX", "GOOGLE_"), ("CLAUDE_CODE_USE_FOUNDRY", "AZURE_")),
        events=True,
        closes_itself=True,
    ),
    "codex": App(
        "Codex",
        ("codex", "exec", "--skip-git-repo-check", "--ephemeral", "-s", "workspace-write", "--add-dir", "{root}", "-"),
        ("codex", "exec", "--skip-git-repo-check", "--ephemeral", "-s", "read-only", "-"),
        sign_in=("~/.codex/auth.json",),
        inside="CODEX_THREAD_ID",
        keep=("CODEX_API_KEY", "OPENAI_API_KEY", "OPENAI_BASE_URL"),
    ),
    "cursor": App(
        "Cursor",
        ("cursor-agent", "-p", "--trust", "--sandbox", "enabled", "--output-format", "text"),
        ("cursor-agent", "-p", "--trust", "--sandbox", "enabled", "--output-format", "text", "--mode", "ask"),
        sign_in=("~/.config/cursor/auth.json",),
        inside="CURSOR_AGENT",
        keep=("CURSOR_API_KEY",),
        nests=False,
        account_rules=True,
    ),
}


def apps() -> dict[str, App]:
    """The apps Khudi knows, and any the user described in khudi.toml. Theirs win."""
    found = dict(APPS)
    for key, row in (load_config().get("apps") or {}).items():
        words = tuple(shlex.split(str(row.get("command") or ""))) if isinstance(row, dict) else ()
        if not words:
            raise LayerError(f'khudi.toml: [apps.{key}] needs command = "..."')
        found[key] = App(str(row.get("name") or key), words, model=(), sign_in=tuple(str(x) for x in row.get("sign_in") or ()), keep=tuple(str(x) for x in row.get("keep") or ()), judge=str(row.get("judge") or ""))
    return found


def pick_app(wanted: str = "") -> str:
    """The app the user named, the one in khudi.toml, the one Khudi was started from, or the first one that is here."""
    known = apps()
    wanted = wanted or str((load_config().get("test") or {}).get("app") or "")
    if wanted:
        if wanted not in known:
            raise LayerError(f"--app can be {', '.join(known)}. To use another, describe it in khudi.toml: https://dsqstudio.github.io/khudi/08-under-the-hood.html#any-ai-app")
        if not shutil.which(known[wanted].program):
            raise LayerError(f"{known[wanted].name} needs its command-line program '{known[wanted].program}'")
        return wanted
    here = [k for k, a in known.items() if shutil.which(a.program)]
    if not here:
        raise LayerError(f"this needs the command-line program of an AI app, for example: {', '.join(sorted(a.program for a in known.values()))}")
    return next((k for k in here if known[k].inside and os.environ.get(known[k].inside)), here[0])


def version(app: str) -> str:
    try:
        out = subprocess.run([apps()[app].program, "--version"], capture_output=True, text=True, timeout=20, stdin=subprocess.DEVNULL).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""
    m = re.search(r"\d[\w.-]*", out)
    return m.group(0)[:30] if m else ""


# ---------------------------------------------------------------- the room


@functools.lru_cache(maxsize=None)
def _walls() -> tuple[str, ...]:
    """The program that builds the room: bubblewrap, fetched for this run by Nix if it is not here. Empty if there is none."""
    if not sys.platform.startswith("linux"):
        return ()
    for cmd in (("bwrap",), ("nix", "--extra-experimental-features", "nix-command flakes", "shell", "nixpkgs#bubblewrap", "-c", "bwrap")):
        if shutil.which(cmd[0]):
            try:
                if subprocess.run([*cmd, "--ro-bind", "/", "/", "--dev", "/dev", "true"], capture_output=True, timeout=180).returncode == 0:
                    return cmd
            except (OSError, subprocess.TimeoutExpired):
                continue
    return ()


def closed(app: str) -> bool:
    """Can the tester's own files, rules, and skills be kept out of a run with this app on this computer?"""
    a = apps()[app]
    return a.closes_itself or (a.nests and bool(_walls()))


def clean(app: str) -> bool:
    """Is nothing of the tester's own in the answers?"""
    return closed(app) and not apps()[app].account_rules


def _programs() -> list[str]:
    """Folders inside the home folder that hold programs, which must stay readable."""
    home = Path.home().resolve()
    places = [Path(x) for x in os.environ.get("PATH", "").split(os.pathsep) if os.path.isabs(x)] + [Path(sys.prefix), Path(sys.base_prefix), data_root() / "khudilib", data_root() / "core", REPO_ROOT / "khudi"]
    return sorted({str(q) for p in places for q in (p.absolute(), p.resolve()) if q.exists() and q != home and home in q.parents})


_OUTSIDE = ("/mnt", "/media", "/run/media")


def _build_room(a: App, root: Path, private: list[Path]) -> list[str]:
    home = Path.home().resolve()
    out = [*_walls(), "--die-with-parent", "--unshare-pid", "--unshare-ipc", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp"]
    out += ["--tmpfs", "/run"]  # the desktop, the keyring, and container services listen here, and would act outside the room
    for p in ("/run/current-system", "/run/nscd", "/run/resolvconf", "/run/systemd/resolve"):  # programs, and looking up addresses
        out += ["--ro-bind-try", p, p]
    out += ["--tmpfs", str(home)]
    for p in [*(Path(x) for x in _OUTSIDE), *private]:
        if p.is_dir() and home not in p.parents and p != home:
            out += ["--tmpfs", str(p)]
    program = Path(shutil.which(a.program) or a.program).resolve()
    for p in dict.fromkeys([*_programs(), *([str(program.parent)] if home in program.parents else [])]):
        out += ["--ro-bind", p, p]
    for s in a.sign_in:  # the app may renew its own sign-in, so this one place is not read-only
        p = Path(s).expanduser()
        if p.exists():
            out += ["--bind", str(p.resolve()), str(p)]
    return [*out, "--bind", str(root), str(root), "--"]


def _settings(root: Path | None, private: list[Path]) -> str:
    """The same room, written as settings for an app that closes itself."""
    shut = [str(p) for p in (Path.home().resolve(), *(Path(x) for x in _OUTSIDE), *private) if p.exists()]
    rules: dict = {"disableAllHooks": True, "disableSkillShellExecution": True, "includeGitInstructions": False, "permissions": {"deny": [*(f"Read(/{p}/**)" for p in shut), "SendMessage", "ListAgents"]}}
    if root:
        rules["sandbox"] = {
            "enabled": True,
            "failIfUnavailable": True,  # without this, commands are refused quietly and the skill looks useless
            "autoAllowBashIfSandboxed": True,
            "allowUnsandboxedCommands": False,
            "filesystem": {"allowWrite": [str(root)], "denyRead": shut, "allowRead": [str(root), *_programs()]},
        }
        rules["permissions"]["allow"] = ["Edit", "Write", "Skill"]
    return json.dumps(rules)


def command(app: str, model: str, root: Path | None, private: list[Path], prompt: str = "") -> list[str]:
    """The whole command for one request. Without a root it is only a question, such as the judge's."""
    a = apps()[app]
    words = list(a.work if root else a.think or a.work)
    if model and a.model:
        words[2 if words[1:2] == ["exec"] else 1 : 2 if words[1:2] == ["exec"] else 1] = list(a.model)
    put = {"{root}": str(root or ""), "{model}": model, "{prompt}": prompt, "{settings}": ""}
    if "{settings}" in words:
        put["{settings}"] = _settings(root, private)
    return [functools.reduce(lambda w, kv: w.replace(*kv), put.items(), w) for w in words]


_PLAIN = {"PATH", "HOME", "USER", "LOGNAME", "SHELL", "LANG", "LANGUAGE", "TERM", "TZ", "TMPDIR", "LOCALE_ARCHIVE", "XDG_CONFIG_HOME", "XDG_DATA_HOME"}
_PLAIN |= {"HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY", "SSL_CERT_FILE", "SSL_CERT_DIR", "NIX_SSL_CERT_FILE", "CURL_CA_BUNDLE", "REQUESTS_CA_BUNDLE", "NODE_EXTRA_CA_CERTS"}


def quiet_env(app: str = "") -> dict[str, str]:
    """Only what a program needs to run, and what this app signs in with. The user's other keys stay outside."""
    known = [apps()[app]] if app else []
    keep = _PLAIN | {k for a in known for k in a.keep}
    # NixOS shells replace PATH unless these two say that it is set, and then the skill's own programs are not found.
    starts = ("LC_", "__NIXOS_", "__ETC_", *(prefix for a in known for flag, prefix in a.cloud if os.environ.get(flag)))
    env = {k: v for k, v in os.environ.items() if k in keep or k.upper() in _PLAIN or k.startswith(starts)}
    return {**env, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}  # the tester's name is not part of the test


def ask(app: str, model: str, prompt: str, *, root: Path | None, private: list[Path]) -> dict:
    """Ask the app once. Returns {reply, model, cost_usd, seconds, tokens, opened} or {error}."""
    if STOP.is_set():
        return {"error": "stopped"}
    a, env = apps()[app], quiet_env(app)
    with tempfile.TemporaryDirectory(prefix="khudi-judge-") as empty:
        place = root or Path(empty).resolve()
        if root:
            env["PATH"] = f"{root / 'bin'}{os.pathsep}{env.get('PATH', '')}"
        words = command(app, model, root, private, prompt)
        walls = _build_room(a, place, private) if a.nests and not a.closes_itself and _walls() else []
        if walls:
            env["SHELL"] = "/bin/sh"  # the user's own shell and its settings stay outside
        t0 = time.monotonic()
        try:
            rc = subprocess.run([*walls, *words], input="" if any("{prompt}" in w for w in a.work) else prompt, cwd=root / "work" if root else place, env=env, capture_output=True, text=True, timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            return {"error": f"no answer in {TIMEOUT} seconds"}
        except OSError as exc:
            return {"error": str(exc)}
    out: dict = {"reply": rc.stdout.strip(), "model": model or "default", "cost_usd": None, "tokens": None, "seconds": round(time.monotonic() - t0, 1)}
    if a.events:
        return _read_events(rc, out)
    if rc.returncode != 0:
        return {"error": (rc.stderr or rc.stdout).strip()[-300:] or f"exit {rc.returncode}"}
    return out if out["reply"] else {"error": "the answer was empty"}


def _read_events(rc: subprocess.CompletedProcess, out: dict) -> dict:
    events = []
    for line in rc.stdout.splitlines():
        try:
            events.append(json.loads(line))
        except ValueError:
            continue
    d = next((e for e in reversed(events) if isinstance(e, dict) and e.get("type") == "result"), None)
    if d is None:
        return {"error": (rc.stderr or rc.stdout).strip()[-300:] or "no answer"}
    if d.get("is_error"):
        return {"error": str(d.get("result") or d.get("errors") or d.get("subtype"))[:300]}
    used, use = d.get("modelUsage") or {}, d.get("usage") or {}
    out.update(
        opened=_opened(events),
        reply=str(d.get("result") or ""),
        model=max(used, key=lambda m: used[m].get("outputTokens", 0), default=out["model"]),
        cost_usd=d.get("total_cost_usd"),
        tokens=sum(int(use.get(k) or 0) for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")),
    )
    return out if out["reply"] else {"error": "the answer was empty"}


def _opened(events: list[dict]) -> set[str]:
    """The skills this answer opened, through a skill tool or by reading the file."""
    found: set[str] = set()
    for e in events:
        message = e.get("message") if isinstance(e, dict) else None
        for block in (message.get("content") or []) if isinstance(message, dict) else []:
            if isinstance(block, dict) and block.get("type") == "tool_use":
                given = block.get("input") or {}
                if block.get("name") == "Skill":
                    found.add(str(given.get("skill") or given.get("command") or ""))
                found.update(re.findall(r"skills/([\w.-]+)/SKILL\.md", json.dumps(given)))
    return found
