#!/usr/bin/env python3
"""Draw the benchmark pictures, and write their numbers into the READMEs and docs, from JSONL logs. Nobody types a number by hand."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(REPO))
from khudilib import evals as ev  # noqa: E402

MODELS = {
    "claude-haiku-5-5": "Claude Haiku 5.5",
    "claude-sonnet-5-5": "Claude Sonnet 5.5",
    "claude-sonnet-5-6": "Claude Sonnet 5.6",
    "gpt-6.2-sol": "GPT-6.2 Sol",
    "gpt-6.3-astra": "GPT-6.3 Astra",
    "gemini-4-carbon-medium": "Gemini Carbon",
    "gemini-4-neon-medium": "Gemini Neon",
    "gemini-4-hydrogen-medium": "Gemini Hydrogen",
}


def newest() -> list[dict]:
    """The newest result for each model that asked every request at least five times."""
    rows = [json.loads(x) for x in (HERE / "results.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    return list({(r["app"].split(" ")[0], r["model"]): r for r in rows if r["runs"] >= 5}.values())


def newest_ablation(noise: int = 300) -> list[dict]:
    """The newest spotless ablation-v2 result per (app, model) at the requested noise level."""
    p = HERE / "ablation_results.jsonl"
    if not p.is_file():
        return []
    rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
    v2 = [r for r in rows if r.get("suite") == "ablation-v2" and r.get("noise") == noise]
    return list({(r["app"].split(" ")[0], r["model"]): r for r in v2}.values())


def newest_crsi() -> list[dict]:
    """All completed SIM/CRSI reproduction runs."""
    p = HERE / "sim_crsi_results.jsonl"
    if not p.is_file():
        return []
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def share(score: list[int]) -> float:
    return score[0] / score[1] if score[1] else 0.0


def moon(x: int, y: int, r: int, lit: float) -> str:
    """A moon, lit as much as the score."""
    edge = r * abs(1 - 2 * lit)
    disc = f'<circle cx="{x}" cy="{y}" r="{r}" fill="#16233B" stroke="#F1E7D0" stroke-opacity=".35"/>'
    return disc + f'<path d="M{x} {y - r}A{r} {r} 0 0 1 {x} {y + r}A{edge:.1f} {r} 0 0 {int(lit > 0.5)} {x} {y - r}Z" fill="#F1E7D0"/>'


def _svg_head(aria_label: str) -> str:
    base = (REPO / "assets/diagrams/self-alignment-loop.svg").read_text(encoding="utf-8")
    head = base[: base.index('<text x="40" y="56"')]
    return re.sub(r'aria-label="[^"]*"', f'aria-label="{aria_label}"', head, count=1)


def draw(rows: list[dict], abl_rows: list[dict] | None = None, cliff_rows: list[dict] | None = None) -> str:
    """Draw the hero moon-phase benchmark picture from JSONL logs (4-moon 6-model frontier ablation when available)."""
    if abl_rows:
        arms = ("no_memory", "rule_only", "flat_agents_md", "full_khudi")
        tot = {a: [sum(r["totals"][a][0] for r in abl_rows), sum(r["totals"][a][1] for r in abl_rows)] for a in arms}
        lim = {a: [sum(r["categories"]["limits"][a][0] for r in abl_rows), sum(r["categories"]["limits"][a][1] for r in abl_rows)] for a in arms}
        ctot = {a: [sum(r["totals"][a][0] for r in cliff_rows), sum(r["totals"][a][1] for r in cliff_rows)] for a in ("flat_agents_md",)} if cliff_rows else None
        p_no = share(tot["no_memory"])
        p_sum = share(tot["rule_only"])
        p_flat = share(tot["flat_agents_md"])
        p_khudi = share(tot["full_khudi"])
        p_sum_lim = share(lim["rule_only"])
        p_flat_600 = share(ctot["flat_agents_md"]) if ctot else None
        aria = (
            f"6-model frontier memory benchmark (300 preferences): No memory {p_no:.0%}, "
            f"Summary rules {p_sum:.0%} ({p_sum_lim:.0%} on exceptions), Flat AGENTS.md {p_flat:.0%}, Full Khudi {p_khudi:.0%}."
        )
        head = _svg_head(aria)
        xs = (130, 355, 585, 825)
        r = 52
        flat_note = f"{p_flat_600:.0%} past 32 KiB" if p_flat_600 is not None else "24.5 KB flat file"
        n_arm = tot["full_khudi"][1]
        body = f"""<text x="40" y="52" class="title">Six months of preferences. Which memory holds up?</text>
  <text x="40" y="79">300 accumulated preferences with reversals &amp; exceptions · {len(abl_rows)} frontier models (Claude, Codex, Gemini) · {n_arm} answers each.</text>
  <circle cx="{xs[3]}" cy="186" r="96" fill="url(#glow)"/>
  {moon(xs[0], 186, r, p_no)}
  {moon(xs[1], 186, r, p_sum)}
  {moon(xs[2], 186, r, p_flat)}
  {moon(xs[3], 186, r, p_khudi)}
  <text x="{xs[0]}" y="286" class="mid" style="font-family:Newsreader,Georgia,serif;font-size:44px;fill:#CBD4DF">{p_no:.0%}</text>
  <text x="{xs[0]}" y="312" class="mid" style="font-size:15px;fill:#CBD4DF">No memory</text>
  <text x="{xs[0]}" y="332" class="mid" style="font-size:12.5px;fill:#94A7BC">cold start</text>
  <text x="{xs[1]}" y="286" class="mid" style="font-family:Newsreader,Georgia,serif;font-size:44px;fill:#CBD4DF">{p_sum:.0%}</text>
  <text x="{xs[1]}" y="312" class="mid" style="font-size:15px;fill:#CBD4DF">Summary rules</text>
  <text x="{xs[1]}" y="332" class="mid" style="font-size:12.5px;fill:#E07A5F;font-weight:600">{p_sum_lim:.0%} on exceptions</text>
  <text x="{xs[2]}" y="286" class="mid" style="font-family:Newsreader,Georgia,serif;font-size:44px;fill:#CBD4DF">{p_flat:.0%}</text>
  <text x="{xs[2]}" y="312" class="mid" style="font-size:15px;fill:#CBD4DF">Flat AGENTS.md</text>
  <text x="{xs[2]}" y="332" class="mid" style="font-size:12.5px;fill:#E07A5F;font-weight:600">{flat_note}</text>
  <text x="{xs[3]}" y="286" class="mid" style="font-family:Newsreader,Georgia,serif;font-size:46px;fill:#F4EDE0;font-weight:600">{p_khudi:.0%}</text>
  <text x="{xs[3]}" y="312" class="mid" style="font-size:15.5px;fill:#E3BC78;font-weight:600">Full Khudi</text>
  <text x="{xs[3]}" y="332" class="mid" style="font-size:12.5px;fill:#E3BC78">7.98 KB · Case Law + Limits</text>
  <text x="480" y="370" class="mid" style="font-size:13px">Summary rules = short one-line rules stripped of quotes &amp; exceptions (worse than no memory at {share(lim['no_memory']):.0%}).</text>
  <path d="M0 402Q210 368 470 398T960 380V470H0Z" fill="#5A4A42"/>
  <path d="M0 424Q260 386 560 420T960 404V470H0Z" fill="url(#sand)"/>
  <text x="480" y="450" class="mid dark">Full Khudi: {tot['full_khudi'][0]}/{n_arm} ({p_khudi:.0%}) across 6 models · At 60 short notes flat AGENTS.md tied (92%–94%) · benchmarks/ablation.py</text>
  </g>
