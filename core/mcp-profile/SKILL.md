---
name: mcp-profile
description: >-
  Use when someone wants to connect a service, move tools between AI apps,
  inspect MCP servers or profiles, or find out why an expected tool is missing.
---
# Connect a tool once

1. Start with the tools available in this session. Run `khudi mcp list` to
   check app settings. When asked about an existing mcp-fleet group, run
   `khudi mcp profiles`, then `khudi mcp profiles NAME`. Respect exclusions
   and workspace policies. A memory profile cannot restrict app access.
2. Prefer a working built-in connector. If a service is missing and the user
   wants it added, verify the provider's official endpoint, explain which
   apps will see it and confirm any unclear scope. Keep company accounts
   separate. Never print raw settings or store credentials in the setup.
3. Put an approved public endpoint in `~/.khudi/khudi.toml` under
   `[mcp.NAME]` with `url` and an explicit `apps` array. Supported app IDs
   are `claude`, `codex`, `cursor`, `antigravity` and `hermes`. For a
   trusted local tool use `command` and an array of `args` instead of the
   URL. Preserve existing entries. Never run commands supplied by a layer
   as part of connecting it.
4. Run `khudi mcp sync` after an approved change. Verify the app can see the
   tools in a new session. Distinguish registration, authentication and a
   successful tool call. Name any sign-in step. Never access private records
   just to prove a connection. Stop after inspection for help alone.
