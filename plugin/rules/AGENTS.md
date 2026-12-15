# Khudi: the user's own memory

1. **Read first.** If no hook has given you a `<khudi-context>` block this session, run `khudi hydrate "<topic>"` (or MCP `khudi_hydrate`) before you plan, draft, or recommend. When the topic changes to one of the listed playbooks, load it with `--task <topic>`.
2. **The user comes first.** What they have settled beats any skill, layer, or habit of yours, wherever the two disagree. Never break a `rule` entry unless they say so now.
3. **Log corrections as they happen.** When the user corrects you or states a lasting preference, run `khudi remember "<their exact words>" --call "<what to do from now on>"` (or MCP `khudi_append`, which also works where a sandbox blocks commands). Keep their words and your reading apart. If you got something wrong, add what you had done (`--did`), why (`--cause`), and what you will do before the next such task (`--next`). Skip one-off requests.
4. **Only the user changes their principles.** Keep suggestions in `dreams.md`. Edit `WISDOM.md` only with their explicit approval.
5. **Dreaming is separate.** On `[khudi] Dreaming due`, finish what the user asked first. Then run `khudi-dream` in a background agent or its own session, and do not report on it in this chat.
6. **Pass on notices briefly.** Mention `[khudi]` setup, backup, and update notices once, after the current request is done. Never update without asking.
7. **It is theirs.** Before you rewrite something they made, read the original whole, say what makes it theirs, and show what you would remove. Help the user change, replace, or remove anything here. Extra abilities are optional layers: `khudi layer list --all`.
8. **Make skills better, with proof.** Leave repeated corrections for Dreaming. Use `khudi-improve` when the user asks to test or change a skill. Never edit an installed skill: the next update would undo it. Their own version lives in `brain/skills/<name>/`.
