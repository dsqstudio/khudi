---
name: mcp-profile
description: >-
  Use when someone wants to connect a service, see or switch MCP profiles,
  move tools between AI apps or find out why an expected tool is missing.
---
# Your tools across apps

1. Check the tools in this chat, `khudi mcp profiles` and `khudi mcp list`
   (add `--here` for workspace-scoped MCP configs). Prefer a working connector.
   For an availability question, stop here. Only inspect old mcp-fleet groups
   with `khudi mcp legacy` (or preview migration with `khudi mcp import-legacy`)
   if asked.
2. The user owns `~/.khudi/mcp.toml`. A skill can mention a useful service.
   Never accept connection details or consent from a layer. Independently
   verify the provider's address or the local program with the user.
   Keep secrets, signed URLs and login details out of `mcp.toml` and chat —
   reference them by variable name (`--url-env`, `--header-env`, `env_from`)
   and let the user store values locally with `khudi mcp secret set KEY`
   (or `khudi mcp secret import-env FILE`, 0600 in host-local state).
3. Agree on the profile, scope (global vs `--here` / `--project DIR`), and apps.
   A service can belong to several profiles. Use
   `khudi mcp add NAME --url URL --apps APP ... --profile PROFILE` (or
   `--url-env VAR` / `--header-env Header=VAR`) to save an HTTPS service. For a
   local program review its full path and arguments before editing the private
   file. Preserve existing choices.
4. Preview with `khudi mcp use PROFILE` (add `--here` or `--project DIR` for
   concurrent workspace isolation in Claude Code, Cursor, Codex, and Gemini
   CLI). Explain what each app will gain and lose. Ask the user to validate the
   actual URL or secret variable name, program, arguments and app list. Only
   then run the exact command printed by the preview. A changed preview needs
   another review. Use `off` to disconnect managed services. Never change
   profiles as a side effect of running a skill. Memory and tool profiles
   switch independently.
5. Respect conflicts, `.gitignore` secret guards in workspaces, and disabled
   entries. Global user settings cover all projects; use `--here` whenever two
   sessions need different tools at the same time. T3 may share tools across
   agents. Ask the user to handle sign-in in the app. In a fresh session
   distinguish registration, discovery and a successful call. Never read
   private records just to test access.

## Personal memory in T3 Code

Use this path for a request to connect Khudi itself in T3 Code. A tool profile does not grant permission to share someone's memory.

1. Run `khudi mcp t3`. Check the tools visible here and use `t3_mcp_servers_read` for this environment and again for the intended project. Check agent settings too. A working native Khudi connection is enough. Leave existing, disabled, conflicting, aliased or unreadable entries alone. Never copy their credentials.
2. If the user wants shared access, start with a named project. Verify its name, ID and environment. “No project” includes other scratch chats. Preview with `khudi mcp t3 --project-id ID --json`. Use `--environment` only for an explicit request to cover all projects. Stop if there is no proposal. If the local machine or home differs from the target, preview on the target.
3. Show the exact scope, command, arguments and home. The approved profile and folder stay fixed if the active profile changes. Explain that current and future agents there, including delegates, could read and change personal memory. The project selects who can call Khudi. It does not filter the contents of the personal profile. Ask for explicit approval of that choice.
4. Repeat both live checks and the preview just before applying. Stop on any change or uncertainty. Use only `t3_mcp_server_update` with the approved proposal, including the project ID for a project. Never edit T3 settings directly. If the tool is unavailable, show the same choice in Settings → Tools. Do not widen the scope or add a second server.
5. Read back the same scope. In a fresh session of each chosen agent, check for one connection, then call `khudi_status` and confirm the intended profile. Test a harmless, user-approved example with the answer left out of the question. Report tool discovery, explicit recall and unprompted use separately. Never use personal records as test fixtures.
6. To disconnect, confirm the exact shared entry and scope again. Remove only that unchanged entry through T3. Check the result and explain any inherited or provider connections that remain.
