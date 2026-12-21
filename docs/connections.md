# Connect your tools

You have been using Claude Code to check sources for your newsletter. Today you want to try Cursor. You want the new assistant to know how you write, how you check a claim and where to look for studies.

Your **memory** carries your preferences. A **layer** carries the skills that teach an assistant how to do the work. An **MCP server** gives it tools it can call. The Model Context Protocol (MCP) is the common language between those tools and the app.

## Try a research question

Ask your assistant “Which of my apps can search Consensus?” It should check the tools in this chat and run `khudi mcp list`. If the app already has a working Consensus connector, use it. You can enable the Research layer independently.

```bash
khudi layer add research
```

If you want to add [Consensus](https://docs.consensus.app/mcp-clients/other-mcp-clients) to two apps, you can ask your assistant to do that in plain English. Here is what it adds to `~/.khudi/khudi.toml`.

```toml
[mcp.consensus]
url = "https://mcp.consensus.app/mcp"
apps = ["claude", "cursor"]
```

Run `khudi mcp sync`, open a new session and sign in when the app asks. Then try this question.

> Does spacing practice over several days help people remember new vocabulary? Find evidence that would change your answer.

With Consensus connected, the Research skill starts there. It opens promising records and follows references and newer citing papers in [OpenAlex](https://help.openalex.org/how-to/api-recipes/). For one public DOI you can run the same follow-up yourself.

```bash
khudi run research openalex 10.1111/lang.12479
```

This sends the DOI to OpenAlex and returns a sample of paper metadata. It looks at up to 100 references, sorting by citation count, and samples recent citing works. The assistant still needs to read the papers. A citation can be a disagreement.

## Bring another app or computer

1. Bring your private setup file, layer lock and memory folder. Keep credentials in the app or a local credential manager. Review what each server can do before trusting a setup from elsewhere.
2. Install any local programs the servers need. Run `khudi init` on a new computer or `khudi sync` after installing an app. Both add missing server entries, including Khudi's own local memory server. Use `--no-hooks` for skills alone.
3. Check `khudi mcp list` and start a new chat. Ask what tools it can see. Registration, a working connection and permission to use the service are three different checks.

For a local program, give its executable name and arguments separately. Khudi resolves the program on that machine. Replace this example with a program you trust.

```toml
[mcp.studio]
command = "studio-notes"
args = ["serve"]
apps = ["codex"]
```

Omitting `apps` selects every supported app Khudi detects. Use a short explicit list for work services. Declarations apply at user scope across projects. Switching a memory profile does not isolate server access. A shared layer cannot install a server by itself.

## Support and boundaries

| App ID | User settings |
| --- | --- |
| `claude` | Claude Code · `~/.claude.json` |
| `codex` | Codex · `~/.codex/config.toml` |
| `cursor` | Cursor · `~/.cursor/mcp.json` |
| `antigravity` | Antigravity · `~/.gemini/config/mcp_config.json` |
| `hermes` | Hermes · `~/.hermes/config.yaml` |

Khudi handles local standard input/output servers and public HTTPS endpoints. Never put tokens, signed URLs, account data or passwords into portable settings. An app may require OAuth, a restart or separate tool approval. Some apps support skills without an MCP adapter.

Khudi adds missing names. It leaves disabled servers, conflicting names and managed links alone. If you change or remove a declaration, review any existing registration in the app. Remove it there to revoke access. Removing a line in the portable file alone does not remove a working connection.

If you used mcp-fleet, `khudi mcp profiles` lists your existing groups. Run `khudi mcp profiles NAME` to compare a group against user settings. These commands read names and target restrictions in `~/.cursor/mcp-fleet/fleet.json`. They never import credentials, activate groups or authorise tools.

For an app that accepts standard MCP but has no adapter, the server command is still `khudi mcp`. Configure it using the app's instructions. Report any gaps with the app name and version and leave private settings out of the report.
