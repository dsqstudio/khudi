---
name: outbox
description: >-
  Use before any email goes out, and to track replies. Keeps it a draft until
  the user approves that exact text, checks that it can stand alone for its
  reader, gives clean HTML, finds the follow-up work it creates, and follows up
  on time without chasing.
---
# Outbox: nothing leaves without a yes

## State of mind

A sent message cannot be taken back, and it carries the user's name. So everything here is slow in one place only, the moment before sending, and quick everywhere else. Work out what you can. Ask only what would change the message. `khudi-write`, in the `writing` layer, is for the wording: it works out what the message needs, and when to stop and ask.

## 1. The gate

- **Draft only.** Never call a send, reply, or schedule action *as a way to draft*. A scheduled send is a send. Save a draft if the mail app can hold one, and otherwise show the full message in the chat. Naming the recipient is not permission to send. Permission is the user saying "send" after reading *this exact text*. If one word changes, ask again. Once they have said it, send that text unchanged.
- **Direct messages are theirs to send.** Give them the link to the person, a line of context, and wording if they want it.
- **Never delete or unsubscribe** unless the user named that message or sender just now.
- **If nobody has been named yet,** make the subject `DRAFT FOR REVIEW: <subject> (do not forward yet)` and put a red `DRAFT FOR REVIEW` line at the top, so it cannot be forwarded by accident. Once the user names the person, make that draft without it. On a draft that still carries the banner, the user takes it off, not you.
- **A new version is a new draft,** beside the old one. Discard a draft only when the user names it.
- **Attachments you cannot add:** say exactly where the file is, so that they can attach it.

## 2. Two checks before you show it

**Would a stranger understand it?** Read it as someone who knows nothing but this message. Every sentence has to make sense in *their* world. Watch for two opposite mistakes:
- *Something leaked:* a private label, a file name, a comment such as "we are not mentioning the refund". Delete it.
- *Something went hollow:* you removed a label, and now a person has a name but no role. Say who they are to this reader.

**Are these the reader's words?** An accountant, a lawyer, and an event host each have their own vocabulary. Use theirs, not yours.

## 3. If it has to be HTML

Use real paragraphs with space between them, real bold, and simple tables with borders. Link images over HTTPS, because mail apps strip pasted ones. Turn off the app's automatic signature if you wrote one. Keep the user's usual font. If you do not know it, use a plain one:

```html
<div style="font-family:Arial,Helvetica,sans-serif;font-size:11pt;line-height:1.5;color:#111;max-width:42em;">
  <p style="margin:0 0 1em 0;">Hi Sam,</p>
  <p style="margin:0 0 1em 0;">Could you check the March lines below against your last invoice?</p>
  <p style="margin:0 0 0.4em 0;"><strong>Actions</strong></p>
  <ul style="margin:0 0 1em 0;padding-left:1.2em;">
    <li>Tell me which line, if any, was not on it.</li>
    <li>Give me the date you would like it paid.</li>
    <li>Say whether future couriers can go on the same invoice.</li>
  </ul>
  <p style="margin:0 0 0.4em 0;"><strong>Detail</strong></p>
  <table border="1" cellpadding="6" cellspacing="0" style="border-collapse:collapse;margin:0 0 1em 0;">
    <tr><th>Date</th><th>Name</th><th>Amount</th></tr>
    <tr><td>3 Mar 2026</td><td>INV-2041</td><td>$1,200.00</td></tr>
    <tr><td>12 Mar 2026</td><td>Courier</td><td>$84.50</td></tr>
    <tr><td></td><td>Total</td><td>$1,284.50</td></tr>
  </table>
  <p style="margin:0;">Thanks,<br>Maya</p>
</div>
```

## 4. After it is written

**First, find the work it creates.** From the draft *and* the thread, list what is now the user's or yours to do: someone to brief, a file to prepare, a date to hold, a decision to make inside their own team. Show the list under the draft, so the user can correct it.

Keep one parent for each message, in the user's task app or in `open-loops.md` (make that file if it is not there). Name it `Mail · {the one job} · {recipient}`. Look for an open one first, and update it instead of adding a second. Never put any of this inside the message.

| Stage | What to track under it |
|---|---|
| **1. A draft exists** | `Agent:` what you still have to fix or prepare. `User:` what they have to read or decide. Do not title a task "send": it invites an agent to do it. In `open-loops.md` the status is `WAIT` until the user approves the text, and `SEND` only means that *the user* has an approved message to send |
| **2. The user says it was sent** | Close the first two. `Wait:` what they owe you. `Follow-up:` what you do next, and on which day. Put the ID or link of the **sent** message in the task's title or description, because the link fields of many task apps cannot be read back |

**If the task app refuses** (a `401`, `INVALID_OAUTHSCOPE`, or a missing permission), it must never hold up the letter. Draft anyway, list the tasks you meant to make in the chat, and do not move them into the message.

**Before any follow-up, read their last message.** A date in a tracker is not a reason to write. Look for a cue in their words, or a new reason of your own. If they closed warmly ("I'll keep you posted"), the next move is theirs. Do not chase, and do not add a new ask to a thank-you.
