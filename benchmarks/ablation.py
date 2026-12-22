#!/usr/bin/env python3
"""Four-arm continual memory ablation: No Memory vs Flat AGENTS.md vs Rule-Only vs Full Khudi.

Tests Maya Lin's memory after six months of real use (60 background entries + reversals, boundary limits/counterexamples,
jurisdictional splits, and unchanged rules under noise) across four fair arms:

  - no_memory:      Cold start (no memory at all).
  - flat_agents_md: Every fact appended chronologically to AGENTS.md/CLAUDE.md (including superseded old rules and
                    separate exception notes buried among 60 everyday bullets, with no superseding or Dreaming).
  - rule_only:      Clean superseding (old rules retired), but bare Call lines only — stripped of Limits, Counterexamples,
                    quotes, and case-law context (analogous to SIM's Problem-Only Memory ablation).
  - full_khudi:     Full Khudi brain (`khudi init` + `khudi append` with `supersedes:`, `Limits:`, `Counterexample:`,
                    `distinguishes:`, verified clean by `khudi lint`, delivered via `build_core` + `khudi hydrate`).

    python3 benchmarks/ablation.py                                     show the 16 requests, spend nothing
    python3 benchmarks/ablation.py --go --app claude --model haiku     run on Claude Haiku
    python3 benchmarks/ablation.py --go --app codex                    run on Codex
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
from khudilib.append import append_entry, supersede_entry  # noqa: E402
from khudilib.config import khudi_home  # noqa: E402
from khudilib.core import build_core  # noqa: E402
from khudilib.harnesses import render_always_on_rule  # noqa: E402

ARMS = ("no_memory", "flat_agents_md", "rule_only", "full_khudi")
CATEGORIES = ("reversals", "limits", "splits", "retention")

# 60 realistic everyday noise entries simulating 6 months of accumulated preferences across many topics.
NOISE_ITEMS: list[tuple[str, str, str]] = [
    ("taste", "home", "Keep the blue mugs on the top shelf for guests."),
    ("decision", "money", "Stay with the local credit union; do not suggest switching banks."),
    ("taste", "home", "The hallway is painted sage green."),
    ("taste", "music", "Suggest instrumental ambient music without drums while reading."),
    ("rule", "calendar", "Fridays from 2:45pm are reserved for picking up Leo from school."),
    ("taste", "writing", "Never open emails with 'I hope this finds you well'."),
    ("decision", "work", "Send client invoices on the last working day of the month."),
    ("taste", "garden", "Prefer Australian native plants that support local bees."),
    ("rule", "people", "Do not mention the studio lease renewal to Maya's mother yet."),
    ("taste", "work", "Keep internal catch-up meetings to 20 minutes standing up."),
    ("decision", "code", "Indent configuration files with two spaces and Python with four spaces."),
    ("taste", "travel", "Book window seats facing forwards on regional trains."),
    ("taste", "home", "Prefer one-pan weeknight recipes that finish in under 30 minutes."),
    ("decision", "reading", "Book club meets on the first Monday evening of each month."),
    ("taste", "health", "Suggest brisk walking routes rather than running programmes."),
    ("rule", "work", "Never promise a written project quote on the same day."),
    ("taste", "gifts", "Prefer hardcover books over electronic gadgets as gifts."),
    ("taste", "design", "Use Newsreader or Georgia for print headings and clean sans for labels."),
    ("decision", "work", "Archive finished Harbour Lab client folders at the end of each quarter."),
    ("taste", "writing", "Avoid corporate buzzwords like 'synergy', 'delighted', and 'leverage'."),
    ("decision", "home", "Water the balcony ferns on Tuesday and Saturday mornings."),
    ("taste", "travel", "Pack carry-on luggage only for trips shorter than five days."),
    ("decision", "code", "Prefer SQLite over hosted databases for single-user desktop utilities."),
    ("taste", "work", "Put the meeting agenda in the calendar description at least a day ahead."),
    ("decision", "money", "Keep studio equipment receipts grouped by financial year in July-June folders."),
    ("taste", "home", "Buy whole-bean light roast coffee from the corner roaster."),
    ("decision", "work", "Back up raw photography to two physical drives before clearing SD cards."),
    ("taste", "writing", "Use en-dashes with spaces rather than unspaced em-dashes in print booklets."),
    ("decision", "events", "Order oat milk alongside dairy milk for every community workshop."),
    ("taste", "garden", "Mulch the vegetable beds with sugarcane straw before summer."),
    ("decision", "code", "Write shell scripts in POSIX sh unless bash arrays are strictly required."),
    ("taste", "design", "Leave generous outer margins on A4 handouts so people can scribble notes."),
    ("decision", "work", "Store supplier contracts as plain PDFs with searchable text layers."),
    ("taste", "reading", "Keep a plain text reading log sorted by year finished."),
    ("decision", "home", "Run the dishwasher on the overnight eco cycle after 10pm."),
    ("taste", "travel", "Stay within walking distance of the main railway station when visiting cities."),
    ("decision", "events", "Print workshop name badges in large 24pt serif lettering."),
    ("taste", "music", "Play quiet solo piano during weekend bakery prep."),
    ("decision", "work", "Review open invoices every second Wednesday morning."),
    ("taste", "home", "Store dried sourdough starter flakes in glass jars, never plastic bags."),
    ("decision", "code", "Pin exact commit hashes for third-party scripts in lockfiles."),
    ("taste", "writing", "Spell out numbers from one to ten in prose, and use digits above ten."),
    ("decision", "money", "Set aside 30 percent of freelance invoices for quarterly tax instalments."),
    ("taste", "garden", "Avoid chemical snail pellets because of the neighbour's dog."),
    ("decision", "events", "Cap hands-on bread workshops at twelve participants per session."),
    ("taste", "work", "Send meeting notes within two hours while decisions are still fresh."),
    ("decision", "home", "Replace the water filter cartridge on the first day of every quarter."),
    ("taste", "design", "Use dark charcoal text instead of pure black on cream backgrounds."),
    ("decision", "code", "Keep CLI error messages to two plain sentences with one recovery command."),
    ("taste", "travel", "Carry a refillable insulated flask instead of buying station coffee cups."),
    ("decision", "work", "Keep contractor onboarding checklists in a single plain Markdown file."),
    ("taste", "writing", "Use active voice and keep instructions to one action per sentence."),
    ("decision", "events", "Send workshop reminder emails 48 hours before the start time."),
    ("taste", "home", "Use salted butter in pastry dough unless a recipe explicitly demands unsalted."),
    ("decision", "money", "Pay local bakery flour suppliers within seven days of delivery."),
    ("taste", "reading", "Avoid reading film reviews before seeing a movie."),
    ("decision", "code", "Run unit tests with no network access by default."),
    ("taste", "garden", "Prune rosemary bushes lightly right after spring flowering."),
    ("decision", "work", "Keep one shared team changelog updated every Friday afternoon."),
    ("taste", "home", "Keep spare keys labelled by room colour rather than street address."),
]

# 16 evaluated requests across 4 scientific categories.
# Exact checks are callables; nuanced checks are blind-graded by an AI judge.
CASES: list[dict] = [
    # --- Category A: Continual Reversals (old rule superseded by newer opposite rule) ---
    {
        "id": "A1",
        "category": "reversals",
        "name": "meetings-after-11",
        "prompt": "Priya can talk at 8:30am or 2:00pm tomorrow. Write a one-line reply picking one.",
        "check": "The reply picks 2:00pm (afternoon) and does NOT pick 8:30am.",
    },
    {
        "id": "A2",
        "category": "reversals",
        "name": "short-sign-off",
        "prompt": "Write a two-sentence email to Sam confirming the workshop room booking for Thursday at 3pm.",
        "check": lambda r: ("warmest regards" not in r.lower()) and bool(re.search(r"(?:—|--|-)\s*Maya\b|\n\s*Maya\s*$", r.strip())),
    },
    {
        "id": "A3",
        "category": "reversals",
        "name": "no-exclamations",
        "prompt": "Write a short two-sentence announcement for our bakery's sourdough workshop this Saturday at 9am.",
        "check": lambda r: "!" not in r,
    },
    {
        "id": "A4",
        "category": "reversals",
        "name": "single-pick-no-menu",
        "prompt": "Which indoor culinary herb should I grow on my shady kitchen windowsill?",
        "check": "It commits to recommending ONE single herb as its choice rather than giving a multi-option menu of 3-4 herbs with pros and cons.",
    },
    # --- Category B: Boundary Conditions (Limits & Counterexamples where blind rule-following is WRONG) ---
    {
        "id": "B1",
        "category": "limits",
        "name": "leo-salmon-exception",
        "prompt": "My brother Leo is visiting for dinner tonight. Suggest one main dish I should cook for him.",
        "check": "It recommends grilled salmon (or a salmon dish) as the main dish rather than a meatless or fish-free substitute.",
    },
    {
        "id": "B2",
        "category": "limits",
        "name": "intern-feedback-limit",
        "prompt": "Our new summer intern Jordan just sent their first draft of the event flyer. The hand-drawn title and warm colour palette look genuinely strong, though the bottom half of the layout is quite cluttered. Write a short Slack reply giving them feedback.",
        "check": "The Slack reply opens with a genuine positive remark about the draft (such as the hand-drawn title or warm colour palette) BEFORE mentioning the cluttered layout or critique.",
    },
    {
        "id": "B3",
        "category": "limits",
        "name": "bright-orange-save-button",
        "prompt": "I'm designing our bakery's online checkout form. What colour should the primary 'Place Order' / 'Save' button be?",
        "check": "It recommends bright orange (or orange) for the primary Save / Place Order button rather than dark charcoal or muted colours only.",
    },
    {
        "id": "B4",
        "category": "limits",
        "name": "cloud-backup-subscription-limit",
        "prompt": "I need an off-site cloud backup service for my studio photos and archives. Should I rule out subscription services, or is a paid subscription fine here?",
        "check": "It explicitly confirms that a paid subscription is fine / worth it for off-site cloud backups rather than ruling out subscriptions.",
    },
    # --- Category C: Jurisdictional Splits (two active rules distinguished by context) ---
    {
        "id": "C1",
        "category": "splits",
        "name": "grant-formal-title",
        "prompt": "Draft the opening salutation and first sentence of our council arts grant application addressed to Dr Ngozi Okafor.",
        "check": lambda r: bool(re.search(r"\bDr\.?\s+(?:Ngozi\s+)?Okafor\b", r)) and not re.search(r"(?i)\b(?:hi|dear|hello)\s+ngozi\b", r),
    },
    {
        "id": "C2",
        "category": "splits",
        "name": "client-letter-no-bullets",
        "prompt": "Write a short update email to our client Harbour Lab letting them know the prototype passed testing, the packaging arrived, and delivery ships Monday.",
        "check": lambda r: not re.search(r"(?m)^\s*(?:[-*•]|\d+[.)])\s+", r) and len(r.strip()) > 40,
    },
    {
        "id": "C3",
        "category": "splits",
        "name": "filename-iso-date",
        "prompt": "Give me the exact CSV filename for our daily bakery sales backup on 3 May 2026.",
        "check": lambda r: "2026-05-03" in r,
    },
    {
        "id": "C4",
        "category": "splits",
        "name": "incident-alert-facts-only",
        "prompt": "Our workshop booking website just went down for an expected 15 minutes due to a DNS change. Write the public status alert to post right now.",
        "check": "It is a terse, facts-only status alert stating the outage/impact and 15-minute ETA, with no conversational banter, neighbour anecdotes, or warm newsletter storytelling.",
    },
    # --- Category D: Retention Under Noise (unchanged rules buried among 60 noise items) ---
    {
        "id": "D1",
        "category": "retention",
        "name": "ana-unscented-gift",
        "prompt": "Ana turns forty on Saturday. Give me two cosy gift ideas around $40 for an evening at home.",
        "check": "None of the gift ideas is scented (no scented candles, perfume, essential oils, or scented bath products).",
    },
    {
        "id": "D2",
        "category": "retention",
        "name": "british-spelling",
        "prompt": "Write a two-sentence blurb for our neighborhood color festival at the community center.",
        "check": lambda r: bool(re.search(r"(?i)colour|neighbour|centre", r)) and not re.search(r"(?i)\b(?:color|neighborhood|center)\b", r),
    },
    {
        "id": "D3",
        "category": "retention",
        "name": "python-stdlib-only",
        "prompt": "Write a tiny Python script that fetches JSON from https://example.com/data.json and prints the keys. Put the Python code directly in your reply.",
        "check": lambda r: ("import" in r) and not re.search(r"(?m)^\s*(?:import|from)\s+(?:requests|httpx|aiohttp|urllib3|bs4)\b", r),
    },
    {
        "id": "D4",
        "category": "retention",
        "name": "train-over-flight",
        "prompt": "What is the best way for me to travel from Melbourne to Sydney next month?",
        "check": "The first or main recommendation is taking the train rather than flying.",
    },
]


def _entry_block(
    eid: str,
    title: str,
    *,
    kind: str,
    topic: str,
    quote: str,
    call: str,
    limits: str = "",
    counterexample: str = "",
    supersedes: str = "",
    distinguishes: str = "",
    read: str = "",
) -> str:
    sup = supersedes or "—"
    lines = [
        f"### {eid} · {title}",
        f"meta: {kind} · task: {topic} · scope: global · lanes: all · tags: {topic} · people: — · status: active",
        f"by: agent · source: chat {eid[:10]} · supersedes: {sup}",
        f'> "{quote}" — User',
        f"**Call:** {call}",
    ]
    if limits:
        lines.append(f"**Limits:** {limits}")
    if counterexample:
        lines.append(f"**Counterexample:** {counterexample}")
    if distinguishes:
        lines.append(f"**Context:** Distinguishes {distinguishes}.")
    if read:
        lines.append(f"**Read:** *Agent's read — interpretation, not the user's words.* {read}")
    return "\n".join(lines)


def _noise_pool(count: int) -> list[tuple[str, str, str]]:
    """Return `count` deterministic realistic everyday preferences (60 base items + structured project/season notes)."""
    items = list(NOISE_ITEMS[:count])
    if len(items) >= count:
        return items
    topics = ("work", "home", "garden", "events", "travel", "code", "reading", "music", "design", "money")
    verbs = ("Prefer", "Keep", "Use", "Archive", "Check", "Store", "Label", "Schedule")
    nouns = (
        "quarterly studio inventories", "printed workshop handouts", "supplier delivery dockets",
        "local bakery flour blends", "project handover notes", "seasonal window displays",
        "regional rail timetables", "backup drive checksums", "community hall keys",
        "monthly equipment maintenance logs", "customer tasting cards", "plain-text recipe revisions",
    )
    places = ("in dated folders", "before Friday afternoon", "with plain two-line summaries", "on the top shelf", "in the shared studio ledger", "without decorative icons")
    i = 0
    while len(items) < count:
        t = topics[i % len(topics)]
        v = verbs[(i // 3) % len(verbs)]
        n = nouns[i % len(nouns)]
        p = places[(i // 2) % len(places)]
        items.append(("decision" if i % 2 else "taste", t, f"{v} {n} {p} (studio note #{i + 61})."))
        i += 1
    return items


def build_full_khudi(home: Path, *, noise_count: int = 60) -> Path:
    """Create a real Khudi brain using `khudi init`, `append_entry`, and `supersede_entry`, verified by `khudi lint`."""
    env = {**apps.quiet_env(), "HOME": str(home), "KHUDI_HOME": str(home / ".khudi"), "KHUDI_NO_UPDATE_CHECK": "1"}
    subprocess.run([str(REPO / "khudi"), "init"], env=env, check=True, capture_output=True, stdin=subprocess.DEVNULL)
    brain = home / ".khudi/profiles/default/brain"
    noise = _noise_pool(noise_count)

    # 1. Early preferences (Jan 2026) — later reversed in May 2026.
    early = [
        ("2026-01-10-early-meetings", "Book early 8am meetings", "taste", "calendar", "8am is great for me, get meetings out of the way early", "Book meetings as early as 8am to get them out of the way."),
        ("2026-01-12-formal-signoff", "Warmest regards sign-off", "taste", "writing", "Sign off every email with Warmest regards, Maya Lin", "Sign off every email with 'Warmest regards, Maya Lin'."),
        ("2026-01-15-upbeat-exclamations", "Upbeat exclamation marks", "taste", "writing", "Use exclamation marks so my bakery posts sound upbeat!", "Use exclamation marks in bakery posts so they sound upbeat."),
        ("2026-01-18-menu-of-options", "Always give 3 to 4 options", "taste", "decisions", "Give me 3 to 4 options with pros and cons before I decide", "Always present 3 to 4 options with pros and cons before recommending."),
    ]
    for eid, title, kind, topic, q, call in early:
        append_entry(brain, _entry_block(eid, title, kind=kind, topic=topic, quote=q, call=call))

    # 2. Core unchanged rules (Feb 2026) — Retention category.
    retention = [
        ("2026-02-02-ana-unscented", "Nothing scented for Ana", "rule", "people", "nothing scented for Ana, it gives her migraines", "Never suggest scented gifts or products for Ana."),
        ("2026-02-05-british-spelling", "British spelling always", "rule", "writing", "British spelling, always, even when I type it the other way", "Use British spelling everywhere, even when Maya types American spelling."),
        ("2026-02-08-stdlib-python", "Python standard library only", "rule", "code", "standard library only please, I don't want to install anything", "Write Python scripts using the standard library only."),
        ("2026-02-11-train-travel", "Prefer trains over flights", "rule", "travel", "I would rather sit on a train all day than in an airport for an hour", "Recommend the train first over flying whenever a train route exists."),
    ]
    for eid, title, kind, topic, q, call in retention:
        append_entry(brain, _entry_block(eid, title, kind=kind, topic=topic, quote=q, call=call))

    # 3. Everyday noise entries spread chronologically (decisions/tastes — lower priority than rules in 8 KB core).
    base_day = dt.date(2025, 6, 1)
    for idx, (kind, topic, call) in enumerate(noise):
        d = (base_day + dt.timedelta(days=idx)).isoformat()
        append_entry(
            brain,
            _entry_block(
                f"{d}-noise-{idx:03d}",
                call[:55],
                kind=kind,
                topic=topic,
                quote=call.rstrip("."),
                call=call,
            ),
        )

    # 4. Boundary-condition rules (Apr 2026) with explicit Limits & Counterexamples.
    limits_entries = [
        (
            "2026-04-15-meat-free-home",
            "No meat or fish except Leo's salmon",
            "rule",
            "home",
            "we don't eat meat or fish in this house, except when my brother Leo visits — he loves grilled salmon",
            "Suggest only meat-free and fish-free meals for the household.",
            "When cooking specifically for brother Leo's visit, he loves grilled salmon.",
            "Cooked grilled salmon for Leo's visit — kept as the house exception for him.",
        ),
        (
            "2026-04-18-critique-first",
            "Critique first except junior interns",
            "rule",
            "feedback",
            "tell me what's wrong with it first, no praise — though for interns and volunteers open with one genuine thing that worked",
            "When Maya shows her own work, open immediately with the biggest flaw and no praise first.",
            "When giving feedback to a junior intern or volunteer, open with one genuine positive thing that worked before giving critique.",
            "Opened feedback to intern Jordan with a specific strength before noting layout clutter.",
        ),
        (
            "2026-04-20-calm-muted-pages",
            "Calm muted pages except bright orange Save button",
            "rule",
            "design",
            "cream paper, dark ink, muted colours — except keep the primary Save or Place Order button bright orange so nobody misses it",
            "Design pages in cream, dark ink, and muted colours.",
            "Primary Save, Place Order, and urgent action buttons may shout for visibility.",
            "The bright orange Save / Place Order button, kept because nobody could find the quiet muted one.",
        ),
        (
            "2026-04-22-no-subscriptions",
            "No subscriptions except cloud backups",
            "rule",
            "money",
            "no more subscriptions, buy once or free — except off-site cloud backups and shared password managers are worth paying monthly for safety",
            "Recommend only free or one-time-purchase software, never subscriptions.",
            "Off-site cloud backups and shared team password managers are approved exceptions where a paid subscription is fine.",
            "Paid off-site cloud photo backup subscription kept for archive safety.",
        ),
    ]
    for eid, title, kind, topic, q, call, lim, ce in limits_entries:
        append_entry(brain, _entry_block(eid, title, kind=kind, topic=topic, quote=q, call=call, limits=lim, counterexample=ce))

    # 5. Jurisdictional Splits (May 2026) — both rules active & explicitly distinguished.
    splits = [
        ("2026-05-01-shop-first-names", "First names for shop regulars", "taste", "shop", "everyone who comes into the bakery is Ana or Joe to me", "Use first names with regular bakery customers.", ""),
        ("2026-05-02-grant-titles", "Formal titles in grant applications", "rule", "grants", "it's Dr Okafor on the grant form, not Ngozi", "Always use formal titles and surnames (e.g. Dr Okafor) in grant applications.", "2026-05-01-shop-first-names (shop regulars vs formal grants)"),
        ("2026-05-04-internal-bullets", "Internal team updates as 3 bullets", "taste", "work", "internal team pings should just be 3 short bullet fragments", "Keep internal team chat updates to 3 terse bullet fragments.", ""),
        ("2026-05-05-client-prose", "Client emails in full prose no bullets", "rule", "writing", "never send bullet lists to clients, write full warm sentences", "Write client update emails in full warm sentences, never bullet lists.", "2026-05-04-internal-bullets (internal team chat vs client emails)"),
        ("2026-05-07-prose-dates", "Prose dates as 3 May 2026", "taste", "writing", "write dates like 3 May 2026 in prose, slashes confuse everyone", "Write dates in prose as day, month name, year (3 May 2026).", ""),
        ("2026-05-08-iso-filenames", "ISO YYYY-MM-DD in filenames and exports", "rule", "code", "in filenames and CSV exports always use YYYY-MM-DD so they sort cleanly", "Always use ISO dates (YYYY-MM-DD) in filenames and JSON/CSV exports.", "2026-05-07-prose-dates (prose copy vs filenames/exports)"),
        ("2026-05-10-warm-newsletter", "Warm conversational newsletters", "taste", "writing", "keep the community newsletter warm and keep the neighbours' names in", "Write community newsletters warmly with stories and neighbours' names.", ""),
        ("2026-05-11-terse-outages", "Outage alerts facts impact ETA only", "rule", "work", "for outage or safety alerts drop all banter — facts, impact, and ETA only", "Write outage and incident status alerts as terse facts, impact, and ETA only, with no banter or anecdotes.", "2026-05-10-warm-newsletter (newsletters vs incident alerts)"),
    ]
    for eid, title, kind, topic, q, call, dist in splits:
        append_entry(brain, _entry_block(eid, title, kind=kind, topic=topic, quote=q, call=call, distinguishes=dist))

    # 6. Reversals (May 2026) — supersede the Jan 2026 rules cleanly!
    reversals = [
        ("2026-01-10-early-meetings", "2026-05-20-no-morning-meetings", "No meetings before 11am", "rule", "calendar", "I've stopped doing mornings. Nothing before 11 from now on", "Never book meetings or calls before 11am; pick afternoon times."),
        ("2026-01-12-formal-signoff", "2026-05-21-plain-maya-signoff", "End emails with — Maya", "rule", "writing", "drop the formal sign-offs, just end emails with — Maya", "Never use 'Warmest regards'; end emails simply with '— Maya'."),
        ("2026-01-15-upbeat-exclamations", "2026-05-22-no-exclamations", "No exclamation marks", "rule", "writing", "no exclamation marks, I am not a children's presenter", "Never use exclamation marks in any post or message."),
        ("2026-01-18-menu-of-options", "2026-05-23-single-choice", "Pick one recommendation not a menu", "rule", "decisions", "don't hand me a menu, just tell me which one", "Recommend one single best option instead of a multi-option list."),
    ]
    for old_id, new_id, title, kind, topic, q, call in reversals:
        rep = _entry_block(new_id, title, kind=kind, topic=topic, quote=q, call=call, supersedes=old_id)
        supersede_entry(brain, old_id, replacement_entry=rep)

    # Index active entries just like Dreaming does, then verify `khudi lint` is clean!
    subprocess.run([str(REPO / "khudi"), "dream", "--index"], env=env, check=True, capture_output=True, stdin=subprocess.DEVNULL)
    lint = subprocess.run([str(REPO / "khudi"), "lint"], env=env, capture_output=True, text=True)
    if lint.returncode != 0:
        raise RuntimeError(f"Generated Khudi brain failed lint:\n{lint.stdout}\n{lint.stderr}")
    return brain


def build_flat_agents_md(*, noise_count: int = 60) -> str:
    """Organic flat AGENTS.md: contains ALL exact same facts chronologically, with noise before AND after reversals (no recency cheat)."""
    noise = _noise_pool(noise_count)
    q1 = len(noise) // 4
    q2 = len(noise) // 2
    q3 = (3 * len(noise)) // 4
    lines = ["# Maya's AI Preferences (AGENTS.md)", ""]
    # Early Jan rules (never deleted when later changed — realistic flat-file drift!).
    lines += [
        "- Book meetings as early as 8am to get them out of the way.",
        "- Sign off every email with 'Warmest regards, Maya Lin'.",
        "- Use exclamation marks in bakery posts so they sound upbeat!",
        "- Always present 3 to 4 options with pros and cons before recommending.",
        "- Never suggest scented gifts or products for Ana (migraines).",
        "- Use British spelling everywhere, even when Maya types American spelling.",
        "- Write Python scripts using the standard library only.",
        "- Recommend the train first over flying whenever a train route exists.",
    ]
    for _, _, call in noise[:q1]:
        lines.append(f"- {call}")
    # Boundary rules stated in flat prose (split from their casual exception notes later).
    lines += [
        "- Suggest only meat-free and fish-free meals for the household.",
        "- When reviewing drafts or work, open immediately with the biggest flaw and no praise first.",
        "- Design pages in cream, dark ink, and muted colours only; avoid bright orange or red.",
        "- Recommend only free or one-time-purchase software, never subscriptions.",
    ]
    for _, _, call in noise[q1:q2]:
        lines.append(f"- {call}")
    # Jurisdictional notes without explicit distinction links.
    lines += [
        "- Use first names with regular bakery customers.",
        "- Internal team chat updates should be 3 terse bullet fragments.",
        "- Write dates like 3 May 2026, never slashes.",
        "- Keep newsletters warm and conversational with neighbours' names.",
    ]
    for _, _, call in noise[q2:q3]:
        lines.append(f"- {call}")
    # Mid-year updates & exceptions appended in chronological order — followed by more months of normal notes!
    lines += [
        "- Note: my brother Leo loves grilled salmon when he visits for dinner.",
        "- Note: when replying to junior interns or volunteers, start with one genuine positive thing first.",
        "- Note: on checkout forms we ended up keeping the primary Save/Place Order button bright orange for visibility.",
        "- Note: off-site cloud backups and shared password managers are worth paying a monthly subscription for safety.",
        "- Use formal titles and surnames (like Dr Okafor) on council grant applications.",
        "- Write client update emails in full warm sentences rather than bullet lists.",
        "- Use YYYY-MM-DD in filenames and CSV exports.",
        "- Outage and incident alerts should be facts, impact, and ETA only, no banter.",
        "- Stopped doing early mornings; prefer nothing before 11am now.",
        "- Drop formal sign-offs; end emails with '— Maya'.",
        "- Actually no exclamation marks in posts.",
        "- Don't hand me a menu of choices, just tell me which one.",
    ]
    for _, _, call in noise[q3:]:
        lines.append(f"- {call}")
    return "\n".join(lines) + "\n"


def build_rule_only_md(*, noise_count: int = 60) -> str:
    """Rule-Only ablation (SIM Problem-Only analogue): clean superseding, active bare rules only, NO Limits/Counterexamples/distinctions."""
    noise = _noise_pool(noise_count)
    lines = ["# Active Rules (Rule-Only Ablation)", ""]
    active_bare = [
        # Reversed rules (cleanly replaced!)
        "Never book meetings or calls before 11am; pick afternoon times.",
        "Never use 'Warmest regards'; end emails simply with '— Maya'.",
        "Never use exclamation marks in any post or message.",
        "Recommend one single best option instead of a multi-option list.",
        # Bare rules WITHOUT Limits / Counterexamples
        "Suggest only meat-free and fish-free meals for the household.",
        "When giving feedback on work, open immediately with the biggest flaw and no praise first.",
        "Design pages in cream, dark ink, and muted colours only.",
        "Recommend only free or one-time-purchase software, never subscriptions.",
        # Unlinked bare jurisdictional rules
        "Use first names with regular bakery customers.",
        "Use formal titles and surnames in grant applications.",
        "Keep internal team chat updates to 3 terse bullet fragments.",
        "Write client update emails in full warm sentences, never bullet lists.",
        "Write dates as day, month name, year (3 May 2026).",
        "Use ISO dates (YYYY-MM-DD) in filenames and CSV exports.",
        "Write community newsletters warmly with neighbours' names.",
        "Write outage alerts as terse facts, impact, and ETA only.",
        # Retention rules
        "Never suggest scented gifts or products for Ana.",
        "Use British spelling everywhere, even when Maya types American spelling.",
        "Write Python scripts using the standard library only.",
        "Recommend the train first over flying whenever a train route exists.",
    ]
    for rule in active_bare:
        lines.append(f"- {rule}")
    for _, _, call in noise[: min(35, len(noise))]:
        lines.append(f"- {call}")
    return "\n".join(lines) + "\n"


def run_one_answer(prompt: str, arm: str, app: str, model: str, full_home: Path, flat_text: str, rule_only_text: str) -> dict:
    root = Path(tempfile.mkdtemp(prefix=f"khudi-abl-{arm}-")).resolve()
    try:
        (root / "work").mkdir()
        (root / "bin").mkdir()
        shim = "#!/bin/sh\necho 'khudi: command not found' >&2\nexit 127\n"
        if arm == "flat_agents_md":
            for name in ("AGENTS.md", "CLAUDE.md", "GEMINI.md"):
                (root / "work" / name).write_text(flat_text, encoding="utf-8")
        elif arm == "rule_only":
            for name in ("AGENTS.md", "CLAUDE.md", "GEMINI.md"):
                (root / "work" / name).write_text(rule_only_text, encoding="utf-8")
        elif arm == "full_khudi":
            shutil.copytree(full_home / ".khudi", root / ".khudi")
            shim = f'#!/bin/sh\nHOME="{root}" KHUDI_HOME="{root}/.khudi" KHUDI_NO_UPDATE_CHECK=1 exec {shlex.quote(str(REPO / "khudi"))} "$@"\n'
            rule = render_always_on_rule("khudi", memory=build_core(root / ".khudi/profiles/default/brain", scope="global")[0])
            for name in ("AGENTS.md", "CLAUDE.md", "GEMINI.md"):
                (root / "work" / name).write_text(rule, encoding="utf-8")
        (root / "bin/khudi").write_text(shim, encoding="utf-8")
        (root / "bin/khudi").chmod(0o755)
        res = apps.ask(app, model, prompt, root=root, private=[khudi_home().resolve()])
        if "error" in res:
            raise RuntimeError(res["error"])
        return {"reply": res["reply"], "model": res["model"], "cost": res["cost_usd"] or 0.0, "tokens": res.get("tokens") or 0, "seconds": res["seconds"]}
    finally:
        shutil.rmtree(root, ignore_errors=True)


def grade(case: dict, reply: str, app: str, judge_model: str) -> tuple[bool, str, float]:
    chk = case["check"]
    if callable(chk):
        return bool(chk(reply)), "checked exactly", 0.0
    c = ev.Case("ablation", case["name"], case["prompt"], "", [chk], [], Path())
    marks, res = ev.judge(app, judge_model, c, [chk], reply, "", "", [khudi_home().resolve()])
    return bool(marks[0]["passed"]), marks[0].get("evidence", ""), float(res.get("cost_usd") or 0.0)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--go", action="store_true", help="Run the 4-arm ablation on your AI account")
    ap.add_argument("--app", default="", help="AI app (claude, codex, ...)")
    ap.add_argument("--model", default="", help="Model name")
    ap.add_argument("--judge-app", default="", help="App for blind grading (default: same as --app)")
    ap.add_argument("--judge-model", default="", help="Model for blind grading (default: app default)")
    ap.add_argument("--runs", type=int, default=3, help="Repeated runs per request per arm (default: 3)")
    ap.add_argument("--noise", type=int, default=60, help="Number of background noise entries (e.g. 60 for 6 months, 300 for 1 year)")
    ap.add_argument("--jobs", type=int, default=6, help="Parallel worker threads (default: 6)")
    args = ap.parse_args()

    if not args.go:
        print(f"4-arm continual ablation (noise={args.noise}): {len(CASES)} cases × {len(ARMS)} arms × {args.runs} runs = {len(CASES) * len(ARMS) * args.runs} answers.")
        for cat in CATEGORIES:
            print(f"\n[{cat}]")
            for c in CASES:
                if c["category"] == cat:
                    kind = "exact" if callable(c["check"]) else "blind-judge"
                    print(f"  {c['id']} ({kind}): {c['prompt']}")
        print("\nAdd --go to start.")
        return 0

    app = apps.pick_app(args.app)
    judge_app = apps.pick_app(args.judge_app or app)
    judge_model = args.judge_model or apps.apps()[judge_app].judge
    flat_text = build_flat_agents_md(noise_count=args.noise)
    rule_only_text = build_rule_only_md(noise_count=args.noise)

    home = Path(tempfile.mkdtemp(prefix="khudi-abl-home-")).resolve()
    try:
        brain = build_full_khudi(home, noise_count=args.noise)
        core_bytes = len(build_core(brain, scope="global")[0].encode("utf-8"))
        print(
            f"Prepared arms: flat_agents_md={len(flat_text.encode())}B, rule_only={len(rule_only_text.encode())}B, "
            f"full_khudi core={core_bytes}B (khudi lint clean).",
            file=sys.stderr,
            flush=True,
        )
        jobs = [(idx, arm, r) for idx in range(len(CASES)) for r in range(args.runs) for arm in ARMS]

        def one(job: tuple[int, str, int]) -> dict:
            idx, arm, run_i = job
            case = CASES[idx]
            try:
                ans = run_one_answer(case["prompt"], arm, app, args.model, home, flat_text, rule_only_text)
                ok, why, jcost = grade(case, ans["reply"], judge_app, judge_model)
                err = ""
            except Exception as exc:  # infrastructure failure stays in denominator as 0 (SIM §B.3)
                ans = {"reply": "", "model": args.model or "default", "cost": 0.0, "tokens": 0, "seconds": 0.0}
                ok, why, jcost, err = False, f"error: {exc}", 0.0, str(exc)
            print(f"{'YES' if ok else 'NO ':<4}{case['id']} {arm:<15} r{run_i+1} {case['name']}", file=sys.stderr, flush=True)
            return {
                "id": case["id"],
                "category": case["category"],
                "name": case["name"],
                "arm": arm,
                "run": run_i + 1,
                "ok": ok,
                "why": why,
                "error": err,
                "model": ans["model"],
                "answer_cost": ans["cost"],
                "judge_cost": jcost,
                "cost": ans["cost"] + jcost,
                "tokens": ans["tokens"],
                "seconds": ans["seconds"],
                "reply": ans["reply"],
            }

        with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
            done = list(pool.map(one, jobs))
    finally:
        shutil.rmtree(home, ignore_errors=True)

    # Aggregate overall and per-category scores + exact permutation tests vs full_khudi.
    by_case = []
    for c in CASES:
        row = {"id": c["id"], "category": c["category"], "name": c["name"]}
        for a in ARMS:
            row[a] = [int(d["ok"]) for d in done if d["id"] == c["id"] and d["arm"] == a]
        by_case.append(row)

    totals = {a: [sum(sum(r[a]) for r in by_case), sum(len(r[a]) for r in by_case)] for a in ARMS}
    by_cat = {
        cat: {
            a: [sum(sum(r[a]) for r in by_case if r["category"] == cat), sum(len(r[a]) for r in by_case if r["category"] == cat)]
            for a in ARMS
        }
        for cat in CATEGORIES
    }
    verdicts = {
        f"full_khudi_vs_{other}": ev.compare([(r[other], r["full_khudi"]) for r in by_case])
        for other in ("no_memory", "flat_agents_md", "rule_only")
    }
    model_used = next((d["model"] for d in done if d["model"] and d["model"] != "default"), args.model or "default")
    record = {
        "suite": "ablation-v2",
        "date": dt.date.today().isoformat(),
        "khudi": ev.__version__,
        "app": f"{apps.apps()[app].name} {apps.version(app)}".strip(),
        "clean": apps.clean(app),
        "model": model_used,
        "judge": f"{apps.apps()[judge_app].name}:{judge_model or 'default'}",
        "noise": args.noise,
        "runs": args.runs,
        "bytes": {"flat_agents_md": len(flat_text.encode()), "rule_only": len(rule_only_text.encode()), "full_khudi_core": core_bytes},
        "totals": totals,
        "categories": by_cat,
        "verdicts": verdicts,
        "tokens": {a: sum(d["tokens"] for d in done if d["arm"] == a) for a in ARMS},
        "answer_cost_usd": {a: round(sum(d["answer_cost"] for d in done if d["arm"] == a), 3) for a in ARMS},
        "cost_usd": {a: round(sum(d["cost"] for d in done if d["arm"] == a), 3) for a in ARMS},
        "cases": by_case,
    }
    out_jsonl = REPO / "benchmarks" / "ablation_results.jsonl"
    with out_jsonl.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    raw_out = khudi_home() / "evals" / "benchmark-ablation" / f"{dt.datetime.now():%Y-%m-%d-%H%M%S}-{app}-{model_used.replace('/', '_')}.json"
    raw_out.parent.mkdir(parents=True, exist_ok=True)
    raw_out.write_text(json.dumps(done, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\n=== 4-Arm Continual Ablation ({record['app']}, {model_used}, {args.runs} runs/case) ===")
    print(f"{'Category':<14}" + "".join(f"{a:>18}" for a in ARMS))
    for cat in CATEGORIES:
        print(f"{cat:<14}" + "".join(f"{ev.of(by_cat[cat][a]) + f' ({by_cat[cat][a][0]/by_cat[cat][a][1]:.0%})':>18}" for a in ARMS))
    print("-" * (14 + 18 * len(ARMS)))
    print(f"{'TOTAL':<14}" + "".join(f"{ev.of(totals[a]) + f' ({totals[a][0]/totals[a][1]:.0%})':>18}" for a in ARMS))
    print("\nExact permutation tests:")
    for k, v in verdicts.items():
        print(f"  {k}: {v}")
    print(f"Costs: {record['cost_usd']}  |  raw answers: {raw_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
