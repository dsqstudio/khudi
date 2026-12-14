---
name: calendar
description: >-
  Use when the user plans their week, has a clash, adds an event, or says they
  are waiting on something or must not forget it. Exact calendar title
  prefixes, five verdicts for a clash, the strict states of open-loops.md, and
  week-ahead.md for the next days and the month.
---
# Calendar, open loops, and the week ahead

Calendars hold **time commitments**; `open-loops.md` holds **unfinished make-it-happen items**; `week-ahead.md` grounds **physical reality** (`±4 days` and `±1 month`). Keep all three crisp, consistent, and free of invented status clutter.

---

> **Whose system is this?** It is how one real person keeps their days in order, with the private parts taken out. The method works for anyone. The *labels* are theirs, so make them this user's: the first time, ask how they mark something as movable or only a maybe, and what they call the things they are chasing or still have to buy, and save the answers with `khudi remember`. From then on, use the user's words and leave these behind.
>
> The nine statuses in `open-loops.md` are the exception. Khudi reads them by name, so keep those and say them to the user in plain words.

---

## 1. Calendar Title Prefixes (Editable Starter Examples)

Use clean, consistent title prefixes so any scan reads accurately at a glance. Treat the exact labels below (such as `Hustle:` or legacy `DASH:`) as **editable starter examples**: ask and adapt to the user's real calendar conventions before renaming existing events:

| Prefix | Diary Meaning | When to Use |
|---|---|---|
| *(no prefix)* | Busy (default) | Firm commitments, meetings, appointments, booked sessions. **Never add `MUST:`** to titles |
| `FREE:` | Free signal | Optional or informational block that does not block bookings |
| `TENTATIVE:` | Soft / maybe hold | Optional community rooms (*go if it feels like it*); set calendar transparency to free when supported |
| `DONE:` | Completed cue | Closed milestone or completed hold kept for audit trail |
| `WAIT:` / `WAITLIST:` | Not a seat yet | Waitlisted room requiring a claim-my-spot confirmation |
| `Hustle:` | Busy, movable | Deep-work or flexible block that can shift if needed |

Hard calendar rules:
- **An offered time is not a meeting.** Until the other person says yes, call it a hold. Never plan anything around it as if it were confirmed.
- **Before you remove anything, name it back.** Give the exact title and date and wait for a yes. Two events with similar names are easy to confuse.
- **Never title a live hold `DECLINED`.** A titled block still paints a busy bar and looks booked. On a true decline, **delete your own hold** or **ICS-decline** the invitation. The user saying "I'm not going" is the yes for that one event, once you have named it back.
- **Do not invent legacy/internal prefixes** (such as `DASH:`) on new holds.
- **Verify `transparency` writes:** some CalDAV/calendar APIs silently ignore or revert `"1"` (free) writes back to `"0"` (opaque/busy). Read back after writing; for a `TENTATIVE:` room overlapping a booked call, start the tentative block after the call if needed so the call stays unambiguous.

---

## 2. The Five Clash Verdicts

Evaluate every calendar overlap with one of five deterministic verdicts rather than panicking or silently deleting events:

1. **`keep_both`:** a priority booked call (e.g. customer/mentor slot) overlaps another block; **never delete the call**, keep both holds, and note that the user steps out for those minutes.
2. **`hard`:** two firm, non-step-out holds collide; surface immediately to the user so they choose which to keep or move.
3. **`wrap`:** an all-day or multi-day travel/stay block containing shorter timed events inside it (valid wrapper, not a clash).
4. **`clone`:** the same booking mirrored across two connected calendars under slightly different titles (deduplicate visually; do not alert as a clash).
5. **`fix`:** a broken diary state (e.g. a `DECLINED` title still sitting on the calendar, an expired hold, or an orphaned duplicate) that needs cleanup.

---

## 3. Open-Loops State Machine (`open-loops.md`)

Capture every flying errand, ticket, dispatch, diary hold, and external wait in `open-loops.md` **in the same turn** it arises so context switches never drop it.

### Exact Valid Statuses (Zero Invented Verbs)
Use **only** these nine statuses:

| Status | Meaning |
|---|---|
| `TICKETS` | Event tickets or registrations to purchase/claim |
| `HUNT` | Active search, outreach, or multi-step target milestone |
| `SHOOT` | Post-room or project proof/photo capture still pending |
| `BUY` | Approved physical item, kit, or supply purchase |
| `DIARY` | Calendar hold, reschedule, or RSVP confirmation needed |
| `SEND` | Outbound form, letter, or submission awaiting send/dispatch |
| `WAIT` | Blocked on an external reply, delivery, or future date (dated so it cannot rot) |
| `DONE` | Completed and verified (never silently deleted; reasoning preserved) |
| `QUALIFIED OUT` | Explicitly declined or closed as not worth pursuing (reason written into title/note so future runs never resurrect it) |

**Strict rejection rule:** **never invent statuses such as `BOOK` or `PARK`.** Use `TICKETS` or `DIARY` for bookings, and `WAIT` for parked items awaiting a future trigger or external reply.

### Open-Loops Operating Rules
- **Action vs waiting:** actively surface open `TICKETS`, `HUNT`, `SHOOT`, `BUY`, `DIARY`, and `SEND` loops at check-ins; keep `WAIT` visible in the ledger **without daily re-nagging** before its due date.
- **Unpaid stays open:** an item awaiting payment or confirmation remains open until the receipt/confirmation actually lands.
- **Never delete closed decisions:** mark `DONE` or `QUALIFIED OUT` with the source/decision note so future sessions respect the call.

---

## 4. Week-Ahead & Horizon Hygiene (`week-ahead.md`)

Before giving any travel, leave-by, packing, or scheduling advice:

1. **Read `today −4` through `today +4`** (plus skim **`±1 month`** to stack upcoming wins or pickups onto today's trip, and check any fixed programme end date).
2. **Physical grounding (`body vs bag` & `vehicle vs body`):** never assume keys, chargers, equipment, or a vehicle are with the user unless confirmed in the log or schedule. Verify where the user actually woke up or is currently located.
   - **If the person and their bag are in different places,** getting to the bag is the first line of the plan.
   - **If the car is in for service,** plan without one until pickup is confirmed.
   - **If nothing proves it came along, do not mention it.** Never say "bring your charger" if it may be at home.
   - If you cannot tell where they slept or how they travel, ask once.
3. **Measure, do not guess:** calculate real travel time and distance from the user's current origin before stating a leave-by time, and bundle `<=15 min` on-route errands to lighten tomorrow.
4. **Prune stale pivots:** when updating the rolling horizon memo, add dated material twists (`travel without kit`, `cancelled hold`, `changed sleep location`) and prune resolved entries older than `~14 days`.