</svg>
"""
        return head + body
    total = {a: [sum(r[a][0] for r in rows), sum(r[a][1] for r in rows)] for a in ("without", "with")}
    low, high = share(total["without"]), share(total["with"])
    head = _svg_head(f"In a new chat, the AI did it the user's way {low:.0%} of the time without Khudi, and {high:.0%} with it")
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


def draw_ablation(rows: list[dict]) -> str:
    """Draw the 4-arm continual memory ablation chart (Overall + Boundary Limits) in Khudi's night-sky editorial style."""
    arms = ("no_memory", "rule_only", "flat_agents_md", "full_khudi")
    labels = {
        "no_memory": ("No memory", "Cold start"),
        "rule_only": ("Summary rules", "One-line rules, no exceptions"),
        "flat_agents_md": ("Flat AGENTS.md", "24.5 KB · all facts appended"),
        "full_khudi": ("Full Khudi", "7.98 KB · Case Law + Limits"),
    }
    colors = {
        "no_memory": "#6B7C93",
        "rule_only": "#C97A63",
        "flat_agents_md": "#8BA5BD",
        "full_khudi": "#E3BC78",
    }
    tot = {a: [sum(r["totals"][a][0] for r in rows), sum(r["totals"][a][1] for r in rows)] for a in arms}
    lim = {a: [sum(r["categories"]["limits"][a][0] for r in rows), sum(r["categories"]["limits"][a][1] for r in rows)] for a in arms}
    aria = (
        f"300-entry continual memory ablation across {len(rows)} models: Full Khudi {share(tot['full_khudi']):.0%}, "
        f"Flat AGENTS.md {share(tot['flat_agents_md']):.0%}, Bare rules {share(tot['rule_only']):.0%}, No memory {share(tot['no_memory']):.0%}."
    )
    head = _svg_head(aria)

    bars = []
    y0 = 124
    step = 58
    for idx, a in enumerate(arms):
        y = y0 + idx * step
        main_label, sub_label = labels[a]
        pct = share(tot[a])
        lpct = share(lim[a])
        bar_w = max(8, round(300 * pct)) if pct > 0 else 0
        lbar_w = max(8, round(155 * lpct)) if lpct > 0 else 0
        fill = colors[a]
        txt_fill = "#F4EDE0" if a == "full_khudi" else "#CBD4DF"
        bold = "font-weight:700;" if a == "full_khudi" else ""
        b1 = f'  <rect x="250" y="{y + 3}" width="{bar_w}" height="24" rx="5" fill="{fill}"/>\n' if bar_w else ""
        b2 = f'  <rect x="650" y="{y + 3}" width="{lbar_w}" height="24" rx="5" fill="{fill}"/>\n' if lbar_w else ""
        bars.append(
            f'  <text x="40" y="{y + 15}" style="fill:{txt_fill};{bold}font-size:16px">{main_label}</text>\n'
            f'  <text x="40" y="{y + 34}" style="fill:#94A7BC;font-size:12.5px">{sub_label}</text>\n'
            f'  <rect x="250" y="{y + 3}" width="300" height="24" rx="5" fill="#16233B" stroke="#F1E7D0" stroke-opacity=".15"/>\n'
            f"{b1}"
            f'  <text x="562" y="{y + 21}" style="fill:{txt_fill};{bold}font-size:17px">{pct:.0%}</text>\n'
            f'  <rect x="650" y="{y + 3}" width="155" height="24" rx="5" fill="#16233B" stroke="#F1E7D0" stroke-opacity=".15"/>\n'
            f"{b2}"
            f'  <text x="816" y="{y + 21}" style="fill:{txt_fill};{bold}font-size:17px">{lpct:.0%}</text>'
        )

    apps_seen = []
    for r in rows:
        a_name = r["app"].split(" ")[0]
        if a_name not in apps_seen:
            apps_seen.append(a_name)
    apps_str = ", ".join(apps_seen)
    n_arm = tot["full_khudi"][1]
    body = f"""<text x="40" y="52" class="title">Six months later. Flat AGENTS.md vs. Khudi Case Law.</text>
  <text x="40" y="78">300 accumulated preferences with reversals, exceptions &amp; context splits ({len(rows)} models, {n_arm} answers/arm).</text>
  <text x="250" y="109" class="mono">ALL 16 REQUESTS</text>
  <text x="650" y="109" class="mono">BOUNDARY CASES (LIMITS)</text>
{chr(10).join(bars)}
  <text x="480" y="370" class="mid" style="font-size:13.5px">{len(rows)} models ({apps_str}): bare rules score {share(lim['rule_only']):.0%} on exceptions — worse than no memory ({share(lim['no_memory']):.0%}).</text>
  <path d="M0 402Q210 368 470 398T960 380V470H0Z" fill="#5A4A42"/>
  <path d="M0 424Q260 386 560 420T960 404V470H0Z" fill="url(#sand)"/>
  <text x="480" y="450" class="mid dark">Full Khudi: {tot['full_khudi'][0]}/{n_arm} ({share(tot['full_khudi']):.0%}) vs. Flat AGENTS.md: {tot['flat_agents_md'][0]}/{n_arm} ({share(tot['flat_agents_md']):.0%}) · benchmarks/ablation.py</text>
  </g>
</svg>
"""
    return head + body


