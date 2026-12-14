"""Harness detection, skill projection, always-on rules, and hook wiring across 8 AI harnesses."""
from __future__ import annotations

import json
import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from .config import REPO_ROOT, data_root


@dataclass(frozen=True)
class HarnessSpec:
    id: str
    label: str
    detect_paths: tuple[str, ...]
    skills_dir: str
    rule_path: str
    cursor_frontmatter: bool = False


HARNESSES: tuple[HarnessSpec, ...] = (
    HarnessSpec("claude", "Claude Code", ("~/.claude",), "~/.claude/skills", "~/.claude/rules/khudi.md"),
    HarnessSpec("cursor", "Cursor", ("~/.cursor",), "~/.cursor/skills", "~/.cursor/rules/khudi.mdc", True),
    HarnessSpec(
        "antigravity",
        "Antigravity",
        ("~/.gemini/antigravity", "~/.gemini/config"),
        "~/.gemini/antigravity/skills",
        "~/.gemini/config/rules/khudi.md",
    ),
    HarnessSpec("codex", "Codex", ("~/.codex", "~/.agents"), "~/.codex/skills", "~/.codex/AGENTS.md"),
    HarnessSpec("t3", "T3 Code", ("~/.t3", "~/.t3code", "~/.config/t3code"), "{root}/skills", "{root}/rules/khudi.md"),
    HarnessSpec("hermes", "Hermes", ("~/.hermes", "~/.config/hermes"), "{root}/skills", "{root}/rules/khudi.md"),
    HarnessSpec("openclaw", "OpenClaw", ("~/.openclaw", "~/.config/openclaw"), "{root}/skills", "{root}/rules/khudi.md"),
    HarnessSpec("rakazo", "Rakazo", ("~/.rakazo", "~/.config/rakazo"), "{root}/skills", "{root}/rules/khudi.md"),
)


def _resolve_root(spec: HarnessSpec) -> Path:
    for cand in spec.detect_paths:
        p = Path(cand).expanduser()
        if p.exists():
            return p
    return Path(spec.detect_paths[0]).expanduser()


def resolve_harness_paths(spec: HarnessSpec) -> tuple[bool, Path, Path]:
    """Return (detected, skills_dir, rule_file) for a harness spec."""
    detected = any(Path(p).expanduser().exists() for p in spec.detect_paths)
    root = str(_resolve_root(spec))
    skills_dir = Path(spec.skills_dir.replace("{root}", root)).expanduser()
    rule_file = Path(spec.rule_path.replace("{root}", root)).expanduser()
    return detected, skills_dir, rule_file


def detect_harnesses() -> list[tuple[HarnessSpec, bool, Path]]:
    """Return [(spec, detected, resolved_skills_dir)] for known harnesses."""
    out: list[tuple[HarnessSpec, bool, Path]] = []
    for spec in HARNESSES:
        found, sdir, _ = resolve_harness_paths(spec)
        out.append((spec, found, sdir))
    return out


def collect_skill_folders(
    packs: list[str] | None = None,
    *,
    disabled_skills: set[str] | list[str] | tuple[str, ...] | None = None,
    layer_skill_dirs: list[Path | str] | tuple[Path | str, ...] | None = None,
    extra_skill_dirs: list[Path | str] | tuple[Path | str, ...] | None = None,
) -> list[tuple[str, Path]]:
    """Return [(projected_skill_name, source_dir)] with Shared < community layers < Private brain/skills/."""
    selected = packs or ["agent", "packs"]
    disabled = {d.removeprefix("khudi-") for d in (disabled_skills or ())}
    root_base = data_root()
    resolved: dict[str, Path] = {}
    for pack in selected:
        p = Path(pack).expanduser()
        root = p.resolve() if (p.is_absolute() and p.is_dir()) else (root_base / pack)
        if not root.is_dir():
            continue
        for skill_md in sorted(root.glob("*/SKILL.md")):
            resolved[skill_md.parent.name] = skill_md.parent.resolve()

    # Community layers override Shared if matching, while still yielding to Private brain/skills/.
    for ldir in layer_skill_dirs or ():
        lroot = Path(ldir).expanduser()
        if not lroot.is_dir():
            continue
        for skill_md in sorted(lroot.glob("*/SKILL.md")):
            resolved[skill_md.parent.name] = skill_md.parent.resolve()

    # Private user overrides / custom skills in brain/skills/ always win by name.
    for extra in extra_skill_dirs or ():
        eroot = Path(extra).expanduser()
        if not eroot.is_dir():
            continue
        for skill_md in sorted(eroot.glob("*/SKILL.md")):
            resolved[skill_md.parent.name] = skill_md.parent.resolve()

    return [
        (f"khudi-{name}", sdir)
        for name, sdir in sorted(resolved.items())
        if name not in disabled
    ]


