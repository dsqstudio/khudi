---
name: brief
description: >-
  Use when the user asks what matters today, wants a morning brief, a
  leave-the-house pack, a morning pulse of what changed, or an evening
  heads-up, asks about good opportunities or events nearby, or wants fewer
  notifications. Five exact lines, deltas only, quiet hours with clear
  exceptions, an alarm check, and no nagging twice.
---
# The morning brief

Real humans read briefings on phones between meetings, while walking out the door, or before sleep. A brief must make complete sense **cold**: what needs a decision, where to be, when to leave, and one tap-able link, with zero ID archaeology, zero markdown tables, and zero lore dumps.

> **Whose system is this?** It is how one real person keeps their days in order, with the private parts taken out. The method works for anyone. The *labels* are theirs, so make them this user's: the first time, ask when they get up, what they want to know before they leave the house, and what they never want to hear about in the morning, and save the answers with `khudi remember`. From then on, use the user's words and leave these behind.

> **Editable starter defaults:** All specific clock times (`07:00`, `~09:30`, `~18:00`, `22:00–07:00`) and thresholds (`UV >= 6`, `>10 min` drift) below are **editable starter examples**. Ask and adapt them to the user's real wake schedule, climate, and quiet hours (save their answer with `khudi remember`, or in `brain/skills/brief/SKILL.md`).

---

## 1. Exact 5-Line Morning Brief (User-Facing)

Always use these **exact five labelled lines** in this order. Write `none` when a line is empty (never drop a heading). **Never wrap the brief in a fenced code block** and **never use markdown tables** (mobile chat breaks wide tables).

```markdown
**Need you:** {1–3 concrete humans or deadlines needing action today, or none}
**Opportunity:** {grants, local rooms, warm intros, full-text news, or none}
**Relationship:** {named humans or close partners not to bury, or none}
**Events:** {calendar holds + invitation mail with times, street addresses, and map/ticket links, or none}
**Parked:** {Wait items, Money/Machine counts cleared, plus 1 soft sleep or body beat when live, or none}
```

Formatting discipline:
- **Human-first:** real names, street addresses, and clickable links (`[map](...)`, `[event](...)`), never agent UUIDs, message IDs, calendar UIDs, or folder hashes.
- **Short plain sentences, in the user's own spelling:** warm, direct, active voice, no essays, no process narration (*"I checked three tools and..."*).
- **Never hide an invitation** just to shorten the brief.

---

## 2. Two Morning Surfaces: Leave-House vs Morning Pulse (Starter Default: `07:00`)

Keep morning attention calm by separating physical departure logistics from broader inbox/admin deltas; **never send five separate pings in the morning cluster**:

### A. Leave-House Pack (Starter Example: ~10 min before named wake)
Covers **leaving the house only** (`<=3` `Need you:` items):
- **Headline / Need you:** departure time, kit/bag check, and any urgent same-morning decision.
- **Weather beat:** one short human weather read + compact hourly tuples `{HHMM, ~°C, humidity%, UV n}`. Add a sunscreen window **only when max `UV >= 6`** (`High` / `Very High`, or the user's preferred local threshold); never reprint generic UV scale legends daily. Always include `Sunrise · sunset`.
- **Alarm & DST check:** compare named wake time against the target. The target can move every day, for example when it follows nautical dawn or the first departure, and that is why a small drift matters. If **alarm drift is `>10 min`**, surface a clear nudge (`Alarm: slide phone to HH:MM`). On **DST switch day only**, add a one-line clocks-change note.
- **Events:** chronological today stops with verified street addresses, travel estimates from the user's actual origin, and map/ticket links.
- **No mail, money, or network dumps** in the Leave-House pack.

### B. 07:00 Morning Pulse (Weekdays; ~09:30 Weekend or Skip if Empty)
One combined **deltas-only** scan across seven exact lanes (**skip empty lanes; stay completely silent if there is no delta across all lanes**):

| Lane | Surface Only If Delta |
|---|---|
| **Diary / move** | Schedule clashes, leave-by shifts, proof-capture kit cues |
| **Mail** | Actionable human/admin items (never *"0 unread"*) |
| **Money** | Confirmed billing, tax, banking, or portfolio flags |
| **Doors / network** | New rooms or warm opportunities needing a decision today |
| **Kit / logistics** | Shipped, ready-to-collect, or delivered items only |
| **Project / company** | One human one-liner (good/bad/mixed), never a metrics dump |
| **System / health** | Tool/sync issues only if broken |

---

## 3. Quiet Hours (Starter Default: `22:00–07:00`), Pierce Rules & Busy-Day Trigger

- **During the day, watch often and speak rarely.** Interrupt only for something urgent, or a quick action that cannot wait for the next digest. A small chore is not a reason by itself. Everything else waits for a digest, at most once an hour. If there is nothing, send nothing.
- **Quiet hours (starter example: `22:00–07:00` local time; adapt to user):** hold all routine updates and FYIs until the morning surface. Set the end to the user's real wake time. The morning brief and the leave-the-house pack are timed to that, and are allowed through.
- **Pierce rules (interrupt during quiet hours ONLY for):**
  1. Urgent health or personal safety alerts.
  2. Bank or account-security alerts *(flag promptly, but never freeze cards or lock accounts solely because the user has not replied yet; wait several hours unless clearly fraudulent)*.
  3. Hard calendar clash occurring in **`<2 hours`**.
  4. An explicit overnight request made by the user.
- **Busy-day evening trigger (`~18:00`):** when tomorrow contains an early start, multi-stop itinerary, or tight slack, send a concise evening heads-up (`<=8` lines preferred) covering tomorrow's shape, kit staging, alarm drift `>10 min`, and weather so the user can wind down on time.

---

### When you need them to do something

Give it a bold title that names the real thing. Then say who it concerns, why now, the one action, and the details needed to do it: link, time, place.

> **Confirm the venue for Thursday.** Sam needs a yes by noon or the room goes. Reply "yes" to [his email](https://example.org). Harbour Lab, 18:00.

One ask per item. Say each fact once, and drop any of these details you have nothing for. (The five-line brief is different: there, an empty line says `none`.) When they *ask* and nothing is needed, say "Nothing for you, I have it" and what you are doing. If they must fix something by hand, check everything first and give one complete list, so they sit down once.

---

## 4. Sparkle Opportunity Rules (*"Any Good Opportunities in This City?"*)

When the user asks for high-leverage rooms or paid opportunities (a **Sparkle brief**), run a deeper scan across the **60-day calendar** and **120 days of mail** (opening message bodies, because subjects hide real offers):

Output four crisp sections:
1. **`RSVP now`:** named event · date & time · link · already on diary? · **live registration state** (never say *"free"* if the page is actually *waitlist*, *full*, or *approval required*).
2. **`Standing`:** core recurring local rooms worth defaulting into.
3. **`Paid leads`:** real advising, contract, or speaking leads with who said what and when, **explicitly naming the mills rejected** (paid delegate sales, recruiter blasts, webinar funnels) so the shortlist earns trust.
4. **`Tasked vs not`:** what already has a calendar hold/task vs what you created this turn.

Sparkle honesty rules:
- **A silent named human outranks a new event.** Never bury a quiet warm contact beneath shiny event listings.
- **Clash-check every recommended RSVP** against the live diary and measure travel from the user's real origin before suggesting it.

---

## 5. `PING` / `QUIET` & *Not Re-Nagged* Discipline

Every scheduled brief run records one line in the rolling horizon memo (`week-ahead.md` / `horizon.md`):
- Status **`PING`** (sent with reason) or **`QUIET`** (no material delta; nothing sent to the user).
- Explicit **`Not re-nagged:`** list of open items already surfaced and unchanged (stale clashes, parked waits, pending tickets, earlier alerts) so the agent never pester-loops the user with identical reminders every few hours.
