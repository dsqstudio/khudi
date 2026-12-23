# App compatibility tests

We gave Khudi one correction. “Use the full title of each paper.” Then we looked for it in a fresh session and asked each available app which tools and skills it could see.

These are the results for the Khudi 0.9.0 build on Linux, using disposable home folders. **File only** means we inspected what Khudi wrote. It leaves the question of what the app reads open.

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

## A second check with Hermes

On a computer where Hermes was already in use, it printed a warning about its installed tools before returning valid settings. Khudi 0.9.0 stopped there. The fix in 0.9.1 handled that warning, and Hermes connected and found all ten Khudi tools. A separate test checked that Khudi still stops when Hermes reports a problem reading the settings file.

## Try it yourself

Run `khudi init --with research` in a fresh setup, or `khudi layer add research` in an existing one. Save a harmless preference with `khudi remember "Use the full title of each paper." --call "Citing papers."` and open a fresh chat.

- Ask the app to recall your preference for citing papers. Look for your original words.
- Check the app’s own skills list for Research. Ask it to use the skill on a question with a public answer.
- Compare `khudi mcp list` with the app’s own tools. A saved address alone tells you very little. Try a harmless call.

[Take the same test to three computers](07-keep-it-yours.md#three-computers).
