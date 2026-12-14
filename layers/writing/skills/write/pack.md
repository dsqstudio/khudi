# Pack: short Actions, rich Detail

Read [SKILL.md](SKILL.md) first. This file is for messages with several facts to check: confirm, decide, update, lodge, invoice, schedule.

**On the page:** First person. One purpose line with the one job, then short **Actions** (usually 3 to 6 decisions, fewer if that is all there is), then rich **Detail** (Date / Name / Amount tables with totals). On someone's behalf, it opens with the agent's line from [action.md](action.md) and is signed by the agent.

## Rules for a pack

1. **Actions are decisions only.** Usually three to six questions they can answer, or steps only they can take. Never pad the list. What *the user* will do is not an Action. Put an amount under Actions only when the amount is the decision.
2. **Detail is a gift.** Group like rows by date, with name, amount, and a total. Never starve it, never move its sums up into Actions, and never repeat the purpose below it.
3. **One scale clock.** For a period or a tax year, give that period's figure once. Do not add a live total that contradicts it.

Headings must be real bold, and paragraphs need real space between them. `khudi-outbox`, in the `day` layer, has the HTML.

## Worked example

### An operational pack

```text
Subject: Two March lines on your last invoice

Hi Sam,

Could you check the two March lines below against your last invoice?

Actions
- Tell me which line, if either, was not on it.
- Give me the date you would like it paid.
- Say whether future couriers can go on the same invoice.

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