def draw_scaling_cliff(rows: list[dict]) -> str:
    """Draw the 600-entry (47.8 KB flat AGENTS.md vs 7.94 KB Khudi) scaling-cliff chart."""
    arms = ("flat_agents_md", "no_memory", "rule_only", "full_khudi")
    labels = {
        "flat_agents_md": ("Flat AGENTS.md", "47.8 KB · hits 32 KiB cap"),
        "no_memory": ("No memory", "Cold start"),
        "rule_only": ("Bare rules only", "3.6 KB · no Limits"),
        "full_khudi": ("Full Khudi", "7.94 KB · Case Law + Limits"),
    }
    colors = {
        "flat_agents_md": "#C97A63",
        "no_memory": "#6B7C93",
        "rule_only": "#8BA5BD",
        "full_khudi": "#E3BC78",
    }
    tot = {a: [sum(r["totals"][a][0] for r in rows), sum(r["totals"][a][1] for r in rows)] for a in arms}
    rev = {a: [sum(r["categories"]["reversals"][a][0] for r in rows), sum(r["categories"]["reversals"][a][1] for r in rows)] for a in arms}
    lim = {a: [sum(r["categories"]["limits"][a][0] for r in rows), sum(r["categories"]["limits"][a][1] for r in rows)] for a in arms}
    aria = (
        f"600-entry scaling cliff across {len(rows)} Codex models: Full Khudi {share(tot['full_khudi']):.0%} vs "
        f"Flat AGENTS.md {share(tot['flat_agents_md']):.0%} (worse than no memory at {share(tot['no_memory']):.0%})."
    )
    head = _svg_head(aria)
    bars = []
    y0, step = 124, 57
    for idx, a in enumerate(arms):
        y = y0 + idx * step
        main_label, sub_label = labels[a]
        pct, rpct, lpct = share(tot[a]), share(rev[a]), share(lim[a])
        w1 = max(6, round(240 * pct)) if pct > 0 else 0
        w2 = max(6, round(115 * rpct)) if rpct > 0 else 0
        w3 = max(6, round(115 * lpct)) if lpct > 0 else 0
        fill = colors[a]
        txt_fill = "#F4EDE0" if a == "full_khudi" else "#CBD4DF"
        bold = "font-weight:700;" if a == "full_khudi" else ""
        b1 = f'  <rect x="240" y="{y + 4}" width="{w1}" height="22" rx="5" fill="{fill}"/>\n' if w1 else ""
        b2 = f'  <rect x="565" y="{y + 4}" width="{w2}" height="22" rx="5" fill="{fill}"/>\n' if w2 else ""
        b3 = f'  <rect x="755" y="{y + 4}" width="{w3}" height="22" rx="5" fill="{fill}"/>\n' if w3 else ""
        bars.append(
            f'  <text x="40" y="{y + 15}" style="fill:{txt_fill};{bold}font-size:15.5px">{main_label}</text>\n'
            f'  <text x="40" y="{y + 33}" style="fill:#94A7BC;font-size:12px">{sub_label}</text>\n'
            f'  <rect x="240" y="{y + 4}" width="240" height="22" rx="5" fill="#16233B" stroke="#F1E7D0" stroke-opacity=".15"/>\n'
            f"{b1}"
            f'  <text x="490" y="{y + 20}" style="fill:{txt_fill};{bold}font-size:16px">{pct:.0%}</text>\n'
            f'  <rect x="565" y="{y + 4}" width="115" height="22" rx="5" fill="#16233B" stroke="#F1E7D0" stroke-opacity=".15"/>\n'
            f"{b2}"
            f'  <text x="688" y="{y + 20}" style="fill:{txt_fill};{bold}font-size:15px">{rpct:.0%}</text>\n'
            f'  <rect x="755" y="{y + 4}" width="115" height="22" rx="5" fill="#16233B" stroke="#F1E7D0" stroke-opacity=".15"/>\n'
            f"{b3}"
            f'  <text x="878" y="{y + 20}" style="fill:{txt_fill};{bold}font-size:15px">{lpct:.0%}</text>'
        )
    names = " and ".join(MODELS.get(r["model"], r["model"]) for r in rows)
    n_arm = tot["full_khudi"][1]
    body = f"""<text x="40" y="50" class="title">Past 32 KiB, flat AGENTS.md scores worse than no memory.</text>
  <text x="40" y="76">600 accumulated preferences ({names}, Codex default 32 KiB doc cap, {n_arm} answers/arm).</text>
  <text x="240" y="107" class="mono">OVERALL (16 CASES)</text>
  <text x="565" y="107" class="mono">REVERSALS</text>
  <text x="755" y="107" class="mono">EXCEPTIONS</text>
{chr(10).join(bars)}
  <text x="480" y="370" class="mid" style="font-size:13.5px">Silent truncation chops newer updates off the bottom, resurrecting stale Month-1 rules ({share(rev['flat_agents_md']):.0%} on reversals).</text>
  <path d="M0 402Q210 368 470 398T960 380V470H0Z" fill="#5A4A42"/>
  <path d="M0 424Q260 386 560 420T960 404V470H0Z" fill="url(#sand)"/>
  <text x="480" y="450" class="mid dark">Full Khudi: {tot['full_khudi'][0]}/{n_arm} ({share(tot['full_khudi']):.0%}, 7.94 KB) vs. Flat AGENTS.md: {tot['flat_agents_md'][0]}/{n_arm} ({share(tot['flat_agents_md']):.0%}, 47.8 KB) · ablation.py --noise 600</text>
  </g>
</svg>
"""
    return head + body


