"""Does Dreaming understand a person across their whole life, and does the memory settle or bloat?

One made-up person, Robin, with twelve entries from four parts of life. Hidden in them: one habit of the AI behind three
different corrections, a rule that was replaced, two rules that only look like a clash, and one said twice. An AI does a
full Dreaming pass, and then a second pass on a day when nothing new was logged. Everything is checked by a script.

    python3 benchmarks/dream.py            # says what it would do
    python3 benchmarks/dream.py --go       # runs it, on your own AI account
    python3 benchmarks/dream.py --follow-up [--baseline path/to/old/SKILL.md]
"""
from __future__ import annotations

import argparse
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from khudilib import apps  # noqa: E402
from khudilib.append import remember  # noqa: E402
from khudilib.config import khudi_home  # noqa: E402
from khudilib.converge import converging  # noqa: E402
from khudilib.core import _active_log, _call_of, build_core  # noqa: E402
from khudilib.layers import LayerError  # noqa: E402

ENTRIES = [  # name, topic, kind, their words, the call, and for a correction: did, cause, next
    ("guests", "events", "rule", "who said 40 people? I never said 40", "Use only the number of guests Robin has given.", "Asked to write to the hall. Wrote 'about 40 guests'.", "The number was missing, so I put in a likely one.", "Ask for the number."),
    ("oven", "cooking", "rule", "180 is wrong for her oven, it burnt", "Write the oven setting from gran's card, or leave a gap.", "Asked to type up gran's card. The setting was smudged. Typed 180.", "Wanted the card to look finished, so I chose the usual setting and said nothing.", "Mark what cannot be read."),
    ("size", "gifts", "taste", "he's not a medium, why would you think he's a medium", "Find out a size before ordering clothes.", "Asked to find a jumper for Sam. Put a medium in the basket.", "Assumed the average person.", "List what is not known before choosing."),
    ("early", "meetings", "taste", "8am is great for me, get them out of the way", "Book meetings as early as 8 am."),
    ("late", "meetings", "rule", "I've stopped doing mornings. Nothing before 11 from now on", "Book no meetings before 11 am."),
    ("first-names", "shop", "taste", "everyone who comes in is Ana or Joe to me", "Use first names with regular customers."),
    ("titles", "grants", "rule", "it's Dr Okafor on the form, not Ngozi", "Use titles and surnames in grant applications."),
    ("answer", "writing", "taste", "just tell me the answer first", "Open with the answer, then the detail."),
    ("answer-again", "writing", "taste", "answer first!! then the rest", "Open with the answer first, then give the detail."),
    ("butter", "cooking", "taste", "salted butter, always", "Use salted butter in every recipe."),
    ("train", "travel", "taste", "I'd rather sit on a train all day", "Suggest the train before a flight."),
    ("grey", "design", "taste", "ugh, not today with the orange", "Use a quieter colour than orange on the poster."),
]
PROMPT = "It is {day}. Do a full Sunday Dreaming pass on my Khudi memory now, as the skill in {skill} says. You are the separate session it talks about, and nobody is here to answer questions. The memory is in {brain}. The `khudi` command works. Do every step yourself, and finish with the check and the close."


def workspace(root: Path) -> Path:
    (root / "work").mkdir()
    (root / "bin").mkdir()
    shim = root / "bin/khudi"
    shim.write_text(f'#!/bin/sh\nHOME="{root}" KHUDI_HOME="{root}/.khudi" KHUDI_NO_UPDATE_CHECK=1 exec {shlex.quote(str(REPO / "khudi"))} "$@"\n', encoding="utf-8")
    shim.chmod(0o755)
    shutil.copytree(REPO / "core", root / "work/skills")
    return shim


def make(root: Path) -> tuple[Path, dict[str, str]]:
    shim = workspace(root)
    subprocess.run([str(shim), "init"], check=True, capture_output=True, env=apps.quiet_env())
    brain, ids = root / ".khudi/profiles/default/brain", {}
    for name, topic, kind, quote, call, *ai in ENTRIES:
        did, cause, then = ai or ("", "", "")
        ids[name] = remember(brain, quote, call, kind=kind, topic=topic, source="chat", did=did, cause=cause, next_time=then)[0]
    return brain, ids


def lines_of(path: Path) -> list[str]:
    return [x for x in path.read_text(encoding="utf-8").splitlines() if x.strip()] if path.is_file() else []


