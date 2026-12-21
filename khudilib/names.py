"""What ships with Khudi, and what each skill was called before 0.7. The only place old names are kept."""
from __future__ import annotations

from .config import data_root

CORE_SKILLS = ("khudi", "mcp-profile", "setup", "recall", "remember", "dream", "distil", "improve", "make-layer", "migrate")

# Keep the menu order stable. Skill names come from the same layout authors use.
BUNDLED_LAYERS = {
    name: tuple(sorted(p.parent.name for p in (data_root() / "layers" / name / "skills").glob("*/SKILL.md")))
    for name in ("people", "day", "writing", "research", "craft", "upkeep")
}

RENAMED_SKILLS: dict[str, str] = {
    "onboarding": "setup",
    "starter-wisdoms": "setup",
    "smart-recall": "recall",
    "two-voice-wisdoms": "remember",
    "dreaming-autonomous": "dream",
    "wisdom-distillation": "distil",
    "layer-authoring": "make-layer",
    "migrate-my-skills": "migrate",
    "codex": "people",
    "social-capital-loop": "social-loop",
    "inbox-triage": "inbox",
    "morning-brief": "brief",
    "calendar-and-loops": "calendar",
    "clear-writing": "write",
    "outbox-and-gates": "outbox",
    "consensus-research": "research",
    "verify-first": "verify",
    "make-the-tool": "make-tool",
    "cli-and-tool-testing": "test-tool",
    "hub-dataviz": "dataviz",
    "bench-collaboration": "delegate",
    "negative-space-and-retro": "retro",
    "own-your-tech": "upkeep",
    "weekly-maintenance": "upkeep",
    # These three shipped in 0.6.0 and were split up before 0.7.
    "dreaming": "dream",
    "pack-authoring": "make-layer",
    "calm-attention": "brief",
}

# Skills made from two old ones. The user's own version of one old half must not replace the whole, and switching one off
# must not switch off both.
MERGED_SKILLS: dict[str, frozenset[str]] = {
    "setup": frozenset({"starter-wisdoms", "onboarding"}),
    "upkeep": frozenset({"own-your-tech", "weekly-maintenance"}),
}

# Exactly what 0.6.0 and earlier put into AI apps, without any marker of their own.
SHIPPED_BEFORE_07 = (
    "bench-collaboration", "calm-attention", "clear-writing", "codex", "consensus-research", "dreaming", "hub-dataviz",
    "make-the-tool", "onboarding", "own-your-tech", "pack-authoring", "smart-recall", "starter-wisdoms", "two-voice-wisdoms",
    "verify-first",
)


def new_skill_name(name: str) -> str:
    """Map a pre-0.7 skill name to today's, leaving current and custom names alone."""
    bare = name.removeprefix("khudi-")
    return RENAMED_SKILLS.get(bare, bare)
