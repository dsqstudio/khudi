#!/usr/bin/env python3
"""Does the right memory still reach the AI when the log is long? Uses no AI, costs nothing, and gives the same answer every time.

Maya's 30 settled things are hidden among made-up ones, spread over two years. For each of the 12 requests in memory.py it
asks whether the one entry that matters would reach the AI: in the block that opens every chat, through search, or by
opening the topic. Dreaming is left out, so this is the hard case: nothing has been folded into playbooks.

    python3 benchmarks/scale.py            print the table
    python3 benchmarks/scale.py --write    also put it in benchmarks/README.md
"""
from __future__ import annotations

import datetime as dt
import random
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import memory  # noqa: E402

from khudilib.core import build_core, topic_text  # noqa: E402
from khudilib.store import SQLiteFTSStore, sync_from_brain  # noqa: E402

TOPICS = "writing home money travel garden code people work gifts reading calendar health music design decisions feedback".split()
DO = "Prefer Avoid Keep Choose Use Check Store Order".split()
WHAT = "the small version,the second option,the older supplier,labels on the boxes,the quiet room,receipts by month,the paper copy,short names,the morning slot,two backups,the local shop,plain folders".split(",")


def entry(n: int, kind: str, topic: str, words: str, call: str, day: dt.date) -> str:
    return (
        f"### {day}-e{n} · {call[:50]}\nmeta: {kind} · task: {topic} · scope: global · lanes: all · tags: {topic} · people: — · status: active\n"
        f'by: agent · source: test · supersedes: —\n> "{words}" — User\n**Call:** {call}\n**Read:** *Agent\'s read — interpretation, not the user\'s words.* x\n\n'
    )


def reached(total: int, seed: int) -> tuple[int, int, int]:
    rnd = random.Random(seed)
    rows = list(memory.SETTLED)
    kinds = ["taste"] * 5 + ["rule"] + ["decision"] * 4
    rows += [(rnd.choice(kinds), rnd.choice(TOPICS), "noise", f"{rnd.choice(DO)} {rnd.choice(WHAT)} for {rnd.choice(TOPICS)} things, case {k}.") for k in range(total - len(rows))]
    rnd.shuffle(rows)
    with tempfile.TemporaryDirectory() as tmp:
        brain, first = Path(tmp), dt.date(2025, 1, 1)
        (brain / "log.md").write_text("# log\n\n" + "".join(entry(n, *row, first + dt.timedelta(days=n * 700 // total)) for n, row in enumerate(rows)), encoding="utf-8")
        core, ids = build_core(brain, scope="global")
        store = SQLiteFTSStore(brain / "x.sqlite")
        sync_from_brain(store, brain)
        opening = search = topic = 0
        for n, request, _ in memory.REQUESTS:
            subject, call = memory.SETTLED[n][1], memory.SETTLED[n][3][:60]
            here = call in core
            found = here or any(call in h.obj.body for h in store.search(request, limit=6, exclude_ids=ids, exclude_kinds={"skill"}))
            opening, search = opening + here, search + found
            topic += found or (subject in core and call in topic_text(brain, subject))
        store.close()
    return opening, search, topic


def table() -> str:
    out = ["| Entries in the log | In the block that opens the chat | With search as well | With the topic opened as well |", "|---|---|---|---|"]
    for total in (30, 100, 200, 500):
        runs = [reached(total, seed) for seed in range(5)]
        out.append(f"| {total} | " + " | ".join(f"{sum(r[i] for r in runs) / len(runs):g} of {len(memory.REQUESTS)}" for i in range(3)) + " |")
    return "\n".join(out)


if __name__ == "__main__":
    text = table()
    print(text)
    if "--write" in sys.argv:
        page = Path(__file__).resolve().parent / "README.md"
        old, start, end = page.read_text(encoding="utf-8"), "<!-- scale:start -->", "<!-- scale:end -->"
        page.write_text(old[: old.index(start) + len(start)] + "\n" + text + "\n" + old[old.index(end) :], encoding="utf-8")