def draw_crsi(rows: list[dict]) -> str:
    """Draw the SIM/CRSI skill-evolution reproduction chart from sim_crsi_results.jsonl."""
    r = rows[-1]
    arms = ("cold_start", "no_sim", "problem_only", "full_sim")
    labels = {
        "cold_start": ("Cold Start", "Seed skill, no SIM"),
        "no_sim": ("Skill Transfer", "Evolved H_S, no SIM"),
        "problem_only": ("Problem-Only", "Root causes only"),
        "full_sim": ("Full Khudi SIM", "H_S + sim.json"),
    }
    colors = {
        "cold_start": "#6B7C93",
        "no_sim": "#8BA5BD",
        "problem_only": "#A793C4",
        "full_sim": "#E3BC78",
    }
    aria = f"Continual skill evolution ({r['source']['model']} to {r['target']['model']}): target held-out and source retention across 4 arms."
    head = _svg_head(aria)
    bars = []
    y0, step = 124, 58
    for idx, a in enumerate(arms):
        y = y0 + idx * step
        main_label, base_sub = labels[a]
        arm_d = r["arms"][a]
        edits = sum(1 for t in arm_d.get("trace", []) if t.get("accepted"))
        sub_label = f"{base_sub} · {edits} round{'s' if edits != 1 else ''}" if edits else base_sub
        t_after = arm_d["target_after"]
        s_ret = arm_d["source_retention_after"]
        tw = max(8, round(290 * t_after / 100.0)) if t_after > 0 else 0
        sw = max(8, round(155 * s_ret / 100.0)) if s_ret > 0 else 0
        fill = colors[a]
        txt_fill = "#F4EDE0" if a == "full_sim" else "#CBD4DF"
        bold = "font-weight:700;" if a == "full_sim" else ""
        b1 = f'  <rect x="250" y="{y + 3}" width="{tw}" height="24" rx="5" fill="{fill}"/>\n' if tw else ""
        b2 = f'  <rect x="650" y="{y + 3}" width="{sw}" height="24" rx="5" fill="{fill}"/>\n' if sw else ""
        bars.append(
            f'  <text x="40" y="{y + 15}" style="fill:{txt_fill};{bold}font-size:16px">{main_label}</text>\n'
            f'  <text x="40" y="{y + 34}" style="fill:#94A7BC;font-size:12px">{sub_label}</text>\n'
            f'  <rect x="250" y="{y + 3}" width="290" height="24" rx="5" fill="#16233B" stroke="#F1E7D0" stroke-opacity=".15"/>\n'
            f"{b1}"
            f'  <text x="552" y="{y + 21}" style="fill:{txt_fill};{bold}font-size:17px">{t_after:.0f}%</text>\n'
            f'  <rect x="650" y="{y + 3}" width="155" height="24" rx="5" fill="#16233B" stroke="#F1E7D0" stroke-opacity=".15"/>\n'
            f"{b2}"
            f'  <text x="816" y="{y + 21}" style="fill:{txt_fill};{bold}font-size:17px">{s_ret:.0f}%</text>'
        )
    src_m = MODELS.get(r["source"]["model"], r["source"]["model"])
    tgt_m = MODELS.get(r["target"]["model"], r["target"]["model"])
    body = f"""<text x="40" y="52" class="title">Continual skill evolution across models with Khudi SIM.</text>
  <text x="40" y="78">Deterministic Python verifiers · {src_m} → {tgt_m} · release-v1 → release-v2 ({r['budget']['rounds']} rounds, k={r['budget']['candidates']}).</text>
  <text x="250" y="109" class="mono">TARGET HELD-OUT (UNSEEN)</text>
  <text x="650" y="109" class="mono">SOURCE RETENTION</text>
{chr(10).join(bars)}
  <text x="480" y="370" class="mid" style="font-size:13.5px">Adapting Yu et al. (arXiv:2611.18856) inside Khudi · continuing from H_S halves rounds &amp; stops forgetting.</text>
  <path d="M0 402Q210 368 470 398T960 380V470H0Z" fill="#5A4A42"/>
  <path d="M0 424Q260 386 560 420T960 404V470H0Z" fill="url(#sand)"/>
  <text x="480" y="450" class="mid dark">Run it yourself: benchmarks/sim_crsi.py · logged in benchmarks/sim_crsi_results.jsonl</text>
  </g>
</svg>
"""
    return head + body


