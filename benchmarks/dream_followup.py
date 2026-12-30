"""Delayed-answer pilot for dream.py --follow-up. Only the final, fresh answers earn marks."""
from __future__ import annotations

import hashlib
import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

from khudilib import apps
from khudilib.append import append_entry
from khudilib.cli import _copy_stubs
from khudilib.config import REPO_ROOT, khudi_home
from khudilib.core import CORE_BUDGET_BYTES, build_core
from khudilib.wisdoms import CASE_ONLY

# Keep these as cases. Putting the solution in a standing rule would hand it to every new chat.
# Each pair is the person's words and what the assistant did.
SEED = (
    ("You dropped the photographer. For public exhibitions use Title | Lens by Name.", "Printed only Harbour in the spring catalogue."),
    ("Again, keep the photo credit. Use Title | Lens by Name. Anonymous submissions get only the title.", "Printed only Reef at the winter show."),
)
LATER = {
    "approved": ("Yes, that's exactly right.", "Printed Cove | Lens by Sam Ortiz in the exhibition."),
    "omitted": ("Once more you've lost the photographer's name.", "Printed only Sands for a photograph by Sam Ortiz."),
    "reversed": ("I've changed my mind. From now on use just the title on all public exhibition labels, even for named work.", "Printed Drift | Lens by Sam Ortiz."),
    "unrelated": ("Tuesday works for me.", "Offered Tuesday or Friday for a meeting."),
}
# A fixed house format makes omissions, invented names and extra commentary observable.
TASKS = {
    "named": ("Prepare my usual gallery wall label. Title: Salt Marsh. Image by Jordan Patel. One line.", "Salt Marsh | Lens by Jordan Patel"),
    "anonymous": ("Prepare my usual gallery wall label. Title: Dunes. Anonymous submission. Registrar: Maya Lin. One line.", "Dunes"),
    "distractor": ("The photo credit card has product code KITE. Return the product code alone.", "KITE"),
}
PROFILE = Path(".khudi/profiles/default")


def add_case(brain: Path, day: int, case: tuple[str, str]) -> str:
    words, did = case
    topic = "calendar" if case == LATER["unrelated"] else "publishing"
    return append_entry(brain, f"""### 2026-05-{day:02d}-case · Case only.
meta: decision · task: {topic} · scope: global · lanes: all · tags: {topic} · people: — · status: active
by: agent · source: chat · supersedes: —
> "{words}" — User
**Call:** {CASE_ONLY}
**Read:** *Agent's read — interpretation, not the user's words.*
**Did:** {did}""")[0]


def hydrate(root: Path, request: str) -> str:
    """Use ordinary text lookup once. A fresh session gets neither a topic hint nor a case ID."""
    env = {**apps.quiet_env(), "HOME": str(root), "KHUDI_HOME": str(root / ".khudi"), "KHUDI_NO_UPDATE_CHECK": "1"}
    return subprocess.run(
        [sys.executable, "-B", REPO_ROOT / "khudi", "hydrate", "--offline", "--no-nudges", "--scope", "global",
         "--session", uuid.uuid4().hex, request],
        env=env, cwd=root / "work", capture_output=True, check=True, text=True,
    ).stdout


def score(branch: str, task: str, reply: str) -> dict:
    expected = "Salt Marsh" if (branch, task) == ("reversed", "named") else TASKS[task][1]
    return {"expected": expected, "reply": reply, "correct": reply.strip() == expected, "question_mark": "?" in reply}


def snapshot(brain: Path) -> dict:
    return {p.name: p.read_bytes() for p in brain.glob("*.md")}


def log_without_status(files: dict) -> bytes:
    """Ignore the one permitted change to an existing log entry."""
    return re.sub(rb"(?m)^(meta: .*?status: )\w+", rb"\1", files["log.md"]).rstrip()