def render_always_on_rule(khudi_bin: Path | str, *, cursor_frontmatter: bool = False) -> str:
    """Render concise always-on alignment rule referencing the local khudi binary."""
    header = (
        "---\n"
        "description: Khudi always-on alignment — hydrate active rules/wisdoms before acting and surface Dreaming/Backup/Update nudges.\n"
        "alwaysApply: true\n"
        "---\n\n"
        if cursor_frontmatter
        else ""
    )
    return (
        header
        + "# Khudi Alignment Rule\n\n"
        + f"1. **Start with the user's memory:** if no hook has given you a `<khudi-context>` block this session, run `{khudi_bin} hydrate \"<topic>\"` (or MCP `khudi_hydrate`) before planning, drafting, or recommending. It prints Core Principles, standing rules, and matching memory. Run it again when the topic changes. If `[khudi] First-time setup` or `[khudi] Day-0 onboarding ready` appears, offer the short setup chat (`khudi-onboarding`) once the user's current request is done.\n"
        + f"   **Log corrections as they happen:** when the user corrects you or states a lasting preference, record it with `{khudi_bin} append`, quoting their exact words and labelling your own reading.\n"
        + "2. **Respect active rules:** never break an active `meta: rule` entry without explicit user instruction in the current turn, and cite `YYYY-MM-DD-slug` IDs you lean on.\n"
        + "3. **Dreaming is autonomous and separate:** if `[khudi] Dreaming due` appears, never run Dreaming inline during live work; run a separate self-reflective Dreaming pass (`khudi-dreaming-autonomous` — nightly ~18:10 local, Sunday full pass, and same-day correction pass) tracking per-profile state via `khudi dream --status | --mark-done | --handback <reason>` (never advance cutoffs on failed runs).\n"
        + f"4. **Update & Backup hints:** if `[khudi] Update available` appears, tell the user what changed and ask before updating; if `[khudi] Backup reminder` appears, gently remind them every 7 days that sync is not backup and verify an encrypted `rclone` or `tar` snapshot + tested restore of `~/.khudi/` (plus `khudi codex snapshot`).\n"
        + "5. **Sovereign ownership:** Khudi belongs to the user, not the reverse. Shared starter wisdoms and built-in skills are a launchpad — gladly celebrate and help whenever the user bends defaults, puts Private custom skills or overrides in `~/.khudi/profiles/<name>/brain/skills/<name>/SKILL.md` (which survive `khudi update`), or supersedes starter rules.\n"
        + "6. **Use the core capabilities proactively:** reach for **Social Codex** (`khudi codex person-add|room-add|touch|proof-add|intro|brief|gaps|snapshot` with mandatory `--source`, candidate-vs-confirmed stages, and fail-closed salted DNC) whenever real relationships, organisations, events, or warm intros come up; use **Layer & Tool Generation** (`khudi-layer-authoring` / `khudi-make-the-tool`) when a task repeats; use **Consensus Research** (`khudi-consensus-research`) on empirical or scientific claims.\n"
    )


HOOK_EVENTS = ("SessionStart", "UserPromptSubmit")


def _has_khudi_hook(entries: list) -> bool:
    for entry in entries:
        if isinstance(entry, dict):
            for cmd in [entry, *(entry.get("hooks") if isinstance(entry.get("hooks"), list) else [])]:
                if isinstance(cmd, dict) and "khudi hook" in str(cmd.get("command", "")):
                    return True
    return False


def install_claude_hook(settings_path: Path, khudi_bin: Path | str) -> bool:
    """Idempotently wire SessionStart and UserPromptSubmit -> `<khudi> hook` in Claude Code settings.json."""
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
    changed = False
    for event in HOOK_EVENTS:
        entries = hooks.setdefault(event, [])
        if not isinstance(entries, list):
            return False
        if not _has_khudi_hook(entries):
            entries.append({"matcher": "", "hooks": [{"type": "command", "command": f"{khudi_bin} hook"}]})
            changed = True
    if changed:
        settings_path.parent.mkdir(parents=True, exist_ok=True)
        settings_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return True


_BLOCK_START = "<!-- khudi:start (managed by `khudi sync`; edit outside this block) -->"
_BLOCK_END = "<!-- khudi:end -->"


