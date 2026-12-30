"""Harness detection, skill projection, always-on rules, and hook wiring across AI harnesses."""
from __future__ import annotations

import fcntl
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from . import __version__
from .config import REPO_ROOT, atomic_write, _parse_simple_toml, active_brain, data_root, khudi_home
from .core import REALIGN, build_core
from .layers import collect_skills
from .names import SHIPPED_BEFORE_07


@dataclass(frozen=True)
class HarnessSpec:
    id: str
    label: str
    detect_paths: tuple[str, ...]
    skills_dir: str
    rule_path: str
    cursor_frontmatter: bool = False
    mcp_add: tuple[str, ...] = ()  # its commands run in a sandbox that cannot save to Khudi's folder, and this connects `khudi mcp`, which can
    hook: bool = False  # Claude relies on hooks alone. Codex keeps its rule as a fallback.


HARNESSES: tuple[HarnessSpec, ...] = (
    HarnessSpec("claude", "Claude Code", ("~/.claude",), "~/.claude/skills", "~/.claude/rules/khudi.md", hook=True),
    HarnessSpec("cursor", "Cursor", ("~/.cursor",), "~/.cursor/skills", "~/.cursor/rules/khudi.mdc", True),
    HarnessSpec(
        "antigravity",
        "Antigravity",
        ("~/.gemini/antigravity", "~/.gemini/config", "~/.gemini/antigravity-cli"),
        "~/.gemini/antigravity/skills",
        "~/.gemini/config/rules/khudi.md",
    ),
    HarnessSpec("codex", "Codex", ("~/.codex", "~/.agents"), "~/.codex/skills", "~/.codex/AGENTS.md", mcp_add=("codex", "mcp", "add", "khudi")),
    HarnessSpec("deepseek", "DeepSeek Harness", ("~/.dsh",), "{root}/skills", "{root}/AGENTS.md"),
    HarnessSpec("t3", "T3 Code", ("~/.t3", "~/.t3code", "~/.config/t3code"), "{root}/skills", "{root}/rules/khudi.md"),
    HarnessSpec("hermes", "Hermes", ("~/.hermes", "~/.config/hermes"), "{root}/skills", "{root}/rules/khudi.md"),
    HarnessSpec("openclaw", "OpenClaw", ("~/.openclaw", "~/.config/openclaw"), "{root}/skills", "{root}/rules/khudi.md"),
    HarnessSpec("rakazo", "Rakazo", ("~/.rakazo", "~/.config/rakazo"), "{root}/skills", "{root}/rules/khudi.md"),
)


def _resolve_root(spec: HarnessSpec) -> Path:
    if spec.id in ("deepseek", "t3"):
        home = os.environ.get("DSH_HOME" if spec.id == "deepseek" else "T3CODE_HOME", "")
        if home.strip():
            # Never expand a different user's home.
            return Path(home).expanduser() if home == "~" or home.startswith("~/") else Path(home)
    for cand in spec.detect_paths:
        p = Path(cand).expanduser()
        if p.exists():
            return p
    return Path(spec.detect_paths[0]).expanduser()


def t3_home() -> Path:
    """The same T3 root for app detection, rules, skills and connection checks."""
    return _resolve_root(next(spec for spec in HARNESSES if spec.id == "t3"))


def safe_t3_home(folder: Path) -> bool:
    """A relative override can point at a different project on the next sync."""
    return (folder.is_absolute() and folder != folder.parent and ".." not in folder.parts
            and not any(path.is_symlink() for path in (folder, folder / "rules", folder / "skills", folder / "userdata")))


def _safe_home(spec: HarnessSpec, folder: Path) -> bool:
    if spec.id == "t3":
        return safe_t3_home(folder)
    return spec.id != "deepseek" or (folder.is_absolute() and not folder.is_symlink() and not (folder / "skills").is_symlink())


