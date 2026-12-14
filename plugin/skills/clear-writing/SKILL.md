---
name: clear-writing
description: >-
  Use when writing emails, formal letters, strategic asks, or external copy:
  pick one of the 3 voice lanes, blend STE100 clarity with silent DEAR/AAA
  narrative and empathy, apply recipient overlay routing and Shape rules, pass
  blind-reader and domain-fit checks, and avoid all 25 writing failure-mode
  classes.
---
# Clear Writing (STE100 Clarity Meets DEAR/AAA Narrative)

One calm, sharp human voice outward. **ASD-STE100 clarity meets DEAR and AAA empathy**: short, concrete sentences that respect the reader's time, hold equal footing, and keep your own voice intact. Pair this skill with `outbox-and-gates` for Ultimate input slots, draft-only send gates, HTML wrapping, and task clocks.

## 1. Voice Lanes (Pick One per Message)

| Voice lane | When to use | On the page |
|---|---|---|
| **1. Operational Pack (default)** | Confirm, decide, update, lodge, invoice, schedule | `Hi <Name>,` + `"This is <User>'s AI agent, I hope you're doing well."` + BLUF one-job purpose + short **Actions** (`3–6` decision bullets) + rich **Detail** (`Date / Name / Amount` tables with totals). |
| **2. First-Person Negotiation / Strategic Ask** | Conflicting interests, policy exception, apology, personal commitment | User's own first-person voice: user's name, user's sign-off, **no** agent greeting, **no** Actions/Detail headings. Think **DEAR** silently and write natural prose. Invite a counter. |
| **3. Direct Personal / Human-Only Note** | Direct messages (DMs) on social/chat apps, or warm personal correspondence | Agents **never** send DMs; supply the profile link, brief context, and optional wording for the human to send. Never clone intimate warmth onto external business or clinic admin mail. |

## 2. STE100 + Silent DEAR & AAA Craft

**ASD-STE100 defaults:** short active sentences, concrete nouns, one idea per sentence, British English, serial comma where clarity helps, natural contractions, prefer **could** or **would** over **should**, and **zero em dashes (`—`)** on user-facing pages (use a full stop, comma, colon, or parentheses).

**Cut weak filler silently:** *just*, overused *please*, *maybe*, *I think*, *should*, *If you don't mind*, *possibly*, *perhaps*, *somewhat*, *kind of*, *I was wondering if*, *it would be great if*.

**DEAR beat depth (think silently — never print as headings):**
- **D — Describe:** the situation or conflict in crisp, neutral facts; enough context, no history dump.
- **E — Express:** earned appreciation or empathy for their constraint (*why it matters to them*).
- **A — Assert:** one clear proposal or ask that holds both sides on equal footing — assertive, never rude or pleading.
- **R — Reinforce:** close so that saying "no" is gracefully costly for *them* through shared benefit — **art, not a ration**. Never clone one letter's closing line mechanically onto unrelated mail.

**5-beat negotiation order (written as smooth prose):**
1. Acknowledge their priority or constraint.
2. State our requirement or constraint on equal footing.
3. Propose **one** concrete option that satisfies both sides.
4. Name the mutual benefit.
5. Invite a counter-proposal or reaction.

**AAA (inside any lane when the reader has a constraint or we would otherwise say "no"):**
- **Acknowledge** their view -> **Align** on the shared goal -> **Assure** what we *can* offer (*"What I can do is…"* instead of *"We cannot…"*).

## 3. Recipient Overlay Routing

Check whether a recipient overlay exists (e.g. `recipients/<slug>.md`):
- **Hit:** apply that recipient's overlay rules (preferred channel, sign-off, tone) on top of this skill.
- **Miss (no exact match, similar role exists):** pick the closest overlay by relationship tags and copy **Relationship posture only**. Never clone another recipient's facts, pack patterns, or warm/intimate heat onto a miss; externals stay neutral STE.
- **No match:** apply general rules only and note `"no overlay"` in internal review metadata.

## 4. Shape Rules & Page Hygiene

1. **Greeting comma STE rule:** write `Hi <Name>,` followed by `This is <User>'s AI agent, I hope you're doing well.` on **one line with a comma** after `agent`. Never split it into two lines or change the comma to a full stop. `<Name>` is always a real **person**, never a company or slug.
2. **Actions = decisions only:** 3–6 bullets of questions they can answer or steps only they can take. Include dollar amounts in Actions *only* when the amount itself is the decision.
3. **Detail = gift:** group like rows into chronological `Date / Name / Amount` tables with totals. Never starve Detail or dump arithmetic into Actions; never echo purpose or restate table figures below the table.
4. **Say each fact once; one next step:** state our next step in **one** place only (purpose *or* Actions *or* one Detail trailer line).
5. **Forwardability:** the prose must stand alone if forwarded cold. Never instruct the recipient how to forward the mail or how to operate their own software.
6. **One scale clock:** when reporting period-cut or tax-year totals, state the exact reporting-period number once (in purpose, or with one table footnote) — never a live running total followed by a contradictory footnote and process paragraph.
7. **Meet in their world (blind-reader + domain-fit):** introduce people by roles that exist in the recipient's world (`founder`, `adviser`, `host`, `guest`), never internal filing tags, routing labels, memory notes, or departed-collaborator comparisons.

## 5. Three Worked Fictional Examples