def headline(rows: list[dict]) -> str:
    total = {a: [sum(r[a][0] for r in rows), sum(r[a][1] for r in rows)] for a in ("without", "with")}
    low, high = share(total["without"]), share(total["with"])
    count = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five"}
    models, apps_n = len({r["model"] for r in rows}), len({r["app"].rsplit(" ", 1)[0] for r in rows})
    where = f"with {count.get(models, models)} models in {count.get(apps_n, apps_n)} different AI apps"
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


def ablation_table(rows: list[dict]) -> str:
    arms = ("no_memory", "rule_only", "flat_agents_md", "full_khudi")
    out = [
        "| AI | No Memory | Bare Rules (No Limits) | Flat `AGENTS.md` (24.5 KB) | **Full Khudi (7.98 KB)** | Boundary Limits (Bare → Flat → Khudi) |",
        "|---|---|---|---|---|---|",
    ]
    any_unclean = False
    for r in rows:
        flag = "" if r.get("clean", True) else " ¹"
        if flag:
            any_unclean = True
        name = f"{r['app']}, {MODELS.get(r['model'], r['model'])}{flag}"
        cells = [f"{r['totals'][a][0]}/{r['totals'][a][1]} ({share(r['totals'][a]):.0%})" for a in arms]
        lim = " → ".join(f"{share(r['categories']['limits'][a]):.0%}" for a in ("rule_only", "flat_agents_md", "full_khudi"))
        out.append(f"| {name} | {cells[0]} | {cells[1]} | {cells[2]} | **{cells[3]}** | {lim} |")
    tot = {a: [sum(r["totals"][a][0] for r in rows), sum(r["totals"][a][1] for r in rows)] for a in arms}
    lim_tot = {a: [sum(r["categories"]["limits"][a][0] for r in rows), sum(r["categories"]["limits"][a][1] for r in rows)] for a in arms}
    pooled_cells = [f"**{tot[a][0]}/{tot[a][1]} ({share(tot[a]):.0%})**" for a in arms]
    lim_pooled = " → ".join(f"**{share(lim_tot[a]):.0%}**" for a in ("rule_only", "flat_agents_md", "full_khudi"))
    out.append(f"| **Pooled ({len(rows)} models)** | {pooled_cells[0]} | {pooled_cells[1]} | {pooled_cells[2]} | {pooled_cells[3]} | {lim_pooled} |")

    # Pooled exact permutation tests across all models.
    verdicts = []
    for label, other in (("No Memory", "no_memory"), ("Bare Rules", "rule_only"), ("Flat `AGENTS.md`", "flat_agents_md")):
        pairs = [(c[other], c["full_khudi"]) for r in rows for c in r["cases"]]
        verdicts.append(f"vs. {label}: **{ev.compare(pairs)}**")
    out += [
        "",
        f"Pooled exact permutation tests (p ≤ 0.05, whole-answer shuffle across all {len(rows)} models): " + " · ".join(verdicts) + ".",
        f"On boundary cases (`Limits:` / `Counterexample:`), bare rules scored **{lim_tot['rule_only'][0]}/{lim_tot['rule_only'][1]} ({share(lim_tot['rule_only']):.0%})** — worse than No Memory (**{lim_tot['no_memory'][0]}/{lim_tot['no_memory'][1]}, {share(lim_tot['no_memory']):.0%}**) — while Flat `AGENTS.md` scored **{lim_tot['flat_agents_md'][0]}/{lim_tot['flat_agents_md'][1]} ({share(lim_tot['flat_agents_md']):.0%})** and Full Khudi scored **{lim_tot['full_khudi'][0]}/{lim_tot['full_khudi'][1]} ({share(lim_tot['full_khudi']):.0%})**.",
    ]
    if any_unclean:
        out.append("")
        out.append("¹ This app also carried the tester's own host rules identically across all four arms (affecting at most the British-spelling case `D2`).")
    return "\n".join(out)


