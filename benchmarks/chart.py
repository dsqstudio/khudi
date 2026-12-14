#!/usr/bin/env python3
"""Draw the benchmark picture, and write its numbers into the READMEs, from results.jsonl. Nobody types a number by hand."""
from __future__ import annotations

import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
MODELS = {"claude-haiku-5-5": "Claude Haiku 5.5", "claude-sonnet-5-5": "Claude Sonnet 5.5", "gpt-6.2-sol": "GPT-6.2 Sol"}


def newest() -> list[dict]:
    """The newest result for each model that asked every request at least five times."""
    rows = [json.loads(x) for x in (HERE / "results.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    return list({(r["app"].split(" ")[0], r["model"]): r for r in rows if r["runs"] >= 5}.values())


def share(score: list[int]) -> float:
    return score[0] / score[1]


def moon(x: int, y: int, r: int, lit: float) -> str:
    """A moon, lit as much as the score."""
    edge = r * abs(1 - 2 * lit)
    disc = f'<circle cx="{x}" cy="{y}" r="{r}" fill="#16233B" stroke="#F1E7D0" stroke-opacity=".35"/>'
    return disc + f'<path d="M{x} {y - r}A{r} {r} 0 0 1 {x} {y + r}A{edge:.1f} {r} 0 0 {int(lit > 0.5)} {x} {y - r}Z" fill="#F1E7D0"/>'


def draw(rows: list[dict]) -> str:
    total = {a: [sum(r[a][0] for r in rows), sum(r[a][1] for r in rows)] for a in ("without", "with")}
    low, high = share(total["without"]), share(total["with"])
    base = (REPO / "assets/diagrams/self-alignment-loop.svg").read_text(encoding="utf-8")
    head = base[: base.index('<text x="40" y="56"')]  # the same sky, sand, and type as the other pictures
    words = f"In a new chat, the AI did it the user's way {low:.0%} of the time without Khudi, and {high:.0%} with it"
    head = re.sub(r'aria-label="[^"]*"', f'aria-label="{words}"', head, count=1)
    names = [MODELS.get(r["model"], r["model"]) for r in rows]
    names = ", ".join(names[:-1]) + " and " + names[-1]
    body = f"""<text x="40" y="56" class="title">A new chat. Does it still do things your way?</text>
  <text x="40" y="84">12 ordinary requests that never mention what you settled before.</text>
  <circle cx="650" cy="216" r="112" fill="url(#glow)"/>
  {moon(150, 216, 66, low)}
  {moon(650, 216, 66, high)}
  <text x="240" y="236" style="font-family:Newsreader,Georgia,serif;font-size:74px;fill:#CBD4DF">{low:.0%}</text>
  <text x="243" y="268">without Khudi</text>
  <text x="740" y="236" style="font-family:Newsreader,Georgia,serif;font-size:74px;fill:#F4EDE0">{high:.0%}</text>
  <text x="743" y="268" style="fill:#E3BC78">with Khudi</text>
  <text x="480" y="340" class="mid">The same AI and the same requests: {names}, {rows[0]['runs']} tries each.</text>
  <path d="M0 392Q210 350 470 388T960 366V470H0Z" fill="#5A4A42"/>
  <path d="M0 418Q260 372 560 414T960 396V470H0Z" fill="url(#sand)"/>
  <text x="480" y="447" class="mid dark">{total['without'][0]} of {total['without'][1]}, against {total['with'][0]} of {total['with'][1]}. Run it yourself: benchmarks/memory.py</text>
  </g>
</svg>
"""
    return head + body


def headline(rows: list[dict]) -> str:
    total = {a: [sum(r[a][0] for r in rows), sum(r[a][1] for r in rows)] for a in ("without", "with")}
    low, high = share(total["without"]), share(total["with"])
    count = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five"}
    models, apps = len({r["model"] for r in rows}), len({r["app"].rsplit(" ", 1)[0] for r in rows})
    where = f"with {count.get(models, models)} models in {count.get(apps, apps)} different AI apps"
    return (
        f"We told Khudi thirty things about an invented user, then asked for twelve everyday things in new chats, {where}. With Khudi, {high:.0%} of the answers respected "
        f"what that person had already settled. An AI that was never told can only guess, and it guessed right {low:.0%} of the time. [How we measured it, and what it leaves out](benchmarks/README.md)"
    )


def table(rows: list[dict]) -> str:
    out = ["| AI | Without Khudi | With Khudi |", "|---|---|---|"]
    out += [f"| {r['app']}, {MODELS.get(r['model'], r['model'])} | {r['without'][0]} of {r['without'][1]} ({share(r['without']):.0%}) | **{r['with'][0]} of {r['with'][1]} ({share(r['with']):.0%})** |" for r in rows]
    n = rows[0]["runs"]
    out += ["", f"Tested on {rows[0]['date']} with Khudi {rows[0]['khudi']}, {n} tries for each request.", "", "| What Maya once said | What she asks now | Without | With |", "|---|---|---|---|"]
    for i, q in enumerate(rows[0]["requests"]):
        cells = [f"{sum(sum(r['requests'][i][a]) for r in rows)} of {sum(len(r['requests'][i][a]) for r in rows)}" for a in ("without", "with")]
        out.append(f"| \"{q['settled']}\" | {q['request']} | {cells[0]} | {cells[1]} |")
    return "\n".join(out)


def outputs() -> dict[Path, str]:
    """Every file that shows a benchmark number, as it should be."""
    rows = newest()
    out = {REPO / folder / "memory-benchmark.svg": draw(rows) for folder in ("assets/diagrams", "docs/assets/diagrams")}
    for path, text in ((REPO / "README.md", headline(rows)), (HERE / "README.md", table(rows))):
        old = path.read_text(encoding="utf-8")
        start, end = "<!-- benchmark:start -->", "<!-- benchmark:end -->"
        out[path] = old[: old.index(start) + len(start)] + "\n" + text + "\n" + old[old.index(end) :]
    return out


if __name__ == "__main__":
    for path, text in outputs().items():
        path.write_text(text, encoding="utf-8")
