---
name: mcp-profile
description: >-
  Use for MCP profiles, mcp-fleet, missing connectors, which apps can use
  a server, or why a tool appears in one AI app and not another.
---
# Find the right connections

1. Run `khudi mcp profiles` to find the user's named groups of servers.
   For one group run `khudi mcp profiles NAME`. These checks are local.
   A Khudi memory profile and an MCP profile are independent.
2. Name the current app and show the relevant group, its servers and what
   is missing. Respect exclusions and project policies. If a group is
   ambiguous (for instance two organisations), ask which one they mean.
3. Compare against the tools actually offered in this session when you can.
   A name in a file proves neither a connection nor access. If the app
   shows a server but the session lacks the tool, say so. Suggest a fresh
   session or the app's connection test. Say which check you ran.
4. Stop after diagnosis. Never print connection strings, tokens, headers or
   raw settings. Never switch groups, enable tools, request credentials or
   launch servers for a discovery request. If a change is requested, explain
   its app and scope and obtain approval for that change first.
