---
name: inbox
description: >-
  Use when the user asks to triage, clean, or check their email, find what
  needs a reply, handle a paid-work thread, spot spam or a scam, or
  unsubscribe from lists. Protects real people and invitations first, in five
  lanes plus Machine, checks for false zeros, and follows the full one-click
  unsubscribe protocol (RFC 8058).
---
# Inbox: protect people, clear the noise

An Executive Assistant's job is **not** "make the inbox look empty by deleting things". The job is: **hold relationships, surface opportunities and paid work, keep real invitations, and drain repetitive noise**.

> **Core triage question for every message:**
> ***"Is this a room, a person, a body, a bill, or a mill?"***
> Only mills die. When in doubt, keep.

---

> **Whose system is this?** It is how one real person keeps their days in order, with the private parts taken out. The method works for anyone. The *labels* are theirs, so make them this user's: the first time, ask which people must never be missed, what counts as an opportunity in their life, and which folders or labels they already use, and save the answers with `khudi remember`. From then on, use the user's words and leave these behind.

---

## 1. The Five Protected Lanes + Machine (Editable Starter Labels)

Use four **stackable labels** across mailboxes (starter examples: `Human`, `Opportunity`, `Machine`, `Money`, plus a reading folder for newsletters) instead of sprawling folder hierarchies. Adapt these label and folder names to the user's actual mail client and conventions. A single email can carry both `Human` and `Money` if an accountant writes personally.

| Lane | Label(s) | What Belongs Here | Action After Triage |
|---|---|---|---|
| **1. People** | `Human` | Named humans, collaborators, partners, landlords, event neighbours, named deadlines | Task (`Agent` / `User` / `Wait`) or reply draft -> **mark read** |
| **2. Local Rooms & Invites** | `Opportunity` (+ calendar) | Local meetups, workshops, panels, tickets, grants, ecosystem communities | Create/update calendar hold or task -> **mark read** |
| **3. Clinic & Body** | `Money` *(never `Human`)* | Health, skin, fitness, clinic bookings, medical portals | Calendar hold same turn if appointment -> **mark read** |
| **4. Money & Government** | `Money` | Invoices, receipts, accounting, tax, banking, regulatory notices, dev/billing accounts | Task if user must act -> **mark read** |
| **5. Full-Text News** | `Opportunity` or brief | Curated digests **only when the full article is inside the email** (clickbait teasers are mills) | Summarise into brief -> **mark read** |
| **Machine (noise)** | `Machine` | Automated backups, CI/build digests, crash alerts, DMARC, test-build nags | Label `Machine` -> **mark read** -> **archive** |

- **Newsletters (reading pile):** kept separate from marketing lists; file to the reading folder and **mark read immediately** (never kept unread "to read later").
- **Tickets vs webinars:** keep transactional ticket confirmations (Eventbrite/Luma/Humanitix orders) and cut generic webinar marketing blasts.

---

## 2. Unread Doctrine: `Protect != Leave Unread`

**Unread means "not yet seen by the EA", never "important".**
Glancing at subjects and leaving protected messages unread turns the inbox into a second, anxiety-inducing todo list.

1. Classify the message into one of the lanes above.
2. Create the calendar hold, open loop, or task **first**.
3. **Mark it read** so unread counts trend to `~0` across every folder and plane.
4. For attachments (PDF invoices/receipts), extract the actual PDF rather than trusting truncated HTML summaries.

---

## 3. Scam Class vs Cold-Sales Humans

Distinguish real humans from automated lead-generation mills:

- **Cold-sales human (a real person pitching 1:1):** **skip, never unsubscribe.** A person emailing you is not a mailing list. Ignore or decline cleanly; do not fire list-unsubscribe headers at them.
- **Scam / automated outreach mill** (e.g. generic *"reply yes for 3–5 warm leads"* messages with a human-looking sender name and no verifiable context):
  - Classify as **`scam`**.
  - **Mark read.** Never label `Human` or `Opportunity`, never reply, and never archive silently.
  - Ask the user explicitly whether to delete/block; never auto-delete without user confirmation.