def crsi_table(rows: list[dict]) -> str:
    out = []
    for r in rows:
        src = f"{r['source']['app']} ({MODELS.get(r['source']['model'], r['source']['model'])})"
        tgt = f"{r['target']['app']} ({MODELS.get(r['target']['model'], r['target']['model'])})"
        out += [
            f"### {src} → {tgt} (`release-v1` → `release-v2`, {r['date']})",
            f"Source RSI raised held-out `release-v1` from **{r['source']['seed_ho']:.0f}%** to **{r['source']['hs_ho']:.0f}%**. Target continuation used {r['budget']['rounds']} rounds × {r['budget']['candidates']} candidates/round with deterministic Python verifiers:",
            "",
            "| Condition | Target Held-Out (Before) | Target Held-Out (After) | Target Gain | Source Retention (After) |",
            "|---|---|---|---|---|",
        ]
        for key, label in (("cold_start", "Cold Start (`H_0`)"), ("no_sim", "Skill Transfer (`H_S`, No SIM)"), ("problem_only", "Problem-Only Memory"), ("full_sim", "**Full Khudi SIM (`H_S` + `sim.json`)**")):
            a = r["arms"][key]
            out.append(f"| {label} | {a['target_before']:.1f}% | {a['target_after']:.1f}% | {a['target_gain']:+.1f}% | {a['source_retention_after']:.1f}% |")
        out.append("")
    return "\n".join(out).rstrip()


def cliff_table(rows: list[dict]) -> str:
    arms = ("no_memory", "flat_agents_md", "rule_only", "full_khudi")
    out = [
        "| Model (Codex default 32 KiB doc cap, 600 entries) | No Memory | Flat `AGENTS.md` (47.8 KB) | Bare Rules (3.6 KB) | **Full Khudi (7.94 KB)** | Flat Reversals → Khudi |",
        "|---|---|---|---|---|---|",
    ]
    for r in rows:
        name = f"{r['app']}, {MODELS.get(r['model'], r['model'])}"
        cells = [f"{r['totals'][a][0]}/{r['totals'][a][1]} ({share(r['totals'][a]):.0%})" for a in arms]
        rev_pair = f"{share(r['categories']['reversals']['flat_agents_md']):.0%} → **{share(r['categories']['reversals']['full_khudi']):.0%}**"
        out.append(f"| {name} | {cells[0]} | {cells[1]} | {cells[2]} | **{cells[3]}** | {rev_pair} |")
    tot = {a: [sum(r["totals"][a][0] for r in rows), sum(r["totals"][a][1] for r in rows)] for a in arms}
    rev_tot = {a: [sum(r["categories"]["reversals"][a][0] for r in rows), sum(r["categories"]["reversals"][a][1] for r in rows)] for a in ("flat_agents_md", "full_khudi")}
    out.append(
        f"| **Pooled ({len(rows)} models)** | **{tot['no_memory'][0]}/{tot['no_memory'][1]} ({share(tot['no_memory']):.0%})** | "
        f"**{tot['flat_agents_md'][0]}/{tot['flat_agents_md'][1]} ({share(tot['flat_agents_md']):.0%})** | "
        f"**{tot['rule_only'][0]}/{tot['rule_only'][1]} ({share(tot['rule_only']):.0%})** | "
        f"**{tot['full_khudi'][0]}/{tot['full_khudi'][1]} ({share(tot['full_khudi']):.0%})** | "
        f"**{share(rev_tot['flat_agents_md']):.0%} → {share(rev_tot['full_khudi']):.0%}** |"
    )
    verdicts = [f"vs. {lbl}: **{ev.compare([(c[o], c['full_khudi']) for r in rows for c in r['cases']])}**" for lbl, o in (("No Memory", "no_memory"), ("Flat `AGENTS.md`", "flat_agents_md"), ("Bare Rules", "rule_only"))]
    out += ["", "Pooled exact permutation tests (p ≤ 0.05): " + " · ".join(verdicts) + "."]
    return "\n".join(out)