def resolve_harness_paths(spec: HarnessSpec) -> tuple[bool, Path, Path]:
    """Return (detected, skills_dir, rule_file) for a harness spec."""
    folder = _resolve_root(spec)
    detected = _safe_home(spec, folder) and folder.is_dir()
    root = str(folder)
    skills_dir = Path(os.path.expanduser(spec.skills_dir).replace("{root}", root))
    rule_file = Path(os.path.expanduser(spec.rule_path).replace("{root}", root))
    return detected, skills_dir, rule_file


def detect_harnesses() -> list[tuple[HarnessSpec, bool, Path]]:
    """Return [(spec, detected, resolved_skills_dir)] for known harnesses."""
    out: list[tuple[HarnessSpec, bool, Path]] = []
    for spec in HARNESSES:
        found, sdir, _ = resolve_harness_paths(spec)
        out.append((spec, found, sdir))
    return out


def render_always_on_rule(khudi_bin: Path | str, *, cursor_frontmatter: bool = False, memory: str = "") -> str:
    """The short rule each AI app always loads. It names only core commands, so it is true for every setup.

    With `memory`, the rule also carries what the user has settled, so that it is there when a chat opens in any app.
    """
    read_first = (
        f"What the user has settled is in the `<khudi-context>` block below, and Khudi keeps it up to date. Follow it from your first word. When a request touches one of the listed topics, even loosely, load the rest first: `{khudi_bin} hydrate --task <topic> \"<request>\"` (or MCP `khudi_hydrate`)."
        if memory
        else f"If no hook has given you a `<khudi-context>` block this session, run `{khudi_bin} hydrate \"<topic>\"` (or MCP `khudi_hydrate`) before you plan, draft, or recommend. When the topic changes to one of the listed playbooks, load it with `--task <topic>`."
    )
    for mark in ("<!-- khudi:", "</khudi-context>"):  # somebody may have logged a line about Khudi itself
        memory = memory.replace(mark, mark.replace("<", "("))
    block = f"\n<khudi-context>\n{memory.strip()}\n</khudi-context>\n" if memory else ""
    header = (
        "---\ndescription: Khudi, the user's own memory. Read it before acting, and log corrections as they happen.\nalwaysApply: true\n---\n\n"
        if cursor_frontmatter
        else ""
    )
    return header + f"""# Khudi: the user's own memory

1. **Read first.** For Dreaming, begin with the cases. Otherwise, follow this guidance. {read_first} If the current repository has a `.khudi/` folder, pass its path (`cwd`) to `khudi_hydrate` (or run `{khudi_bin} hydrate` there) so trusted project case law loads alongside personal memory. If a follow-up is ambiguous and the case is missing, look again with their words, the subject and the choice at stake. Leave their motives open.
2. **The user comes first.** What they have settled beats any skill, layer, or habit of yours, wherever the two disagree. Never break a `rule` entry unless they say so now. Shared repository case law (`.khudi/`) governs project conventions and never overrides personal safety or privacy rules.
3. **Learn as you go.** {"" if memory else REALIGN + " "}Log corrections and lasting preferences with `{khudi_bin} remember "<their exact words>"` or MCP `khudi_append`. Keep the request and what happened (`--did`) with its `--source`. Put only what they settled in `--call`. If unclear, omit it and keep the case. Separate your reading (`--read`) and the mistake (`--cause`). Give a next step (`--next`) only with a settled call. Skip one-off requests. Write to the user's personal brain by default. Never pitch `.khudi/` unprompted; only offer to share a case into a repo's `.khudi/` right after catching a project-specific misalignment teammates would hit too, always showing a sanitized preview first (`{khudi_bin} repo share <id> --dry-run` or MCP `khudi_append` with `repo_path` and `user_confirmed=false`) and reassuring plainly that personal voice and `WISDOM.md` stay private and nothing loads without review and trust.
4. **Only the user changes their principles.** Keep suggestions in `dreams.md`. Edit `WISDOM.md` only with their explicit approval.
5. **Dreaming is separate.** On `[khudi] Dreaming due`, finish what the user asked first. Then run `khudi-dream` in a fresh session without this conversation or your conclusions. If that is unavailable, leave it due. Keep it quiet.
6. **Pass on notices briefly.** Mention `[khudi]` setup, backup, update, and untrusted or changed `.khudi/` repo notices once, after the current request is done. Never update or run `{khudi_bin} repo trust` without the user's explicit yes — offer `{khudi_bin} repo review` first so they can inspect every line (or let them run `{khudi_bin} repo trust` in their terminal).
7. **It is theirs.** Before you rewrite something they made, read the original whole, say what makes it theirs, and show what you would remove. Help the user change, replace, or remove anything here. Extra abilities are optional layers: `{khudi_bin} layer list --all`.
8. **Khudi help.** Run `{khudi_bin} help` and show their layers with plain English examples in a compact text block.
9. **Make skills better, with proof.** Leave repeated corrections for Dreaming. Use `khudi-improve` when the user asks to test or change a skill. Never edit an installed skill: the next update would undo it. Their own version lives in `brain/skills/<name>/`.
""" + block


