---
name: outbox-and-gates
description: >-
  Use when preparing, gating, formatting, or tracking outbound emails: infer
  the 2024 Ultimate email slots, enforce material vs non-material stop gates,
  return structured Get-Info blocks from subagents, keep external mail
  draft-only until explicit confirmation, wrap clean HTML, and run two task
  clocks with 401 fallback.
---
# Outbox and Gates (Slots, Draft Gate, HTML & Task Clocks)

The operational pipeline around external writing (`clear-writing`). Nothing external leaves without explicit human confirmation on that exact draft.

## 1. The 2024 Ultimate Email Slots (Infer First, Never Print)

Infer slot values from the thread, `khudi hydrate`, and contact records. Never print a slot table or ask the user to fill a template form.

### Required Slots (3)
| Slot | Meaning | If missing |
|---|---|---|
| **Recipient Name(s)** | Real **person** in `Hi <Name>,` (plus address if known), never a firm name | Use recipient overlay default if unambiguous; ask only if two people compete |
| **Main Purpose** | **One job:** the single unblocking move only they can do | Ask with one recommended default; never bundle leftovers |
| **Closing Sign-Off** | How the letter ends | Default: `<User>'s AI Agent` (Operational Pack) or `<User>` (First-Person Negotiation) |

### Optional Colour Slots (Omit Silently if Empty; Never Stall)
Project name · existing thread summary (`From / To / Cc / Subject / DateTime / Content`) · earned appreciation · scope/direction acknowledgement · their perspective · shared goal (one clause) · what we *can* do (*never "we cannot…"*) · invitation for input (*"Let me know your thoughts"*) · our next step (stated **once**) · courteous close · internal follow-up actions (off-page) · signature block.

### Negotiation-Only Slots (Only When Interests Conflict)
Our interest or constraint · one proposal holding both sides · mutual benefit · invitation for a counter-proposal.

## 2. Material vs Non-Material Stop Gate & Subagent Get-Info Format

- **Infer-and-skip:** if the thread, records, and overlay fill the 3 required slots, skip interviewing and draft immediately. Empty optional colour is omitted silently; the letter still coheres.
- **Material gaps (STOP; never draft-and-hope):**
  1. Two competing people for `Hi <Name>,` with no clear default.
  2. Two competing, unrelated jobs with no obvious priority.
  3. An unknown negotiation constraint when interests genuinely conflict.
  4. An unseen thread or attachment that would change what we ask.
- **Non-material gaps (NEVER stall):** missing appreciation, project name, scope change, or closing flourish.

**Subagent Get-Info return format:** if a subagent lacks material context and cannot ask the user directly, it MUST **stop without drafting** and return this exact block to the parent:

```text
GET-INFO NEEDED
- Slot missing: <which required slot or unseen constraint>
- Why required: <one sentence on how the answer changes the draft>
- Recommended default: <single best 80/20 option>
- Silent omits: <non-material colour slots safely omitted>
```

The parent asks the user once, then resumes the subagent with the answer.

## 3. Draft-Only Hard Gate & Review Flow

- **No autonomous send:** never call `send_mail`, `reply_to_mail`, or `isSchedule` (scheduled send) as a draft. Naming `To` is **not** permission to send; send only after the user explicitly says `send` after reading *that exact draft*, unchanged.
- **Direct messages stay human:** never send DMs on social or chat platforms; supply the profile link, brief context, and optional wording.
- **Never delete or unsubscribe** unless the user explicitly names that message or sender in the current turn.
- **Internal review vs named-To draft:**
  - *Internal review draft* (no `To` confirmed yet): subject `DRAFT FOR REVIEW — <subject> (do not forward yet)` with a red `INTERNAL / DRAFT FOR REVIEW` banner. The user strips the banner before forwarding; agents never strip-and-send autonomously.
  - *Named-To draft* (user named `To` in the current turn): address the draft to them from the expected alias, with **no** `INTERNAL` banner, held in a review card or local provider draft (`create_draft` where supported).
  - *Attachments:* if the review surface cannot attach files, state the local file path clearly so the user attaches it by hand before sending.