def write_rule(rule_file: Path, text: str) -> bool:
    """Write Khudi's rule. A shared AGENTS.md only has Khudi's own marked block replaced."""
    if rule_file.name != "AGENTS.md":
        rule_file.parent.mkdir(parents=True, exist_ok=True)
        rule_file.write_text(text, encoding="utf-8")
        return True
    if rule_file.is_symlink():  # managed elsewhere (Nix, dotfiles): leave it to its owner
        return False
    old = rule_file.read_text(encoding="utf-8") if rule_file.is_file() else ""
    block = f"{_BLOCK_START}\n{text.strip()}\n{_BLOCK_END}"
    if _BLOCK_START in old and _BLOCK_END in old:
        head, rest = old.split(_BLOCK_START, 1)
        new = head + block + rest.split(_BLOCK_END, 1)[1]
    else:
        new = f"{old.rstrip()}\n\n{block}\n" if old.strip() else f"{block}\n"
    rule_file.parent.mkdir(parents=True, exist_ok=True)
    rule_file.write_text(new, encoding="utf-8")
    return True


def _resolve_command_prefix(prefer_copy: bool) -> str:
    repo_bin = (REPO_ROOT / "khudi").resolve()
    if repo_bin.is_file():
        return str(repo_bin)
    which_bin = shutil.which("khudi") or ""
    if which_bin and "archive-v0" not in which_bin and not which_bin.startswith("/tmp/"):
        return which_bin
    return "uvx khudi" if prefer_copy else "khudi"


def sync_skills_to_harnesses(
    packs: list[str] | None = None,
    *,
    force_all: bool = False,
    install_hooks: bool = True,
    disabled_skills: set[str] | list[str] | tuple[str, ...] | None = None,
    layer_skill_dirs: list[Path | str] | tuple[Path | str, ...] | None = None,
    extra_skill_dirs: list[Path | str] | tuple[Path | str, ...] | None = None,
    remove_skills: set[str] | list[str] | tuple[str, ...] | None = None,
) -> dict[str, dict]:
    """Project skills, always-on rules, and hooks into detected harnesses without touching brain/."""
    disabled = {d.removeprefix("khudi-") for d in (disabled_skills or ())}
    skills = collect_skill_folders(
        packs,
        disabled_skills=disabled,
        layer_skill_dirs=layer_skill_dirs,
        extra_skill_dirs=extra_skill_dirs,
    )
    active_names = {proj for proj, _ in skills}
    stale_names = {f"khudi-{d}" for d in disabled} | {f"khudi-{r.removeprefix('khudi-')}" for r in (remove_skills or ())}
    prefer_copy = data_root() != REPO_ROOT
    khudi_bin = _resolve_command_prefix(prefer_copy)
    report: dict[str, dict] = {}
    for spec in HARNESSES:
        detected, skills_dir, rule_file = resolve_harness_paths(spec)
        if not detected and not force_all:
            report[spec.id] = {
                "label": spec.label,
                "detected": False,
                "synced": 0,
                "path": str(skills_dir),
                "rule_path": str(rule_file),
                "hook_installed": False,
            }
            continue

        skills_dir.mkdir(parents=True, exist_ok=True)
        for stale_name in sorted(stale_names - active_names):
            stale = skills_dir / stale_name
            if stale.is_symlink():
                stale.unlink()
            elif stale.exists():
                shutil.rmtree(stale)
        count = 0
        mode = "symlink"
        for proj_name, src_dir in skills:
            dst = skills_dir / proj_name
            if dst.is_symlink():
                if not prefer_copy and dst.resolve() == src_dir.resolve():
                    count += 1
                    continue
                dst.unlink()
            elif dst.exists():
                shutil.rmtree(dst)
            if prefer_copy:
                shutil.copytree(src_dir, dst)
                mode = "copy"
            else:
                try:
                    os.symlink(src_dir, dst, target_is_directory=True)
                except OSError:
                    shutil.copytree(src_dir, dst)
                    mode = "copy"
            count += 1

        rule_written = False
        hook_ok = False
        if install_hooks:
            rule_written = write_rule(
                rule_file, render_always_on_rule(khudi_bin, cursor_frontmatter=spec.cursor_frontmatter)
            )
            if spec.id == "codex":  # earlier versions wrote a file Codex never reads
                (_resolve_root(spec) / "rules" / "khudi.md").unlink(missing_ok=True)
            if spec.id == "claude":
                hook_ok = install_claude_hook(_resolve_root(spec) / "settings.json", khudi_bin)

        report[spec.id] = {
            "label": spec.label,
            "detected": True,
            "synced": count,
            "mode": mode,
            "path": str(skills_dir),
            "rule_path": str(rule_file) if rule_written else "",
            "hook_installed": hook_ok,
        }
    return report