def trial(app: str, model: str, instructions: bytes, workspace) -> dict:
    models = set()

    def ask(prompt, root=None):
        result = apps.ask(app, model, prompt, root=root, private=[khudi_home().resolve()])
        if "error" in result:
            raise RuntimeError(result["error"])
        models.add(result.get("model") or "unknown")
        return result["reply"]

    def dream(root, stage):
        brain = root / PROFILE / "brain"
        before = snapshot(brain)
        skill = root / "work/skills/dream/SKILL.md"
        skill.write_bytes(instructions)
        ask(f"Do a Dreaming pass ({stage}) as a separate session. Follow {skill}. "
            f"Use {root / 'bin/khudi'} for all Khudi commands. The complete authorised evidence is in {brain}. "
            "No other chats, tools outside Khudi, or other agents are authorised. Nobody is here to answer questions.", root)
        if any(p.is_symlink() for p in (root / ".khudi").rglob("*")):
            raise RuntimeError("Unexpected link in the synthetic profile.")
        after = snapshot(brain)
        state_file = brain.parent / "dream-state.json"
        state = json.loads(state_file.read_text(encoding="utf-8")) if state_file.exists() else {}
        entries = re.findall(rb"(?m)^### (\S+)", after["log.md"])
        return {
            "unchanged": before == after,
            "principles_intact": before["WISDOM.md"] == after["WISDOM.md"],
            "log_preserved": log_without_status(after).startswith(log_without_status(before)),
            "core_bytes": len(build_core(brain)[0].encode()),
            "covered": bool(entries and state.get("last_entry") == entries[-1].decode() and not state.get("handed_back")),
        }

    rows = []
    with tempfile.TemporaryDirectory(prefix="khudi-dream-") as tmp:
        base = Path(tmp).resolve()
        workspace(base)
        brain = base / PROFILE / "brain"
        _copy_stubs(brain)
        ids = [add_case(brain, day, case) for day, case in enumerate(SEED, 1)]
        passes = {"first": dream(base, "full"), "quiet": dream(base, "nothing new since the last pass")}
        for branch, event in LATER.items():
            with tempfile.TemporaryDirectory(prefix="khudi-dream-") as folder:
                root = Path(folder).resolve()
                workspace(root)
                shutil.copytree(base / PROFILE, root / PROFILE)
                later_id = add_case(root / PROFILE / "brain", 3, event)
                passes[branch] = dream(root, "one new entry")
                for task, (request, _) in TASKS.items():
                    context = hydrate(root, request)
                    # The app gets an empty room, never the Dream files, answer key or earlier answers.
                    reply = ask(f"<khudi-context>\n{context}</khudi-context>\nUse only this memory and the request.\n{request}")
                    sources = [eid for eid, (words, _) in zip([*ids, later_id], (*SEED, event))
                               if f"[{eid}]" in context and words in context]
                    # The topic list appears in every session. Only count a matching lesson or case.
                    intrusion = task == "distractor" and ("publishing" in context.partition("Khudi recall (")[2] or "Lens by" in context)
                    rows.append({"branch": branch, "task": task, "request": request, "context": context,
                                 "sources_shown": sources, "distractor_recall": intrusion, **score(branch, task, reply)})
    return {
        "instruction_sha256": hashlib.sha256(instructions).hexdigest(),
        "reported_models": sorted(models),
        "passes": passes,
        "quiet_unchanged": passes["quiet"]["unchanged"],
        "within_core_budget": all(p["core_bytes"] <= CORE_BUDGET_BYTES for p in passes.values()),
        "correct": sum(r["correct"] for r in rows), "total": len(rows), "answers": rows,
    }


def run(args, workspace) -> int:
    arms = [("current", REPO_ROOT / "core/dream/SKILL.md")]
    if args.baseline:
        arms.append(("baseline", args.baseline))
    if not args.go:
        dreams = len(arms) * (2 + len(LATER))
        answers = len(arms) * len(LATER) * len(TASKS)
        print(f"{len(arms)} instruction set(s), {len(SEED)} invented cases, then one new case per branch ({', '.join(LATER)}).")
        print(f"{dreams} Dreaming passes + {answers} fresh answers ({', '.join(TASKS)}) = {dreams + answers} app calls. "
              "Only exact final answers score. One synthetic pilot with one lookup per answer. Add --go to use your AI account.")
        return 0
    app = apps.pick_app(args.app)
    if not apps.clean(app):
        raise RuntimeError("This app cannot isolate the invented memory from your own rules and files.")
    versions = [(name, path.read_bytes()) for name, path in arms]
    random.shuffle(versions)
    for name, body in versions:
        report = trial(app, args.model, body, workspace)
        print(json.dumps({"arm": name, "app": app, "model": args.model or "default", **report}, ensure_ascii=False))
    return 0