def published(rule_file: Path) -> bool:
    """True unless it is certain that no git repository will pick this file up. Their memory must not travel with one."""
    if rule_file.is_symlink():  # somebody keeps it elsewhere, and that place may be shared
        return True
    folder = rule_file.parent.resolve()
    if not any((p / ".git").is_file() or (p / ".git/HEAD").exists() for p in (folder, *folder.parents)):  # an empty .git is no repository
        return False
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    try:
        return subprocess.run(["git", "-C", str(folder), "check-ignore", "-q", rule_file.name], capture_output=True, env=env).returncode != 0
    except OSError:
        return True


def _memory_for(spec: HarnessSpec, rule_file: Path, brain_dir: Path | None) -> str:
    """What this app's rule file should carry.

    Nothing if the app has a hook, if the file could be published, if this is not the brain in use, or if the contacts
    cannot be read, because then nobody can tell who asked not to be mentioned.
    """
    if spec.hook or brain_dir is None or not (brain_dir / "log.md").is_file() or brain_dir.resolve() != active_brain() or published(rule_file):
        return ""
    from .people import hide_blocked, people_problem

    if people_problem(brain_dir):
        return ""
    return hide_blocked(brain_dir, build_core(brain_dir, scope="global")[0])


def _rule_text(
    spec: HarnessSpec, rule_file: Path, brain_dir: Path | None, *, khudi_bin: str | None = None,
) -> str:
    if spec.id == "t3":
        # T3 can share this file with agents the user has never connected to their memory.
        return (_TITLE + "\n\nUse `khudi_hydrate` only through a Khudi connection the user has approved "
                "for this agent and workspace. If there is no such connection, leave personal memory alone. "
                "For setup, `khudi mcp t3` previews the options. Ask before sharing access.\n")
    text = render_always_on_rule(
        khudi_bin or khudi_command(), cursor_frontmatter=spec.cursor_frontmatter,
        memory=_memory_for(spec, rule_file, brain_dir),
    )
    # Antigravity requires an activation trigger on modular global rules.
    return "---\ntrigger: always_on\n---\n\n" + text if spec.id == "antigravity" else text


def outdated_rules(brain_dir: Path) -> list[tuple[HarnessSpec, Path]]:
    """The apps whose rule file holds something other than the memory of today. Only files that `khudi sync` wrote."""
    if active_brain() is None or brain_dir.resolve() != active_brain():
        return []
    ours, out = _read_record().get(_RULES) or {}, []
    for spec in HARNESSES:
        detected, _, rule_file = resolve_harness_paths(spec)
        if spec.hook or not detected or str(rule_file) not in ours or not rule_file.is_file():
            continue
        old = rule_file.read_bytes().decode("utf-8", errors="replace").replace("\r\n", "\n")
        if _TITLE in old and _rule_text(spec, rule_file, brain_dir).strip() not in old:  # no title: the user took it out
            out.append((spec, rule_file))
    return out


