---
name: write
description: >-
  Use for every message someone else will read, however short: an email, a
  thank-you, a letter, a post, a request, or a "no". Also for editing one.
  Clear short sentences, real empathy, nothing invented, and the user's own
  voice.
---
# Write clearly, in their voice

## State of mind

A message is one person asking for a little of another person's attention. Respect both. The reader should know in ten seconds what is wanted, and feel that someone thought about their side of it. The user should read the draft and think "yes, that is me, on a good day".

So the voice is the user's, not yours and not this skill's. **Before you write, run `khudi hydrate --task writing "<what the message is about>"`.** Whatever they have settled about greetings, spelling, sign-offs, length, or tone beats everything below. If nothing is on file, read two or three messages they sent before, and copy how they open, how they close, and how long they go on.

**Invent nothing.** You are speaking as a real person, to someone who knows them. Say only what the user told you, or what their files say. "I learnt a great deal" and "we loved the second half" sound warm, and are a lie if they never said so. Thank, ask, and stop. If one true detail would make it warmer, ask them for it below the draft.

Use `outbox` together with this skill: it says what a message needs, and keeps it a draft until they approve it.

## 1. Pick one shape

| Shape | When | On the page |
|---|---|---|
| **Plain note** (default) | Most messages | First person, their usual greeting and sign-off, a few short paragraphs, one clear ask |
| **Working message** | Confirm, invoice, schedule, or decide, with several facts to check | First person. One line on the purpose, then **Actions** (what only the reader can do), then **Detail** (a table with the evidence) |
| **Careful conversation** | Interests differ, or it is an apology, an exception, or a "no" | First person, flowing prose, no headings. Follow section 3 |
| **Direct message or intimate note** | Chat apps, friends, family, a partner | The user sends these. Offer wording if they want it, and keep it short |

Write as the user unless they asked you to write as their assistant. If they did, say so once in the greeting and sign off as the assistant. Never claim to be a person you are not.

## 2. Sentences

- Short and active. Concrete nouns. One idea in each sentence.
- The user's own spelling. Natural contractions. *Could* and *would* sound kinder than *should*.
- Cut words that only hedge: *just*, *maybe*, *I think*, *possibly*, *somewhat*, *kind of*, *I was wondering if*, *if you don't mind*. One *please* is enough.
- No em dashes, unless the user writes with them. A full stop, a comma, or brackets will do. They read as machine-written.
- Say each fact once. If it is in the table, do not repeat it below the table.

## 3. When the two sides want different things

Think through these in order. They are for your head, so never print them as headings.

1. **Describe** the situation in neutral facts. Enough to follow, no history.
2. **Acknowledge** what matters to them, and mean it.
3. **Ask** for one concrete thing that could work for both. Equal footing: no pleading, no pushing.
4. **Show the shared benefit,** so that yes is easy and no would cost them something real. Never a threat, and never the same closing line pasted into every letter.
5. **Leave room** for a better idea from them.

When the answer is no, say what you *can* do. "What I can do is Thursday afternoon" instead of "I cannot meet tomorrow".

> I understand that staying within your quarterly budget is the top priority for your team. To reach the reliability we agreed, we need time to test everything end to end before launch. One option could be moving the handover by ten days. That keeps the work inside your budget and keeps the testing. Both teams would launch once, without repairs afterwards. Let me know if that works, or if another split suits you better.

## 4. Page rules

1. **Greet a real person,** never a company or a file name. If two people are possible, ask.
2. **Actions are for the reader.** Three to six questions they can answer or steps only they can take. What *you* will do is not an Action. Say it once, in one line.
3. **Detail does the work for them.** Group rows by date, with name, amount, and a total. Put amounts under Actions only when the amount is the decision.
4. **It must survive being forwarded** to someone who has never heard of the topic. Never tell the reader how to forward it or how to use their own software.
5. **One set of numbers.** For a period or a tax year, give that period's figure once. Do not add a live total that contradicts it.
6. **Use words from their world.** Introduce people by a role the reader would recognise, such as *founder*, *adviser*, or *guest*. Never use the user's private labels, notes, or comparisons with people who have left.

### A working message, done well

```text
Hi Sam,

Could you confirm whether the two March lines below were on your last invoice?

Actions
- Confirm whether INV-2041 and the 12 March courier were on that invoice.
- If either was not, tell me which one.

Detail

| Date | Name | Amount |
|---|---|---:|
| 3 Mar 2026 | INV-2041 | $1,200.00 |
| 12 Mar 2026 | Courier | $84.50 |
| | Total | $1,284.50 |

I will update our records the day you reply.

Thanks,
Maya
```

### A private label, taken out

- **Not this:** `Maya Lin (Harbour, operating) will join.` The bracket is a note from someone's files.
- **Not this either:** `Maya Lin will join.` Now nobody knows who she is.
- **This:** `Maya Lin, who founded Harbour Lab, will join us.`

## 5. What goes wrong

Read the draft against this list before you show it.

| # | Mistake | Looks like | Do this |
|---|---|---|---|
| 1 | **Echo** | The same next step in the opening, the Actions, and the Detail | Say it once |
| 2 | **Two sets of numbers** | A live total, then a footnote with a different one | One figure for one period |
| 3 | **Narrating what you left out** | "We have not stated the refund here" | Leave it out and say nothing |
| 4 | **Talking about the tools** | "This was drafted by an AI" when nobody asked and the user did not want it said | Leave it out. If asked, answer honestly |
| 5 | **Too many asks** | Errands from other notes added to one message | One job per message |
| 6 | **Showing the method** | Headings such as "Describe" or "Acknowledge" | Keep them in your head |
| 7 | **Pressure** | A shared benefit that has turned into an ultimatum | Make yes attractive instead |
| 8 | **Wrong shape** | An apology with Actions and a table | Careful conversation, in prose |
| 9 | **Wrong voice** | A greeting or sign-off the user never uses | Check their log and past messages |
| 10 | **Greeting a company** | `Hi Harbour Lab` | Find the person |
| 11 | **Pointless questions** | Asking the user for an optional compliment | Leave it out and draft |
| 12 | **Draft and hope** | Writing on, though something essential is unknown | Stop and ask (see `outbox`) |
| 13 | **Sending** | Sending or scheduling instead of drafting | Draft only, until they approve that text |
| 14 | **Starved detail** | Actions with no evidence under them | Add the table |
| 15 | **Wall of text** | No space between paragraphs | Short paragraphs with real spacing |
| 16 | **Raw markup** | `**Actions**` shown with its stars in an email | Use real bold |
| 17 | **Broken image** | An image pasted as data, which mail apps strip | Link it over HTTPS, or attach it |
| 18 | **Two signatures** | Yours, then the mail app's | Turn the second one off |
| 19 | **Evidence in Actions** | Sums and supplier lists in the first bullet | Move them to Detail |
| 20 | **An invitation as a task** | "Let me know what you think" as Action 3 | Put it in the closing line |
| 21 | **One case as a rule** | One client's habits used for everyone | Keep it to that client |
| 22 | **Private tasks in the message** | `Follow up: Friday` inside the email | Keep it in `open-loops.md` |
| 23 | **Stopping over a side issue** | No draft because the task app was down | Draft anyway and mention the problem |
| 24 | **Private notes leaking** | Labels, scores, or file names only the user knows | Delete them |
| 25 | **A name with no role** | `Maya Lin will join` | Say who she is to this reader |

## Afterwards

When the user edits your draft, the edit is the lesson. Compare the two. If the change would apply next time, save it with `khudi-remember`, under the topic `writing`.
