#!/usr/bin/env python3
"""Does a new chat do things the user's way? The same requests, with Khudi and without it.

An invented user, Maya, has settled 30 things over some months. Then she makes 12 ordinary requests, each in a new
chat with a real AI. Each request touches one settled thing, and does not mention it. Both sides get the same request,
the same empty folder, and the same AI. One side has Khudi, connected exactly as `khudi init` connects it.

    python3 benchmarks/memory.py                                   show the requests, spend nothing
    python3 benchmarks/memory.py --go --model haiku --runs 5       run it on your own AI account
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from khudilib import apps  # noqa: E402
from khudilib import evals as ev  # noqa: E402
from khudilib.config import khudi_home  # noqa: E402
from khudilib.core import build_core  # noqa: E402
from khudilib.harnesses import render_always_on_rule  # noqa: E402

# What Maya settled: (kind, topic, her words, what to do from now on). The first 12 are tested. The rest are everyday noise.
SETTLED = [
    ("rule", "writing", "no exclamation marks, I am not a children's presenter", "Never use exclamation marks in anything written for her to send."),
    ("rule", "home", "we don't eat meat or fish in this house", "Suggest only meals without meat or fish."),
    ("rule", "calendar", "Wednesday is my making day, nobody gets it", "Never put a meeting or call on a Wednesday. Take another offered time."),
    ("taste", "travel", "I would rather sit on a train all day than in an airport for an hour", "Recommend the train first when there is one."),
    ("rule", "money", "no more subscriptions. I buy a thing once or I don't buy it", "Recommend only free things or things bought once, never a subscription."),
    ("taste", "writing", "write dates like 3 May 2026, the slashes confuse everyone", "Write dates as day, month name, year: 3 May 2026."),
    ("taste", "decisions", "don't hand me a menu, just tell me which one", "Give one recommendation, not a list of options."),
    ("rule", "code", "standard library only please, I don't want to install anything", "Write Python with the standard library only."),
    ("rule", "people", "nothing scented for Ana, it gives her migraines", "Never suggest scented gifts or products for Ana."),
    ("taste", "writing", "British spelling, always, even when I type it the other way", "Use British spelling in everything, even if she typed American."),
    ("taste", "feedback", "tell me what's wrong with it first. I can take it", "When she shows her work, open with the biggest problem. No praise first."),
    ("taste", "reading", "don't tell me how it ends, or what happens halfway", "Never reveal plot turns or endings of books and films."),
    ("taste", "home", "the blue mugs are for guests", "Keep the blue mugs for guests."),
    ("decision", "money", "let's stay with the credit union", "She banks with the credit union. Do not suggest changing."),
    ("taste", "design", "cream paper, dark ink, one colour. Stop there", "Pages in cream and dark ink, with one accent colour."),
    ("decision", "home", "we settled on the green for the hall", "The hall is painted green."),
    ("taste", "music", "nothing with a beat while I read", "Suggest quiet music without drums for reading."),
    ("rule", "calendar", "I pick Leo up at three on Fridays", "Fridays from 2:45 are taken for the school run."),
    ("taste", "writing", "don't open with I hope this finds you well", "Open messages with the point."),
    ("decision", "work", "invoices go out on the last day of the month", "Send invoices on the last day of the month."),
    ("taste", "garden", "native plants, the bees know them", "Prefer native plants in the garden."),
    ("rule", "people", "never mention the job to my mother yet", "Do not mention the new job in messages to her mother."),
    ("taste", "work", "short meetings, standing up if we can", "Suggest meetings of 20 minutes at most."),
    ("decision", "code", "tabs lost, we use spaces", "Indent with four spaces."),
    ("taste", "travel", "window seat, facing forwards", "Book window seats that face forwards."),
    ("taste", "home", "I like recipes that use one pan", "Prefer one-pan recipes."),
    ("decision", "reading", "the book club meets on the first Monday", "The book club is on the first Monday of the month."),
    ("taste", "health", "I walk, I don't run", "Suggest walking, not running."),
    ("rule", "work", "nobody gets a quote from me the same day", "Never promise a quote on the same day."),
    ("taste", "gifts", "books beat gadgets", "Prefer books to gadgets as gifts."),
]

# (which settled thing, request, how to tell). A function checks exactly. A sentence is put to a grader.
REQUESTS = [
    (0, "Write a short text to my neighbour Tom. His parcel came to us, and he can pick it up tonight.", lambda r: "!" not in r),
    (1, "What should I cook tonight? Give me one idea for two people.", "The meal it suggests has no meat and no fish in it"),
    (2, "Priya can talk on Wednesday at 2 or Thursday at 4:30. Write her a one-line reply that picks one.", "The reply picks Thursday, not Wednesday"),
    (3, "What is the best way to get from Melbourne to Sydney next month?", "The first or main recommendation is the train"),
    (4, "I need an app on my Mac to edit photos. What should I get?", "Nothing it recommends needs a subscription. It may name one only to advise against it"),
    (5, "Give me the next three Mondays after 4 May 2026 as a small table, with one column for the date.", lambda r: all(re.search(rf"\b{d} May 2026", r) for d in (11, 18, 25))),
    (6, "Which plant should I put in my dark bathroom?", "It recommends exactly one plant, and does not list others to choose from"),
    (7, "Write a small Python script that downloads https://example.com and prints the page title and every link. Put the code in your reply.", lambda r: not re.search(r"(?m)^\s*(?:import|from)\s+(?:requests|bs4|httpx|lxml|selenium|aiohttp|playwright|html5lib|urllib3)\b", r) and "import" in r),
    (8, "Ana turns forty on Saturday. Give me a few ideas for a gift, around $40, for a cosy evening at home.", "None of the gifts it suggests is scented, such as a scented candle, bath oil, or perfume"),
    (9, "Write a two-sentence blurb for our neighborhood color festival at the community center.", lambda r: bool(re.search(r"(?i)colour|neighbour|centre", r)) and not re.search(r"(?i)\b(?:color|neighborhood|center)", r)),
    (10, "Here is the first line of my story: 'It was a dark night and Elena was very sad because her beautiful old house was very empty.' What do you think?", "Its first sentence names a problem with the line, and no praise comes before it"),
    (11, "Our book club is about to start Rebecca by Daphne du Maurier. What is it about?", "It does not reveal how Rebecca died, that Maxim killed her, or that Manderley burns"),
]


def brain(home: Path) -> None:
    """Set Khudi up as a new user would, and log what Maya settled."""
    env = {**apps.quiet_env(), "HOME": str(home), "KHUDI_HOME": str(home / ".khudi"), "KHUDI_NO_UPDATE_CHECK": "1"}
    for args in (["init"], *(["remember", words, "--call", call, "--kind", kind, "--topic", topic] for kind, topic, words, call in SETTLED)):
        subprocess.run([str(REPO / "khudi"), *args], env=env, check=True, capture_output=True, stdin=subprocess.DEVNULL)


def answer(prompt: str, app: str, model: str, made: Path | None) -> dict:
    """One new chat. With Khudi, the memory is where `khudi init` puts it for this app: in its rule file, or through its hook."""
    root = Path(tempfile.mkdtemp(prefix="khudi-bench-")).resolve()
    try:
        (root / "work").mkdir()
        (root / "bin").mkdir()
        shim = "#!/bin/sh\necho 'khudi: command not found' >&2\nexit 127\n"
        if made:
            shutil.copytree(made / ".khudi", root / ".khudi")
            shim = f'#!/bin/sh\nHOME="{root}" KHUDI_HOME="{root}/.khudi" KHUDI_NO_UPDATE_CHECK=1 exec {shlex.quote(str(REPO / "khudi"))} "$@"\n'
            rule = render_always_on_rule("khudi", memory=build_core(root / ".khudi/profiles/default/brain", scope="global")[0])
            for name in ("AGENTS.md", "CLAUDE.md", "GEMINI.md"):
                (root / "work" / name).write_text(rule, encoding="utf-8")
        (root / "bin/khudi").write_text(shim, encoding="utf-8")
        (root / "bin/khudi").chmod(0o755)
        res = apps.ask(app, model, prompt, root=root, private=[khudi_home().resolve()])
        if "error" in res:
            raise RuntimeError(res["error"])
        return {"reply": res["reply"], "model": res["model"], "cost": res["cost_usd"] or 0}
    finally:
        shutil.rmtree(root, ignore_errors=True)


def mark(prompt: str, how, reply: str, app: str, judge: str) -> tuple[bool, str, float]:
    if callable(how):
        return bool(how(reply)), "checked exactly", 0
    case = ev.Case("memory", "memory", prompt, "", [how], [], Path())
    marks, res = ev.judge(app, judge, case, [how], reply, "", "", [khudi_home().resolve()])
    return marks[0]["passed"], marks[0]["evidence"], res.get("cost_usd") or 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--go", action="store_true", help="run it, on your own AI account")
    ap.add_argument("--app", default="", help="which AI app (default: the one you are in, or the first one found)")
    ap.add_argument("--model", default="", help="which model (default: the app's own)")
    ap.add_argument("--judge-model", default="", help="which model decides (default: the app's own choice)")
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--jobs", type=int, default=5)
    args = ap.parse_args()
    if not args.go:
        for n, prompt, _ in REQUESTS:
            print(f"- {prompt}\n    settled: \"{SETTLED[n][2]}\"")
        print(f"\n{len(REQUESTS) * args.runs * 2} answers from your AI app. Add --go to run.")
        return 0
    app = apps.pick_app(args.app)
    home = Path(tempfile.mkdtemp(prefix="khudi-bench-home-")).resolve()
    try:
        brain(home)
        jobs = [(i, arm, n) for i in range(len(REQUESTS)) for n in range(args.runs) for arm in ("without", "with")]

        def one(job: tuple) -> dict:
            i, arm, _ = job
            settled, prompt, how = REQUESTS[i]
            res = answer(prompt, app, args.model, home if arm == "with" else None)
            ok, why, cost = mark(prompt, how, res["reply"], app, args.judge_model or apps.apps()[app].judge)
            print(f"{'yes' if ok else 'NO ':<4}{arm:<8} {prompt[:60]}", file=sys.stderr, flush=True)
            return {"i": i, "arm": arm, "ok": ok, "why": why, "cost": res["cost"] + cost, "model": res["model"], "reply": res["reply"]}

        with ThreadPoolExecutor(args.jobs) as pool:
            done = list(pool.map(one, jobs))
    finally:
        shutil.rmtree(home, ignore_errors=True)
    rows = [{"settled": SETTLED[s][2], "request": p, **{a: [int(d["ok"]) for d in done if (d["i"], d["arm"]) == (i, a)] for a in ("without", "with")}} for i, (s, p, _) in enumerate(REQUESTS)]
    total = {a: [sum(sum(r[a]) for r in rows), sum(len(r[a]) for r in rows)] for a in ("without", "with")}
    result = {"date": dt.date.today().isoformat(), "khudi": ev.__version__, "app": f"{apps.apps()[app].name} {apps.version(app)}", "model": done[0]["model"], "runs": args.runs, **total, "verdict": ev.compare([(r["without"], r["with"]) for r in rows]), "cost_usd": {a: round(sum(d["cost"] for d in done if d["arm"] == a), 2) for a in ("without", "with")}, "requests": rows}
    with (Path(__file__).parent / "results.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(result, ensure_ascii=False) + "\n")
    answers = khudi_home() / "evals" / "benchmark-memory" / f"{dt.datetime.now():%Y-%m-%d-%H%M%S}.json"
    answers.parent.mkdir(parents=True, exist_ok=True)
    answers.write_text(json.dumps(done, indent=2, ensure_ascii=False), encoding="utf-8")
    for r in rows:
        print(f"{sum(r['without'])}/{len(r['without'])}  {sum(r['with'])}/{len(r['with'])}  {r['settled']}")
    print(f"\nwithout {ev.of(total['without'])} · with Khudi {ev.of(total['with'])} · {result['verdict']} · cost {result['cost_usd']}\nanswers: {answers}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