def refresh_memory(brain_dir: Path) -> list[str]:
    """Bring the memory in each app's rule file up to date. Returns the apps where that did not work."""
    failed = []
    for spec, rule_file in outdated_rules(brain_dir):
        try:
            if not write_rule(rule_file, _rule_text(spec, rule_file, brain_dir), t3=spec.id == "t3"):
                failed.append(f"{spec.label} ({rule_file})")
        except (OSError, ValueError):  # one app's file may be read-only, and the others still count
            failed.append(f"{spec.label} ({rule_file})")
    return failed


_RULES = "rule files"  # in installed.json, beside the skills: the rule files this Khudi looks after
_TITLE = "# Khudi: the user's own memory"


HOOK_EVENTS = ("SessionStart", "UserPromptSubmit")


_HOOK_RE = re.compile(r"""(?:^|[\s/'"])(?:khudi(?:@[\w.]+)?['"]?|-m\s+khudilib)\s+hook(?=[\s;&|)'"]|$)""")


# The program directly before `hook`, however it was started. Everything around it belongs to the user.
_PROGRAM_RE = re.compile(r"""(?:(?:\S*uvx\S*|uv tool run|pipx run)\s+)?(?:"[^"]*"|'[^']*'|[^\s"'=;&|]+)(?:\s+-m\s+khudilib)?\s+hook\b""")


def _claude_invocation(command: str) -> re.Match | None:
    # An earlier command such as `echo hook` is not the programme we want.
    hook = _HOOK_RE.search(command)
    if hook:
        return next((m for m in _PROGRAM_RE.finditer(command) if m.end() == hook.end()), None)
    return None


def claude_hook_program(command: str) -> str | None:
    """The quoted programme without the shell wrapper, hook subcommand or its arguments."""
    invocation = _claude_invocation(command)
    return invocation[0].removesuffix("hook").rstrip() if invocation else None


def _guarded_default(command: str, current: str) -> bool:
    """The two known executable checks, with no extra arguments or shell commands."""
    for prefix, suffix in (("if [ -x ", f" ]; then {current}; fi"), ("[ ! -x ", f" ] || {current}")):
        if not command.startswith(prefix) or not command.endswith(suffix):
            continue
        guard = command[len(prefix):-len(suffix)]
        try:
            path, = shlex.split(guard)
            if guard.startswith(('"$HOME/', "$HOME/")):
                path = str(Path.home() / path[len("$HOME/"):])
            return os.path.isabs(path) and path.endswith("/khudi") and os.access(path, os.X_OK)
        except (OSError, ValueError):
            return False
    return False


def khudi_hooks(entries: object) -> list[dict]:
    """The hook commands in one event that are Khudi's."""
    found: list[dict] = []
    for entry in entries if isinstance(entries, list) else []:
        if isinstance(entry, dict):
            inner = entry.get("hooks") if isinstance(entry.get("hooks"), list) else []
            found += [c for c in (entry, *inner) if isinstance(c, dict) and _HOOK_RE.search(str(c.get("command", "")))]
    return found


def install_claude_hook(settings_path: Path, khudi_bin: Path | str) -> bool:
    """Idempotently wire SessionStart and UserPromptSubmit -> `<khudi> hook` in Claude Code settings.json."""
    return _install_hooks(settings_path, khudi_bin)


def install_codex_hook(root: Path, khudi_bin: str, record: dict[str, dict[str, str]] | None = None) -> bool:
    """Keep the rule and MCP usable even if Codex hooks are unavailable or managed elsewhere."""
    path = root / "hooks.json"
    if root.is_symlink() or published(path) or Path(os.environ.get("CODEX_HOME") or root) != root:
        return False
    config = root / "config.toml"
    try:
        settings = _parse_simple_toml(config.read_text(encoding="utf-8")) if config.exists() else {}
        disabled = any(settings.get("features", {}).get(key) is False for key in ("hooks", "codex_hooks"))
        if disabled or set(settings.get("hooks", {})) - {"state"}:
            return False  # never mix inline hooks with a second set in JSON
        owned = dict(record.get(str(path), {})) if record is not None else {}
        if not _install_hooks(path, khudi_bin, codex_owned=owned):
            return False
        if record is not None:
            record[str(path)] = owned
        return True
    except (OSError, ValueError, TypeError, AttributeError):
        return False


