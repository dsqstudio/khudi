---
name: outbox
description: >-
  Use before any email or message goes out, and to track replies. Checks that
  it can stand alone for its reader, keeps it as a draft until the user
  approves that exact text, and follows up on time.
---
# Outbox: nothing leaves without a yes

## State of mind

A sent message cannot be taken back, and it carries the user's name. So everything here is slow in one place only, the moment before sending, and quick everywhere else. Work out what you can. Ask only what would change the message. Use `write` for the wording.

## 1. What a message needs

Work these out from the conversation, `khudi hydrate`, and their contacts. Never show the user a form to fill in.

| Needed | Meaning | If you cannot tell |
|---|---|---|
| **Who** | The real person in the greeting, and their address | Ask only if two people are possible |
| **One job** | The single thing only they can do | Suggest one. Keep the rest for another message |
| **Sign-off** | How the user ends messages | Copy their earlier ones, or use their first name |

**Nice to have, and left out in silence when empty:** the project name, the thread so far, thanks that were earned, their view of it, the shared goal, what you can offer, your next step, a kind close.

**Only when interests differ:** what the user needs, one proposal that works for both, why it helps them too, and an invitation to suggest something else.

## 2. Draft, or stop and ask?

**Draft straight away** if you know who, what, and how it ends. A missing compliment or project name is no reason to wait.

**Stop and ask** when:
1. Two people could be the one you are greeting.
2. Two unrelated jobs compete and neither is clearly first.
3. The two sides want different things, and you do not know what the user can accept.
4. There is an earlier message or attachment you have not seen, and it would change the ask.

If you are a subagent and cannot ask the user, do not draft. Give this back to the agent that called you, which asks once and then continues with you:

```text
GET-INFO NEEDED
- Missing: <what you do not know>
- Why it matters: <how the answer changes the message>
- My suggestion: <the most likely answer>
- Left out on purpose: <small things you can do without>
```

## 3. The gate

- **Draft only.** Never call a send, reply, or schedule action. Save a draft if the mail app can hold one. Naming the recipient is not permission to send. Permission is the user saying "send" after reading *this exact text*. If one word changes, ask again.
- **Direct messages are theirs to send.** Give them the link to the person, a line of context, and wording if they want it.
- **Never delete or unsubscribe** unless the user named that message or sender just now.
- **If nobody has been named yet,** put `DRAFT FOR REVIEW` in the subject and at the top, so it cannot be forwarded by accident. Once the user names the person, remove both.
- **Attachments you cannot add:** say exactly where the file is, so that they can attach it.

## 4. Two checks before you show it

**Would a stranger understand it?** Read it as someone who knows nothing but this message. Every sentence has to make sense in *their* world. Watch for two opposite mistakes:
- *Something leaked:* a private label, a file name, a comment such as "we are not mentioning the refund". Delete it.
- *Something went hollow:* you removed a label, and now a person has a name but no role. Say who they are to this reader.

**Are these the reader's words?** An accountant, a lawyer, and an event host each have their own vocabulary. Use theirs, not yours.

## 5. If it has to be HTML

Use real paragraphs with space between them, real bold, and simple tables with borders. Link images over HTTPS, because mail apps strip pasted ones. Turn off the app's automatic signature if you wrote one. Keep the user's usual font. If you do not know it, use a plain one:

```html
<div style="font-family:Arial,Helvetica,sans-serif;font-size:11pt;line-height:1.5;color:#111;max-width:42em;">
  <p style="margin:0 0 1em 0;">Hi Sam,</p>
  <p style="margin:0 0 1em 0;">Could you confirm the March line below?</p>
  <table border="1" cellpadding="6" cellspacing="0" style="border-collapse:collapse;margin:0 0 1em 0;">
    <tr><th>Date</th><th>Name</th><th>Amount</th></tr>
    <tr><td>3 Mar 2026</td><td>INV-2041</td><td>$1,200.00</td></tr>
  </table>
  <p style="margin:0;">Thanks,<br>Maya</p>
</div>
```

## 6. After it is written

Keep one line for each message in `open-loops.md`, or in the user's task app if they use one. Never inside the message.

| Stage | What to track |
|---|---|
| **Draft exists** | What you still have to fix, and what the user has to read. Update the line that is there instead of adding another. Do not call a task "send": it invites someone to do it |
| **User says it was sent** | What you are waiting for, from whom, and the day to look again. Keep the link to the sent message |

If the task app fails, draft anyway, and list the follow-ups in the chat.

**Before any follow-up, read their last message.** A date in a tracker is not a reason to write. Look for a cue in their words, or a new reason of your own. If they closed warmly ("I'll keep you posted"), the next move is theirs. Do not chase, and do not add a new ask to a thank-you.