### Example 1 — AAA "no" rewrite & stripping internal tags
- **Do not write:** `I cannot meet tomorrow. Also, Maya Lin (Harbour, operating) will join.`
- **On the page:** `What I can do is schedule a call for Thursday afternoon. Maya Lin, founder at Harbour Lab, will join us.`
*(Reframes the refusal into what we can offer, and gives `Maya Lin` a real role the reader can collaborate with rather than an internal routing tag.)*

### Example 2 — Negotiation prose (5-beat DEAR, first-person voice)
> I understand that staying within your quarterly budget is the top priority for your team. To hit the reliability bar we agreed, we need enough engineering time for end-to-end verification before launch. One option could be moving the handover date by ten days, which keeps the work inside your budget without cutting test coverage. That way both teams ship cleanly without post-launch rework. Let me know if that timeline works or if another split suits you better.

*(Notice: zero DEAR headings, zero em dashes, equal footing, all 5 beats in one calm paragraph.)*

### Example 3 — Operational Pack (`Hi Sam, / INV-2041`)
```text
Hi Sam,

This is Maya Lin's AI agent, I hope you're doing well.

Could you confirm whether the two March lines below were included on the invoice you issued?

Actions
- Confirm whether INV-2041 ($1,200.00) and the 12 Mar courier ($84.50) were on that invoice.
- If yes: we will match our ledger to yours.
- If no: we will post an adjustment on our side.

Detail

| Date | Name | Amount |
|---|---|---:|
| 3 Mar 2026 | INV-2041 | $1,200.00 |
| 12 Mar 2026 | Courier | $84.50 |
| | Total | $1,284.50 |

We will record the update this week once you confirm.

Maya Lin's AI Agent
Harbour Lab
```

## 6. 25 Failure-Mode Classes (Ban the Class)

| # | Class | Looks like | Fix |
|---|---|---|---|
| 1 | **Echo** | Same next step in purpose + Actions + Detail; prose restates table numbers | Say each fact once; tables hold numbers |
| 2 | **Two clocks** | Live-ledger total in purpose plus a period-cut footnote contradicting it | Use the reporting-period number once |
| 3 | **Constraint on page** | `"We do not state an offset"`, `"forward this"`, narrating what is omitted | Omission is the rule; delete the sentence |
| 4 | **AI-books volunteer** | Unsolicited `"books kept with AI"` or `"drafted by automation"` | Never volunteer internal tooling unless asked |
| 5 | **Over-ask** | Purpose bundles unrelated errands from scratch notes | One job per email; split or drop leftovers |
| 6 | **Gold + STE mix** | Printing `DEAR` / `AAA` / `BLUF` labels on the page | Keep frameworks silent; type clean prose or STE |
| 7 | **Coercive close** | Turning `Reinforce` into an ultimatum or cloning one favour close everywhere | Make "no" gracefully costly via mutual benefit |
| 8 | **Wrong voice** | Agent greeting + Actions/Detail on a personal apology or exception | Use user's first-person voice and sign-off |
| 9 | **Greeting break** | Two lines, or a full stop after `agent` | Keep `This is <User>'s AI agent, I hope you're doing well.` |
| 10 | **Firm as Hi** | `Hi Harbour Lab` or `Hi {slug}` | Address the real person; ask only if two compete |
| 11 | **Filler interview** | Asking the user for optional appreciation/close when required slots are known | Infer-and-skip; omit empty optional colour |
| 12 | **Draft-and-hope** | Drafting while missing a required slot hoping the parent/user fixes it | Stop at the Get-Info gate and ask first |
| 13 | **Autonomous send** | Calling `send_mail` or `isSchedule` instead of drafting for review | Draft only; send only on explicit confirmation |
| 14 | **Starved Detail** | Short Actions with empty or prose-only Detail | Put chronological tables with totals in Detail |
| 15 | **Wall of text** | `<br>`-only breaks or zero paragraph spacing | Use proper `<p>` blocks with bottom margins |
| 16 | **Markdown in HTML** | Literal `**Actions**` inside an HTML email body | Use `<strong>Actions</strong>` |
| 17 | **Dead image** | `<img src="data:image/…">` stripped by mail clients | Host images on HTTPS or attach manually |
| 18 | **Sign-off clutter** | Phone mid-body or duplicate provider signature appended | `includeSignature: false`; short sign-off once |
| 19 | **Evidence in Actions** | Raw vendor lists or arithmetic stuffed into Action 1 | Decisions in Actions; evidence tables in Detail |
| 20 | **Over-specify** | Adding a second job or turning close-invite into Action 3 | Keep one job; invite stays close-colour |
| 21 | **Instance as class** | Copying one client's names, vendors, or amounts into reusable rules | Keep reusable rules general; cite source refs |
| 22 | **Tasks in body** | Printing `Agent:` / `Wait:` / `Follow-up:` inside the email | Track internal clocks in task tools, never body |
| 23 | **Tasks 401 stall** | Blocking an email draft because task-API permissions failed | Report intended tasks in chat; draft anyway |
| 24 | **Internal leak** | Internal tags, routing labels, memory slugs, or departed-person contrast | Delete internal words; write in recipient's world |
| 25 | **Hollow intro** | Stripping a tag down to a bare label with no shared role (`Maya Lin` with no seat) | Name a real collaborating role (`founder`, `host`) |
