# Connect your tools

You have been using Claude Code to check sources for your newsletter. Today you want to try Cursor. You want the new assistant to know how you write, how you check a claim and where to look for studies.

Your **memory** carries your preferences. A **layer** carries the skills that teach an assistant how to do the work. An **MCP server** gives it tools it can call. The Model Context Protocol (MCP) is the common language between those tools and the app.

## Try a research question

Ask your assistant “Which of my apps can search Consensus?” It should check the tools in this chat and run `khudi mcp list`. If the app already has a working Consensus connector, use it. You can enable the Research layer independently.

```bash
khudi layer add research
```

If you want to add [Consensus](https://docs.consensus.app/mcp-clients/other-mcp-clients) to two apps, you can ask your assistant to do that in plain English. Check the exact URL against the provider's documentation. Once you have decided which apps to trust, this is the command.

```bash
khudi mcp add consensus --url https://mcp.consensus.app/mcp --apps claude cursor
```

That command saves the choice in `~/.khudi/khudi.toml` and tries to register just that service in those two apps. Here is what it saves.

```toml
[mcp.consensus]
url = "https://mcp.consensus.app/mcp"
apps = ["claude", "cursor"]
```

If you edited the file yourself, run `khudi mcp sync`. Open a new session and sign in when the app asks. Then try this question.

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

An explicit `apps` list is required for each service you add. Keep it as short as you can. A local server may run whenever the app opens. Choose its executable as carefully as you would choose a program to install. Use an absolute path if the program must come from a particular location. Declarations apply at user scope across projects. Switching a memory profile does not isolate server access. A shared layer cannot install a server by itself.

## Who can change the connection?

A [layer](06-layers.md) may suggest a service. Khudi reads that suggestion for display. It never fetches the address to check it. You supply the address independently when you connect. The layer author can change the suggestion tomorrow and your app will still use the address you chose today.

The person who can change your private `khudi.toml` can choose programs for your apps to start. **Review a setup from someone else as you would a script.** Read new skills too. They can ask an assistant to run a command or send information away. A pinned revision tells you which files you have. It gives no assurance about their intent, the behaviour of a remote service or what a future model might do with their instructions.

An app handles its own OAuth session and permissions. For a service that requires a secret header, use the app's own secure setup. Khudi cannot move a login from one app to another. See the [MCP guidance on authorisation](https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization) and [security practices](https://modelcontextprotocol.io/specification/2025-11-25/basic/security_best_practices).

## Support and boundaries

| App ID | User settings |
| --- | --- |
| `claude` | Claude Code · `~/.claude.json` |
| `codex` | Codex · `~/.codex/config.toml` |
| `cursor` | Cursor · `~/.cursor/mcp.json` |
| `antigravity` | Antigravity · `~/.gemini/config/mcp_config.json` |
| `hermes` | Hermes · `~/.hermes/config.yaml` |
| `gemini` | [Gemini CLI](https://geminicli.com/docs/tools/mcp-server/) · `~/.gemini/settings.json` |
| `t3` | [T3 Code](https://github.com/pingdotgg/t3code/blob/main/docs/user/tools.md) · `~/.t3/userdata/settings.json` |

The first five apps also get Khudi's own memory server during setup. Gemini CLI and T3 only receive explicitly selected services. Gemini CLI needs an existing settings file or an explicit home. T3 can make a service available to several agents. Check which services they already inherit before adding it there. For OpenClaw and Rakazo, use the app's own connection settings.

Khudi handles local standard input/output servers and public HTTPS endpoints. Never put tokens, signed URLs, account data or passwords into portable settings. An app may require OAuth, a restart or separate tool approval. Some apps support skills without an MCP adapter.

## Change your mind

Remove an app from the list, or delete the whole `[mcp.NAME]` table to remove the service. Preview with `khudi mcp list`. Run `khudi mcp sync` and check the result in the app. For existing Hermes YAML, the preview can only check names. Restart open sessions. Revoke access at the provider if you also want the login cancelled.

Khudi removes only entries it created and can still recognise unchanged. It leaves disabled, edited, independently configured and externally managed entries for you to review. An existing connection with a different URL also stays put. To change provider, remove the old registration first, check that it is gone, then add the new one. Removing a layer never disconnects a service you chose yourself.

## Earlier setups

If you used mcp-fleet, `khudi mcp profiles` lists your existing groups. Run `khudi mcp profiles NAME` to compare a group against user settings. These commands read names and target restrictions in `~/.cursor/mcp-fleet/fleet.json`. They never import credentials, activate groups or authorise tools.

For an app that accepts standard MCP but has no adapter, the server command is still `khudi mcp`. Configure it using the app's instructions. Report any gaps with the app name and version and leave private settings out of the report.

## Why you still need to try a question

A tool can be installed, available and quite useless to you because the assistant fails to find it. In [LiveMCPBench](https://arxiv.org/html/2508.01780v2#S4.SS5), agents tackled 95 tasks with a pool of 527 tools. The authors traced a substantial share of the failures they examined to tool retrieval. That gives us a reason to test discovery. It gives us no magic number of servers to install.

A [study of the security and maintenance of MCP servers](https://doi.org/10.1145/3814959) also found problems in the servers themselves. Khudi cannot tell you whether a server is trustworthy by looking at its name.

Try a question with a public answer you can check. Ask which tool the assistant used and have it show you the source. If it cannot see the tool, check the registration, open a new session and check sign-in before changing the skill.
