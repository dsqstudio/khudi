---
name: {{name}}
description: TODO. Use when the user asks for (the words they would really say), so the AI knows when to reach for this.
---
# {{name}}

## Why this exists

TODO: the problem it solves, and the mistake an AI usually makes here. A capable model acts better on a reason than on a checklist.

## What must always hold

- Run the tool before you answer. Never estimate what it can count.
- Nothing is written until the user agrees. `--go` saves.
- Their results go to their own private folder, never into this layer. `khudi layer data {{name}}` shows where.
- TODO: the limits that matter here, with real numbers.

## How to run it

```bash
khudi run {{name}} <file>        # look
khudi run {{name}} <file> --go   # save, after the user agrees
```

## What to hand back

TODO: the exact shape of a good answer, with one short example.

## If Khudi is installed

Follow the user's rules in `<khudi-context>`. They beat anything written here. When they correct how this works, log it with `khudi remember`.