def _install_hooks(settings_path: Path, khudi_bin: Path | str, *, codex_owned: dict[str, str] | None = None) -> bool:
    data: dict = {}
    if settings_path.exists():
        try:
            data = json.loads(settings_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return False
        if not isinstance(data, dict):
            return False

    hooks = data.setdefault("hooks", {})
    if not isinstance(hooks, dict):
        return False
    command = f"{khudi_bin} hook"
    if codex_owned is not None:
        command += " --offline"
        if khudi_home() != Path.home() / ".khudi":
            command = f"env KHUDI_HOME={shlex.quote(str(khudi_home().absolute()))} {command}"
    changed = False
    for event in HOOK_EVENTS:
        entries = hooks.setdefault(event, [])
        if not isinstance(entries, list):
            return False
        mine = khudi_hooks(entries)
        if not mine:
            group = {"hooks": [{"type": "command", "command": command}]}
            if codex_owned is None:
                group["matcher"] = ""
            else:
                codex_owned[event] = command
            entries.append(group)
            changed = True
        elif codex_owned is not None:
            # A manually installed command may intentionally pin a different home or executable.
            if len(mine) != 1 or mine[0]["command"] != codex_owned.get(event):
                codex_owned.pop(event, None)
            elif mine[0]["command"] != command:
                mine[0]["command"] = codex_owned[event] = command
                changed = True
            continue
        for cmd in mine:  # an update may have moved the program. What the user added around it stays
            old = str(cmd["command"])
            if old == command:
                continue
            invocation = _claude_invocation(old)
            if not invocation:
                continue
            new = old[:invocation.start()] + command + old[invocation.end():]
            if old != new:
                cmd["command"] = new
                changed = True
        if len(mine) > 1:
            # Older sync missed `hook; fi` and appended a whole group. Only remove that exact shape.
            default = {"matcher": "", "hooks": [{"type": "command", "command": command}]}
            covered = any(
                cmd.get("type") == "command" and set(cmd) <= {"type", "command", "timeout"}
                and {"matcher": "", "hooks": [cmd]} in entries
                and _guarded_default(str(cmd["command"]), command) for cmd in mine
            )
            while entries.count(default) > (0 if covered else 1):
                entries.remove(default)
                changed = True
    if changed:
        _put(settings_path, json.dumps(data, indent=2) + "\n")
    return True


_BLOCK_START = "<!-- khudi:start (managed by `khudi sync`; edit outside this block) -->"
_BLOCK_END = "<!-- khudi:end -->"


def write_rule(rule_file: Path, text: str, *, t3: bool = False) -> bool:
    """Replace only Khudi's marked block in shared files. One writer at a time."""
    khudi_home().mkdir(parents=True, exist_ok=True)
    with open(khudi_home() / "rules.lock", "a", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _write_rule(rule_file, text, t3=t3)


def _put(rule_file: Path, text: str) -> None:
    """Replace the file in one step, so that nobody ever reads half of it. A new one is for the user's eyes only."""
    atomic_write(rule_file.resolve(), text)


def _write_rule(rule_file: Path, text: str, *, t3: bool = False) -> bool:
    if not t3 and rule_file.name != "AGENTS.md":
        _put(rule_file, text)
        return True
    if rule_file.is_symlink():  # managed elsewhere (Nix, dotfiles): leave it to its owner
        return False
    old = rule_file.read_bytes().decode("utf-8") if rule_file.is_file() else ""
    block = f"{_BLOCK_START}\n{text.strip()}\n{_BLOCK_END}"
    marks = (old.count(_BLOCK_START), old.count(_BLOCK_END))
    if marks not in ((0, 0), (1, 1)) or (marks == (1, 1) and old.index(_BLOCK_END) < old.index(_BLOCK_START)):
        return False  # the markers were edited, so there is no telling whose text is whose
    if marks == (1, 1):
        head, rest = old.split(_BLOCK_START, 1)
        new = head + block + rest.split(_BLOCK_END, 1)[1]
    elif t3 and old:
        # Before 0.12.2 T3 had an unmarked rule with an optional copy of personal memory.
        # Replace only the exact generated text, leaving any surrounding notes intact.
        launcher = re.search(r"(?m)^8\. \*\*Khudi help\.\*\* Run `([^`\n]+) help`", old)
        if not launcher or _read_record().get(_RULES, {}).get(str(rule_file)) != "t3":
            return False
        memory = old.partition("\n<khudi-context>\n")[2].partition("\n</khudi-context>")[0]
        previous = render_always_on_rule(launcher[1], memory=memory)
        if old.count(previous) != 1:
            return False
        new = old.replace(previous, block + "\n")
    else:
        sep = "" if not old or old.endswith("\n\n") else "\n" if old.endswith("\n") else "\n\n"
        new = f"{old}{sep}{block}\n"
    _put(rule_file, new)
    return True


def mcp_status(spec: HarnessSpec) -> str:
    """Check the local launch settings without running a server or changing a user's own setup."""
    try:
        config = _parse_simple_toml((_resolve_root(spec) / "config.toml").read_text(encoding="utf-8"))
        server = config["mcp_servers"]["khudi"]
    except (FileNotFoundError, KeyError):
        return "missing"
    except (OSError, ValueError, TypeError):
        return "unverified"
    if not isinstance(server, dict):
        return "unverified"
    if server.get("enabled") is False:
        return "disabled"
    command, args = server.get("command"), server.get("args")
    if not isinstance(command, str) or not isinstance(args, list) or not args:
        return "unverified"
    name = Path(command).name
    direct = name == "khudi" and args[0] == "mcp"
    uvx = name == "uvx" and str(args[0]).split("@")[0] == "khudi" and args[1:2] == ["mcp"]
    module = name.startswith("python") and args[:3] == ["-m", "khudilib", "mcp"]
    if not (direct or uvx or module):
        return "unverified"
    return "configured" if shutil.which(command) else "missing"


def khudi_command() -> str:
    """How an AI app should start this same Khudi: by full path, because apps often do not share the terminal's PATH."""
    repo_bin = (REPO_ROOT / "khudi").resolve()
    if repo_bin.is_file():
        return shlex.quote(str(repo_bin))
    for cand in (sys.argv[0], shutil.which("khudi") or ""):
        path = Path(cand).absolute() if cand else Path()
        if path.name == "khudi" and path.is_file() and "archive-v0" not in path.parts and "environments-v2" not in path.parts:
            return shlex.quote(str(path))
    if "archive-v0" in Path(sys.executable).parts or "environments-v2" in Path(sys.executable).parts:
        return f"uvx khudi@{__version__}"  # running from uv's cache, which is cleaned up: name the exact version instead
    return f"{shlex.quote(sys.executable)} -m khudilib"


MARKER = ".khudi"  # sits in each skill folder Khudi copies, so it only ever replaces its own


def _record_path() -> Path:
    return khudi_home() / "installed.json"


def _read_record() -> dict[str, dict[str, str]]:
    """{skills folder: {skill: link target}} for links Khudi made, since a link cannot carry a marker file."""
    try:
        data = json.loads(_record_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _is_ours(dst: Path, links: dict[str, str], legacy: bool) -> bool:
    """True for a skill Khudi installed: its links, its marked copies, and names shipped before 0.7."""
    if dst.is_symlink():
        if links.get(dst.name) == os.readlink(dst):
            return True
        if not legacy:
            return False
        target = Path(os.path.realpath(dst))
        roots = (REPO_ROOT, data_root(), khudi_home())
        return any(target.is_relative_to(r.resolve()) for r in roots) or dst.name in _SHIPPED
    return (dst / MARKER).is_file() or (legacy and dst.name in _SHIPPED)


_SHIPPED = {f"khudi-{n}" for n in SHIPPED_BEFORE_07}


def _same_skill(dst: Path, src: Path) -> bool:
    """True when an unmarked folder holds exactly what Khudi is about to install, so replacing it loses nothing."""
    if dst.is_symlink() or not dst.is_dir():
        return False
    return _contents(dst) == _contents(src)


def _contents(folder: Path) -> dict[str, bytes]:
    out: dict[str, bytes] = {}
    for where, dirs, files in os.walk(folder):  # does not follow links
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        out.update({os.path.relpath(os.path.join(where, f), folder): Path(where, f).read_bytes() for f in files})
    return out


def _skip_in_copy(folder: str, names: list[str]) -> set[str]:
    """Leave out caches, and links that lead back to a parent folder, which would copy forever."""
    here = Path(os.path.realpath(folder))
    loops = {n for n in names if (here / n).is_symlink() and here.is_relative_to(os.path.realpath(here / n))}
    return loops | ({"__pycache__", ".git", MARKER} & set(names))


def adopt_old_copies(names: set[str], backup: Path) -> None:
    """Mark the unmarked `khudi-<name>` copies an earlier version made, so `khudi sync` can keep them up to date."""
    for spec in HARNESSES:
        if spec.id == "deepseek":  # no unmarked installs here before 0.7
            continue
        found, skills_dir, _ = resolve_harness_paths(spec)
        for name in sorted(names) if found else ():
            dst = skills_dir / f"khudi-{name}"
            if dst.is_dir() and not dst.is_symlink() and not (dst / MARKER).exists():
                kept = backup / "skills" / spec.id / dst.name
                if not kept.exists():
                    shutil.copytree(dst, kept, ignore=_skip_in_copy)
                (dst / MARKER).write_text("Installed by `khudi sync`, which replaces this folder.\n", encoding="utf-8")


def _drop(dst: Path, sources: list[Path]) -> None:
    """Remove a skill Khudi installed. Never an original: a source may live inside the very folder being synced."""
    real = Path(os.path.realpath(dst))
    if not dst.is_symlink() and any(s.is_relative_to(real) or real.is_relative_to(s) for s in sources):
        return
    if dst.is_symlink():
        dst.unlink()
    else:
        shutil.rmtree(dst)


def _sync_one(
    spec: HarnessSpec,
    info: dict,
    skills_dir: Path,
    rule_file: Path,
    skills: list[tuple[str, Path]],
    record: dict[str, dict[str, str]],
    *,
    copy: bool,
    install_hooks: bool,
    khudi_bin: str,
    brain_dir: Path | None = None,
) -> None:
    """Bring one AI app up to date."""
    skills_dir.mkdir(parents=True, exist_ok=True)
    links = record.get(str(skills_dir)) or {}
    legacy = spec.id not in ("deepseek", "t3")
    originals = [Path(os.path.realpath(src)) for _, src in skills]
    sources = {f"khudi-{src.name}": src for _, src in skills}  # before 0.7, community skills had this prefix too
    active = {name for name, _ in skills}
    for old in sorted(skills_dir.iterdir()):
        if old.name in active or not (old.is_symlink() or old.is_dir()):
            continue
        if _is_ours(old, links, legacy) or (legacy and old.name in sources and _same_skill(old, sources[old.name])):
            _drop(old, originals)
    for name, src in skills:
        dst = skills_dir / name
        if not dst.is_symlink() and dst.exists() and dst.samefile(src):
            info["synced"] += 1  # this app already reads the original itself
            continue
        if dst.is_symlink() or dst.exists():
            if not (_is_ours(dst, links, legacy) or (legacy and _same_skill(dst, src))):
                info["kept"].append(name)  # the user's own skill of that name stays
                continue
            if not copy and dst.is_symlink() and dst.resolve() == src.resolve():
                info["synced"] += 1
                continue
            _drop(dst, originals)
            if dst.exists():
                info["kept"].append(name)
                continue
        try:
            if copy:
                raise OSError
            os.symlink(src, dst, target_is_directory=True)
        except OSError:
            shutil.copytree(src, dst, ignore=_skip_in_copy)
            (dst / MARKER).write_text("Installed by `khudi sync`, which replaces this folder.\n", encoding="utf-8")
        info["synced"] += 1
    record[str(skills_dir)] = {n: os.readlink(skills_dir / n) for n, _ in skills if n not in info["kept"] and (skills_dir / n).is_symlink()}

    if install_hooks:
        if write_rule(rule_file, _rule_text(spec, rule_file, brain_dir, khudi_bin=khudi_bin), t3=spec.id == "t3"):
            info["rule_path"] = str(rule_file)
            record.setdefault(_RULES, {})[str(rule_file)] = spec.id
        else:
            info["rule_note"] = f"left {rule_file} alone: it is managed elsewhere, or its khudi:start and khudi:end lines were changed"
        if spec.mcp_add:
            info["saves"] = mcp_status(spec) == "configured"
        if spec.id == "codex":
            (_resolve_root(spec) / "rules" / "khudi.md").unlink(missing_ok=True)
            info["hook_installed"] = install_codex_hook(rule_file.parent, khudi_bin, record)
            note = ("Review new or changed Khudi hooks in Codex with `/hooks`."
                    if info["hook_installed"] else "Left Codex hooks alone. Check `/hooks` for automatic recall.")
            info["rule_note"] = " ".join(filter(None, (info.get("rule_note"), note)))
        if spec.hook:
            info["hook_installed"] = install_claude_hook(_resolve_root(spec) / "settings.json", khudi_bin)


def sync_skills_to_harnesses(
    brain_dir: Path | None = None,
    *,
    force_all: bool = False,
    install_hooks: bool = True,
    disabled_skills: set[str] | list[str] | tuple[str, ...] = (),
) -> dict[str, dict]:
    """Install the active skills, rule, and hooks into each detected AI app, and clear Khudi's stale ones."""
    skills = collect_skills(brain_dir, disabled_skills)
    copy = data_root() != REPO_ROOT
    khudi_bin = khudi_command()
    report: dict[str, dict] = {}
    record = _read_record()
    for spec in HARNESSES:
        detected, skills_dir, rule_file = resolve_harness_paths(spec)
        info = {"label": spec.label, "detected": detected or force_all, "synced": 0, "path": str(skills_dir), "rule_path": "", "hook_installed": False, "kept": []}
        report[spec.id] = info
        if not _safe_home(spec, skills_dir.parent):  # even with --all-harnesses
            variable = "T3CODE_HOME" if spec.id == "t3" else "DSH_HOME"
            info.update(detected=True, rule_note=f"Skipped {spec.label}. Use an absolute {variable} without linked folders.")
            continue
        if not info["detected"]:
            continue
        try:
            # Codex follows links into plugin repositories and prefixes the skill
            # with the plugin name. Copies keep shortcuts identical to a wheel install.
            _sync_one(spec, info, skills_dir, rule_file, skills, record, copy=copy or spec.id == "codex", install_hooks=install_hooks, khudi_bin=khudi_bin, brain_dir=brain_dir)
            if spec.id == "antigravity":
                # The CLI reads config/skills. Keep the IDE's directory in sync too.
                cli_dir = rule_file.parent.parent / "skills"
                _sync_one(spec, dict(info, synced=0), cli_dir, rule_file, skills, record,
                          copy=True, install_hooks=False, khudi_bin=khudi_bin, brain_dir=brain_dir)
        except (OSError, ValueError) as exc:  # one app's folder may be read-only, for example when Nix manages it
            info["rule_note"] = f"could not finish here, and the other apps are not affected: {exc}"
    if any(record.values()) or _record_path().is_file():
        _record_path().parent.mkdir(parents=True, exist_ok=True)
        _record_path().write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    return report
