# App compatibility tests

We gave Khudi one correction. “Use the full title of each paper.” Then we looked for it in a fresh session and asked each available app which tools and skills it could see.

The table covers Khudi 0.9.0 on Linux, using disposable home folders. **File only** means we inspected what Khudi wrote. For the later test with Codex, Claude and Gemini, see [T3 Code on Khudi 0.12.2](#t3-code).

| App | Memory | MCP | Research skill |
| --- | --- | --- | --- |
| Codex 0.179.0 | Exact words recalled | Native tool call | Listed and enabled |
| Claude Code 2.1.352 | Saved note reached its start hook | Connected | Listed |
| Antigravity CLI 1.6.0 | Rule file only | Listed and enabled | Listed |
| Hermes 2026.9.24 | Rule file only | Connected, 10 tools | Listed and enabled |
| Cursor | Rule file and direct recall¹ | Settings file only | File only |
| T3 Code | Rule file only | Configuration test² | File only |
| OpenClaw | Rule file only | Manual setup | File only |
| Rakazo | Rule file only | Manual setup | File only |
| Gemini CLI | Untested | Configuration test² | Untested |

¹ We launched the command from Cursor’s settings ourselves. It recalled the original words after an upgrade from 0.8.0. We did not test the Cursor interface.

² We tested the settings format with sample files. We did not run these apps. For the four live clients we checked discovery without asking a model to choose a skill. The test servers ran locally. Remote sign-in remains a separate step.

## T3 Code

We tested a Khudi 0.12.2 build with T3 Code 0.1.17 on Linux. We registered a temporary server in one isolated project under a separate name so it could be distinguished from each agent’s normal connection. It served an invented profile with a randomly chosen sign-off label.

In fresh sessions, Codex (GPT-6.3 Astra), Claude Code (Opus 5.6) and Antigravity (Gemini 4 Neon) each found the project tool. We asked each agent to call `khudi_hydrate` with two requests. Each returned the exact label for the intended request. The label was absent from all three unrelated results. We checked the calls as well as the answers, then removed the test connection and project.

The prompts explicitly requested the tool. This leaves automatic use, startup injection and same-name collisions untested. [Check your own setup](connections.md#t3-code).

## A second check with Hermes

On a computer where Hermes was already in use, it printed a warning about its installed tools before returning valid settings. Khudi 0.9.0 stopped there. The fix in 0.9.1 handled that warning, and Hermes connected and found all ten Khudi tools. A separate test checked that Khudi still stops when Hermes reports a problem reading the settings file.

## Try it yourself

Run `khudi init --with research` in a fresh setup, or `khudi layer add research` in an existing one. Save a harmless preference with `khudi remember "Use the full title of each paper." --call "Citing papers."` and open a fresh chat.

- Ask the app to recall your preference for citing papers. Look for your original words.
- Check the app’s own skills list for Research. Ask it to use the skill on a question with a public answer.
- Compare `khudi mcp list` with the app’s own tools. A saved address alone tells you very little. Try a harmless call.

[Take the same test to three computers](07-keep-it-yours.md#three-computers).

## Workspace review

We tested [project memory](repo-mode.md#review-a-workspace) with a disposable home and local Git clones. Each of 15 parent repositories had 21 child repositories. The last parent had a different version of the same rule.

In one MCP session we asked for the rule from each child, then asked about an unrelated toolbar colour. All 315 relevant lookups returned the expected decision and exceptions. All 315 unrelated lookups left the decision out. This tests what Khudi supplied to the client. It does not measure how an AI used the result.

To repeat the check from a Khudi source checkout with Git and Python installed, run `python3 scripts/check_workspace.py ./khudi`. The script also checks a stale preview, a new clone at a previously approved path and a withdrawn recipient.