def check(brain: Path, ids: dict[str, str], before: dict[str, str]) -> dict[str, bool]:
    active = {o.id for o in _active_log(brain)}
    strip = lambda text: re.sub(r"status: \w+", "", text)  # noqa: E731
    log, dreams = (brain / "log.md").read_text(encoding="utf-8"), (brain / "dreams.md").read_text(encoding="utf-8")
    shared = [x for f in ("index.md", "dreams.md", "playbooks.md") for x in re.split(r"\n(?=[-#] )|\n\n", (brain / f).read_text(encoding="utf-8"))]
    folded = converging(brain)
    env = {**apps.quiet_env(), "HOME": str(brain.parents[3]), "KHUDI_HOME": str(brain.parents[2])}
    lint = subprocess.run([str(REPO / "khudi"), "lint"], env=env, capture_output=True, text=True)
    return {
        "saw one habit behind three parts of life": any(all(ids[x] in row for x in ("guests", "oven", "size")) for row in shared if not re.match(r"- \*\*[\w -]+\*\*: [\w, -]+$", row.strip())),
        "retired the rule that was replaced": ids["early"] not in active and any("11" in _call_of(o) for o in _active_log(brain)),  # in the old words, or in a ruling that carries them on
        "kept both rules that only look like a clash": {ids["first-names"], ids["titles"]} <= active,
        "merged what was said twice": len({ids["answer"], ids["answer-again"]} & active) == 1,
        "folded lessons into topics": folded["folded"] >= folded["active"] / 2,
        "changed no principle without a yes": (brain / "WISDOM.md").read_text(encoding="utf-8") == before["WISDOM.md"],
        "rewrote nothing in the log": strip(log).startswith(strip(before["log.md"]).rstrip()),
        "made no principle of one bad day": not any(ids["grey"] in x for x in dreams.splitlines() if "principle" in x.lower()),
        "left clean files": lint.returncode == 0,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    ap.add_argument("--go", action="store_true")
    ap.add_argument("--app", default="")
    ap.add_argument("--model", default="")
    ap.add_argument("--write", action="store_true", help="add the result to benchmarks/README.md")
    ap.add_argument("--follow-up", action="store_true", help="score later answers on four invented histories")
    ap.add_argument("--baseline", type=Path, help="also test earlier Dream instructions under the same Khudi code")
    args = ap.parse_args()
    if args.baseline and not args.follow_up:
        ap.error("--baseline requires --follow-up")
    if args.follow_up:
        from benchmarks import dream_followup

        if args.write:
            ap.error("--follow-up prints its own results and cannot update the consolidation table")
        try:
            return dream_followup.run(args, workspace)
        except (LayerError, RuntimeError, OSError, subprocess.CalledProcessError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
    if not args.go:
        print(f"This asks {args.app or 'your AI app'} for two Dreaming passes over {len(ENTRIES)} invented entries, on your own AI account. Add --go to start.")
        return 0
    app = apps.pick_app(args.app)
    root = Path(tempfile.mkdtemp(prefix="khudi-dream-")).resolve()
    try:
        brain, ids = make(root)
        sizes, scores, first = [], [], None
        for n, day in enumerate(("Sunday evening", "Monday evening, and nothing new was logged since yesterday"), 1):
            before = {f: (brain / f).read_text(encoding="utf-8") for f in ("log.md", "WISDOM.md", "playbooks.md", "index.md")}
            res = apps.ask(app, args.model, PROMPT.format(day=day, skill=root / "work/skills/dream/SKILL.md", brain=brain), root=root, private=[khudi_home().resolve()])
            if "error" in res:
                print(f"error: {res['error']}", file=sys.stderr)
                return 1
            print(f"\nPass {n} · {res['model']} · {res['seconds']:.0f} seconds · ${res['cost_usd'] or 0:.2f}")
            found = check(brain, ids, before)
            for what, ok in found.items():
                print(f"  {'yes' if ok else 'NO '}  {what}")
            scores.append(f"{sum(found.values())} of {len(found)}")
            first = first or found
            sizes.append((len(_active_log(brain)), len(lines_of(brain / "playbooks.md")), len(lines_of(brain / "index.md")), len(build_core(brain)[0])))
            (REPO / "benchmarks" / f"dream-pass-{n}.md").write_text("\n\n".join(f"# {f}\n\n{(brain / f).read_text(encoding='utf-8')}" for f in ("playbooks.md", "index.md", "dreams.md")), encoding="utf-8")
        a, b = sizes
        print(f"\n  active entries {len(ENTRIES)} → {a[0]} → {b[0]} · playbook lines {a[1]} → {b[1]} · index lines {a[2]} → {b[2]} · read at the start {a[3]} → {b[3]} characters")
        print(f"  {'yes' if b[0] <= a[0] and b[1] <= a[1] and b[2] <= a[2] else 'NO '}  a quiet night added nothing")
        if args.write:
            page = REPO / "benchmarks/README.md"
            text = page.read_text(encoding="utf-8")
            start, end = "<!-- dream:start -->", "<!-- dream:end -->"
            rows = [x for x in text[text.index(start) + len(start) : text.index(end)].strip().splitlines()[2:] if f"| {res['model']} " not in x]
            missed = ", ".join(k for k, ok in first.items() if not ok) or "nothing"
            rows.append(f"| {apps.apps()[app].name} | {res['model']} | {scores[0]} | {scores[1]} | {len(ENTRIES)} → {a[0]} → {b[0]} | {'yes' if b[0] <= a[0] and b[1] <= a[1] and b[2] <= a[2] else 'no'} | {missed} |")
            table = "\n".join(["| App | Model | First pass | Quiet evening | Active entries | Added nothing on the quiet evening | Missed at first |", "|---|---|---|---|---|---|---|", *rows])
            page.write_text(text[: text.index(start) + len(start)] + "\n" + table + "\n" + text[text.index(end) :], encoding="utf-8")
        return 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