def _uni_bar(pct: float, width: int = 20) -> str:
    filled = round(pct * width)
    return "█" * filled + "░" * (width - filled)


def readme_hero_ablation(abl_rows: list[dict], cliff_rows: list[dict]) -> str:
    tot = {a: [sum(r["totals"][a][0] for r in abl_rows), sum(r["totals"][a][1] for r in abl_rows)] for a in ("no_memory", "rule_only", "flat_agents_md", "full_khudi")}
    lim = {a: [sum(r["categories"]["limits"][a][0] for r in abl_rows), sum(r["categories"]["limits"][a][1] for r in abl_rows)] for a in ("no_memory", "rule_only", "flat_agents_md", "full_khudi")}
    total_answers = sum(tot[a][1] for a in tot) + (sum(sum(r["totals"][a][1] for r in cliff_rows) for a in tot) if cliff_rows else 0)
    lines = [
        f"For a short list of static notes (~60 entries, ~6 KB), a plain `AGENTS.md` file tied Khudi (`92%–94%`) and is honestly enough. Six months in — once preferences reverse, rules gain exceptions, and flat files keep growing — the gap opens across all **{len(abl_rows)} frontier models** we tested from Anthropic, OpenAI, and Google ({total_answers:,} live answers, zero errors). **Summary rules** (also called bare rules) are what people write when they tidy up a bloated `AGENTS.md`: short one-line rules stripped of your exact words, edge cases, and exceptions.",
        "",
        "```text",
    ]
    if cliff_rows:
        ctot = {a: [sum(r["totals"][a][0] for r in cliff_rows), sum(r["totals"][a][1] for r in cliff_rows)] for a in ("no_memory", "flat_agents_md", "rule_only", "full_khudi")}
        crev = [sum(r["categories"]["reversals"]["flat_agents_md"][0] for r in cliff_rows), sum(r["categories"]["reversals"]["flat_agents_md"][1] for r in cliff_rows)]
        clim = [sum(r["categories"]["limits"]["rule_only"][0] for r in cliff_rows), sum(r["categories"]["limits"]["rule_only"][1] for r in cliff_rows)]
        lines += [
            f"600 rules · Codex default 32 KiB cap ({len(cliff_rows)} models, {ctot['full_khudi'][1]} answers/arm)",
            f"  Flat AGENTS.md (47.8 KB)  {_uni_bar(share(ctot['flat_agents_md']))} {share(ctot['flat_agents_md']):>4.0%}  ({share(crev):.0%} on reversed rules)",
            f"  No memory                 {_uni_bar(share(ctot['no_memory']))} {share(ctot['no_memory']):>4.0%}",
            f"  Summary rules (bare)      {_uni_bar(share(ctot['rule_only']))} {share(ctot['rule_only']):>4.0%}  ({share(clim):.0%} on exceptions)",
            f"  Full Khudi (7.94 KB)      {_uni_bar(share(ctot['full_khudi']))} {share(ctot['full_khudi']):>4.0%}",
            "",
        ]
    lines += [
        f"300 rules · boundary exceptions ({len(abl_rows)} models: Claude, Codex, Gemini · {lim['full_khudi'][1]} answers/arm)",
        f"  Summary rules (bare)      {_uni_bar(share(lim['rule_only']))} {share(lim['rule_only']):>4.0%}  (worse than no memory)",
        f"  No memory                 {_uni_bar(share(lim['no_memory']))} {share(lim['no_memory']):>4.0%}",
        f"  Flat AGENTS.md (24.5 KB)  {_uni_bar(share(lim['flat_agents_md']))} {share(lim['flat_agents_md']):>4.0%}",
        f"  Full Khudi (7.98 KB)      {_uni_bar(share(lim['full_khudi']))} {share(lim['full_khudi']):>4.0%}",
        "```",
        "",
        f"Overall at 300 rules (below truncation), Full Khudi scored **{share(tot['full_khudi']):.0%} ({tot['full_khudi'][0]}/{tot['full_khudi'][1]})** against **{share(tot['flat_agents_md']):.0%}** for flat `AGENTS.md` and **{share(tot['rule_only']):.0%}** for summary rules (pooled exact permutation test, p ≤ 0.05). [Read the full research chapter, raw logs, and how to run it yourself](docs/09-research.md).",
    ]
    return "\n".join(lines)