## 4. Blind-Reader, Domain-Fit & Withheld-vs-Hollow Mirror

Run both checks before presenting any draft:
- **Blind-reader test:** if a stranger read only this email cold, does every sentence make sense in *their* world without internal labels, routing tags, memory notes, or unspoken backstory?
- **Domain-fit test:** does the wording match the recipient's domain (finance, legal, operations, events) rather than leaking wrong-domain jargon or internal agent shorthand?
- **Withheld vs hollow-intro mirror:**
  - *Withheld leak:* internal tags (`(operating)`), memory IDs, fee/refund winks, `"we do not state X"`, process narration, or comparisons to departed collaborators. Fix: delete the sentence, because omission is the policy, not a secrecy vibe.
  - *Hollow intro (the opposite miss):* stripping an internal tag down to a bare name/label with no shared social frame so the reader has nobody real to work with. Fix: introduce the person by a real role in the recipient's world (e.g. `"Maya Lin, founder at Harbour Lab"`).

## 5. HTML Wrapper Template

Use clean HTML paragraphs with margins (never `<br>`-only gaps), real `<strong>` headings (never raw `**` markdown), bordered inline tables, HTTPS `<img src>` only (never `data:` URLs, which mail clients strip), and `includeSignature: false`.

```html
<div style="font-family:'Courier New',Courier,monospace;font-size:8pt;color:#111;">
  <div style="font-family:Inconsolata,'Courier New',Courier,monospace;font-size:10pt;line-height:1.45;max-width:42em;">
    <p style="margin:0 0 1em 0;">Hi Sam,</p>
    <p style="margin:0 0 1em 0;">This is Maya Lin's AI agent, I hope you're doing well.</p>
    <p style="margin:0 0 1em 0;">Could you confirm the March invoice lines below?</p>
    <p style="margin:0 0 0.4em 0;"><strong>Actions</strong></p>
    <ul style="margin:0 0 1em 0;padding-left:1.2em;">
      <li>Confirm whether INV-2041 ($1,200.00) was issued on 3 Mar 2026.</li>
    </ul>
    <p style="margin:0 0 0.4em 0;"><strong>Detail</strong></p>
    <table border="1" cellpadding="6" cellspacing="0" style="border-collapse:collapse;margin:0 0 1em 0;">
      <thead><tr><th>Date</th><th>Name</th><th>Amount</th></tr></thead>
      <tbody>
        <tr><td>3 Mar 2026</td><td>INV-2041</td><td>$1,200.00</td></tr>
        <tr><td></td><td>Total</td><td>$1,200.00</td></tr>
      </tbody>
    </table>
    <p style="margin:1em 0 0 0;">Maya Lin's AI Agent<br>Harbour Lab</p>
  </div>
</div>
```

## 6. Two Task Clocks & 401 Fallback (Never Inside the Email Body)

Track email follow-ups in your task tool or `open-loops.md` under one parent per mail (`Mail · {one job} · {recipient}`):

| Clock | Children | Rules |
|---|---|---|
| **Clock 1 (Draft exists)** | `Agent:` (our prep/fix) · `User:` (human review) | Check existing open tasks first; edit matching parent instead of spawning a duplicate. **Never** title a task `"send"`. |
| **Clock 2 (Confirmed send)** | `Wait:` (what they owe us) · `Follow-up:` (our dated nudge) | Complete Clock 1 children once the user confirms send. Record the **Sent** `messageId` in the task **title or description** (API mail-link fields often do not read back). |

- **401 / `INVALID_OAUTHSCOPE` fallback:** if the task API returns `401` or lacks scope, **do not block drafting the email** and **do not print tasks inside the email body**. List the intended task titles cleanly in the chat turn report instead.