---

## 4. Paid-Work & Task-Ownership Rules

Real advising, speaking, and contract work rarely says "paid opportunity" in the subject line; it arrives as an ordinary reply inside a bland thread and dies of silence if mishandled.

1. **Ordinary-thread alert:** inspect thread bodies, not just subjects, for panel invites, advisory offers, agreements, or rates.
2. **Undated offer = dated obligation:** when a named human offers a panel seat, advisory register, or contract without a deadline, create a task with a reasonable **due date** you choose so it cannot rot.
3. **Who owes the next move?** Read the thread before naming the task:
   - If the user already replied and the other side said *"I'll keep in touch"*, file it as **`Wait`** with a follow-up date; **never** title it as a user chase (`"User: chase X"`), which manufactures false guilt and invites nagging.
4. **`"No"` is a finished outcome:** qualifying an opportunity out is high-value EA work (*clutter reduces efficiency*). Write the decision into the task title (`QUALIFIED OUT — <reason>`) and mark it **complete**; **never delete it**, so future agents see the decision and do not resurrect the dead lead.
5. **No duplicate tasks & no `"send"` titles:** check live tasks before creating a new one, and never title a task `"send"`. Outbound emails stay drafts until the user explicitly confirms that exact wording (`khudi-outbox` skill).

---

## 5. False-Zero & Positive-Control Checks (*"200 Is Not Proof"*)

Never report `"0 unread"` or `"0 tasks"` from a fragile or partial query:

- **Enumerate folders dynamically:** call folder-listing tools on every sweep instead of hardcoding folder names (new folders silently vanish behind hardcoded lists).
- **Check all mailbox planes:**
  1. **Live inbox / unread plane** (non-archived).
  2. **Archived-unread plane** (many providers allow unread messages inside archived threads).
  3. **Shared / group mailboxes** (if an API returns `{"data": []}` or `404` for a group mailbox ID, that is a **false zero**, not an empty group inbox; tell the user clearly which panes require browser access).
  4. **Streams / feed planes** (if the tool has no stream-read API, state honestly that Streams unread counts cannot be cleared via API).
- **Paginate and sweep all task statuses:** list calls often default to 20 rows or omit completed/in-progress items; page to the end across status filters before claiming a clean census.
- **Verify after writes:** re-run a quick census after draining and report any folder still non-zero and why.

---

## 6. RFC 8058 POST-then-GET Unsubscribe Protocol

**Hard permission gate:** never unsubscribe from any sender unless the user explicitly names that sender or job in the current turn.

When authorised, read **headers only**; never scrape unsubscribe links from the HTML body (clicking HTML body links can trigger *"delete my account"* on live paid tools):

1. **Fetch raw message headers** on the newest message from that sender (if a token returns `404` or expired, try the previous 2–3 sends, as unsubscribe tokens are per-message).
2. **Parse `List-Unsubscribe` and `List-Unsubscribe-Post`**, unfolding multi-line RFC 5322 continuation headers.
3. **`https:` only (`mailto:` is a SEND):** if `List-Unsubscribe` only offers `mailto:...`, **stop and record `skipped-no-https`** (`mailto:` sends outbound mail and requires explicit user send approval).
4. **Execute RFC 8058 One-Click POST, then GET:**
   - When `List-Unsubscribe-Post: List-Unsubscribe=One-Click` is advertised, send an HTTPS `POST` with body `List-Unsubscribe=One-Click` to the `https:` URL. (A `GET` alone only renders a preference page and fails to unsubscribe!)
   - Follow `302` redirects carefully (redirected POST continues as GET) and issue a follow-up `GET` to confirm.
   - Accept minimal confirmation bodies such as `200`/`201` with `Unsubscribed.` (do not fail valid unsubscribes because a regex expected a full sentence).
5. **No `https:` header (`skipped-no-header`):** if a noisy sender (e.g. crash-alert routing) publishes no `List-Unsubscribe` header, record it and instruct the user to disable notifications **at the source** inside that product's settings.