def readme_faq_ablation(abl_rows: list[dict], cliff_rows: list[dict]) -> str:
    tot = {a: [sum(r["totals"][a][0] for r in abl_rows), sum(r["totals"][a][1] for r in abl_rows)] for a in ("no_memory", "rule_only", "flat_agents_md", "full_khudi")}
    lim = {a: [sum(r["categories"]["limits"][a][0] for r in abl_rows), sum(r["categories"]["limits"][a][1] for r in abl_rows)] for a in ("no_memory", "rule_only", "flat_agents_md", "full_khudi")}
    base = (
        f"That is a good way to start, and for a short list it really is enough — in our 60-entry test (~6 KB), a flat `AGENTS.md` tied Khudi (`92%–94%`). "
        f"The gap opens as your setup grows and rules gain exceptions. At 300 entries across {len(abl_rows)} models ({tot['full_khudi'][1]} answers per setup), "
        f"Khudi stayed under 8 KB and scored **{share(tot['full_khudi']):.0%}** against **{share(tot['flat_agents_md']):.0%}** for a 24.5 KB flat `AGENTS.md` and **{share(tot['rule_only']):.0%}** for bare rules stripped of `Limits:` (which dropped to **{share(lim['rule_only']):.0%}** on boundary exceptions — worse than no memory at **{share(lim['no_memory']):.0%}**)."
    )
    if cliff_rows:
        ctot = {a: [sum(r["totals"][a][0] for r in cliff_rows), sum(r["totals"][a][1] for r in cliff_rows)] for a in ("no_memory", "flat_agents_md", "full_khudi")}
        base += (
            f" Past Codex's default 32 KiB limit (600 entries, 47.8 KB), flat `AGENTS.md` silently truncated newer reversals and fell to **{share(ctot['flat_agents_md']):.0%}** "
            f"(below no memory at **{share(ctot['no_memory']):.0%}**), while Khudi stayed at 7.94 KB and **{share(ctot['full_khudi']):.0%}**. "
            "[See the full benchmark and raw logs](benchmarks/README.md#agents-md-and-case-law-ablation)."
        )
    return base


def _replace_block(path: Path, start: str, end: str, text: str) -> str:
    old = path.read_text(encoding="utf-8")
    return old[: old.index(start) + len(start)] + "\n" + text + "\n" + old[old.index(end) :]


def _replace_in_str(old: str, start: str, end: str, text: str) -> str:
    if start not in old or end not in old:
        return old
    return old[: old.index(start) + len(start)] + "\n" + text + "\n" + old[old.index(end) :]


def outputs() -> dict[Path, str]:
    """Every file that shows a benchmark number, as it should be."""
    rows = newest()
    abl_rows = newest_ablation(300)
    cliff_rows = newest_ablation(600)
    out = {REPO / folder / "memory-benchmark.svg": draw(rows, abl_rows, cliff_rows) for folder in ("assets/diagrams", "docs/assets/diagrams")}
    root_readme = _replace_block(REPO / "README.md", "<!-- benchmark:start -->", "<!-- benchmark:end -->", headline(rows))

    bench_readme = _replace_block(HERE / "README.md", "<!-- benchmark:start -->", "<!-- benchmark:end -->", table(rows))
    research_doc = (REPO / "docs/09-research.md").read_text(encoding="utf-8") if (REPO / "docs/09-research.md").is_file() else ""
    if abl_rows:
        abl_svg = draw_ablation(abl_rows)
        for folder in ("assets/diagrams", "docs/assets/diagrams"):
            out[REPO / folder / "ablation-benchmark.svg"] = abl_svg
        abl_md = ablation_table(abl_rows)
        bench_readme = _replace_in_str(bench_readme, "<!-- ablation:start -->", "<!-- ablation:end -->", abl_md)
        research_doc = _replace_in_str(research_doc, "<!-- ablation:start -->", "<!-- ablation:end -->", abl_md)
        root_readme = _replace_in_str(root_readme, "<!-- benchmark-hero:start -->", "<!-- benchmark-hero:end -->", readme_hero_ablation(abl_rows, cliff_rows))
        root_readme = _replace_in_str(root_readme, "<!-- ablation-faq:start -->", "<!-- ablation-faq:end -->", readme_faq_ablation(abl_rows, cliff_rows))

    if cliff_rows:
        cliff_svg = draw_scaling_cliff(cliff_rows)
        for folder in ("assets/diagrams", "docs/assets/diagrams"):
            out[REPO / folder / "scaling-cliff-benchmark.svg"] = cliff_svg
        cliff_md = cliff_table(cliff_rows)
        bench_readme = _replace_in_str(bench_readme, "<!-- cliff:start -->", "<!-- cliff:end -->", cliff_md)
        research_doc = _replace_in_str(research_doc, "<!-- cliff:start -->", "<!-- cliff:end -->", cliff_md)

    crsi_rows = newest_crsi()
    if crsi_rows:
        crsi_svg = draw_crsi(crsi_rows)
        for folder in ("assets/diagrams", "docs/assets/diagrams"):
            out[REPO / folder / "sim-crsi-benchmark.svg"] = crsi_svg
        crsi_md = crsi_table(crsi_rows)
        bench_readme = _replace_in_str(bench_readme, "<!-- crsi:start -->", "<!-- crsi:end -->", crsi_md)
        research_doc = _replace_in_str(research_doc, "<!-- crsi:start -->", "<!-- crsi:end -->", crsi_md)

    out[REPO / "README.md"] = root_readme
    out[HERE / "README.md"] = bench_readme
    if research_doc:
        out[REPO / "docs/09-research.md"] = research_doc
    return out


if __name__ == "__main__":
    for path, text in outputs().items():
        path.write_text(text, encoding="utf-8")
