# 5 · Connect your tools

Set up an MCP server once, and use it in every AI app you choose. Khudi keeps your servers in one private file, groups them into profiles, and shows you each change before it makes it.

Your **memory** carries your preferences. A **layer** carries the skills that teach an assistant how to do the work. An **MCP server** gives it tools it can call. The Model Context Protocol (MCP) is the common language between those tools and the app.

## Set up your first tool profile

Ask your assistant: **“Help me set up a research tool profile for Claude Code and Cursor.”** Or add a service directly in a terminal, such as [Consensus](https://docs.consensus.app/mcp-clients/other-mcp-clients):

```bash
khudi mcp add consensus --url https://mcp.consensus.app/mcp --apps claude cursor --profile research
khudi mcp use research
```

The first command saves a private draft in `~/.khudi/mcp.toml`. The second shows you the exact address, the apps, and what would change — read it before saying yes. In a chat, the assistant gets a preview and a command for that exact choice, and waits for your agreement before touching any app config.

You can read the whole entry in `~/.khudi/mcp.toml`:

```toml
[servers.consensus]
url = "https://mcp.consensus.app/mcp"
apps = ["claude", "cursor"]
profiles = ["research"]
```

Open a fresh chat, sign in when the app asks, and try the [Research layer walkthrough](04-batteries.md#try-a-research-question) to verify that the tool is live.

## Different tools for work and home

A server can belong to more than one profile. Put a research library in both with `profiles = ["home", "work"]`, and keep the team calendar to one with `profiles = ["work"]`. If you leave out `profiles`, Khudi uses the name `default`. The first time you set up Khudi, third-party services are off.

![Both profiles have the library. Work also has the team calendar. Switching keeps your memory and skills.](assets/diagrams/tool-profiles.svg)

```bash
khudi mcp profiles      # see the available profiles and the selected one
khudi mcp use work      # review and choose
khudi mcp list          # see what the apps have configured
khudi mcp use home      # keep the library and put the calendar away
```

The switch applies to your apps across projects. Memory profiles are independent. Check any failed or skipped changes in each app before relying on the switch. An app can also supply its own tools, and open sessions may retain them until restarted.

## Bring another app or computer

On a new computer bring your private `mcp.toml` alongside your [memory and layers](07-keep-it-yours.md#moving-your-connections). Run `khudi init`, then choose and review your tool profile on that computer.

If you install another app, run `khudi sync`. Khudi will add an approved service there if you included the app in its list. Use `khudi mcp sync` for connections alone. A change to a selected server, program or app list needs a fresh review with `khudi mcp use NAME`. Until then the earlier settings remain in place.

For a local program, give its executable name and arguments separately. Khudi resolves the program on that machine. Replace this example with a program you trust.

```toml
[servers.studio]
command = "studio-notes"
args = ["serve"]
apps = ["codex"]
profiles = ["work"]
```

An explicit `apps` list is required for each service you add. Keep it as short as you can. A local server may run whenever the app opens. Choose its executable as carefully as you would choose a program to install. Use an absolute path if the program must come from a particular location. Declarations apply at user scope across projects. Switching a memory profile does not isolate server access. A shared layer cannot install a server by itself.

## Who can change the connection?

A [layer](06-layers.md) can mention a service in its instructions. It carries no server registration. You supply and validate the details in your own tool profile. You can share the layer, update it, or remove it without changing the tools in your apps.

Review any private setup file you bring from another computer. A local program can run with your permissions. Read new skills too. They can ask an assistant to run a command or send information away. A pinned revision tells you which files you have. It cannot vouch for their intent or for a remote service.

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

Khudi normally adds its memory server to the first five apps during setup. Gemini CLI and T3 only receive explicitly selected services. Gemini CLI needs an existing settings file or an explicit home. T3 can make a service available to several agents. Check which services they already inherit before adding it there. For OpenClaw and Rakazo, use the app's own connection settings.

Khudi handles local standard input/output servers and public HTTPS endpoints. Never put tokens, signed URLs, account data or passwords into portable settings. An app may require OAuth, a restart or separate tool approval. Some apps support skills without an MCP adapter.

## T3 Code

**Start with the agent you use.** T3 can give several agents a server alongside their own connections. If your agent already has Khudi, try it in a fresh chat first. A second registration could point to a different profile.

```sh
khudi mcp t3
khudi mcp t3 --project-id ID
khudi mcp t3 --environment
```

These commands read local settings and preview the choice. They never start a server or change T3. The first checks T3 and the user settings for Codex, Claude Code and Antigravity. A match means the local launcher, arguments and memory location appear to agree. Other providers, remote environments and settings specific to a workspace may differ. Check [Settings → Tools](https://github.com/pingdotgg/t3code/blob/main/docs/user/tools.md) in the target environment too.

**Choose who gets access.** Ask your T3 agent to “Check Khudi for this project and show me who would gain access before you change anything.” Use the T3 project ID in place of `ID`. A project can include many threads and worktrees. “No project” can cover unrelated scratch chats. Use `--environment` only if you want to include every project there. Future agents and delegates in the selected scope could read and change personal memory. A project connection points at your personal profile. It does not limit that profile to project memories.

**Use project memory.** [Review the repositories](repo-mode.md#review-a-workspace) separately. A T3 connection grants no repository trust. A project link adds no T3 connection. For a lookup, ask the agent to call `khudi_hydrate` with `cwd` inside the receiving repository. If the client supplies workspace roots, open both repositories or a parent folder you intend to share.

A new proposal pins the current profile, memory folder and Khudi home. If you switch profiles later, the shared server still points at the approved folder. Review the connection again to change it. For a preview, use the active profile without `KHUDI_PROFILE`, `KHUDI_DIR` or `WISDOMS_DIR` overrides. Keep the proposed paths private.

**Review the proposed command.** If a connection is disabled, different, already present under another name or unclear, inspect it first. Khudi leaves it in place. When a new connection is appropriate, the agent can run the selected preview with `--json`, show you the exact proposal and add it through T3 after you approve. You can also use Settings → Tools in the selected scope. Leave other connections alone. Sync avoids adding a second memory server to agents where it detects an overlap with T3.

**Check the result.** Start a new session for each agent you chose. Ask it to call `khudi_status` and confirm the profile. Then ask it to use `khudi_hydrate` for a harmless example whose answer you know. Leave the answer out of the question. Try an unrelated request too. [What we tested](apps.md#t3-code) distinguishes explicit recall from automatic recall.

To stop sharing, remove the shared entry in the scope where you added it. Check again in a fresh session. Skills, including personal ones, sync separately. Agents may still have their own connections, hooks and access to local files. Previous messages stay in their chats.

## Change your mind

Run `khudi mcp use off` to review disconnecting all managed services. Your saved profiles and Khudi's own memory server stay available. To remove one service, edit its `profiles` list or delete its whole `[servers.NAME]` table, then review the remaining profile with `khudi mcp use NAME`. If the last service has gone, choose `off`.

Check the result in the app. For existing Hermes YAML the preview can only check names. Restart open sessions. Revoke access at the provider if you also want the login cancelled.

Khudi removes only entries it created and can still recognise unchanged. It leaves disabled, edited, independently configured and externally managed entries for you to review. An existing connection with a different URL also stays put. To change provider, remove the old registration first, check that it is gone, then add the new one. Removing a layer never disconnects a service you chose yourself.

## Concurrent sessions and workspace profiles

Global `khudi mcp use NAME` edits user-level settings across all projects. If two sessions need different tool sets at the same time — for example, bookkeeping in one folder and client writing in another — scope the profile to the workspace instead:

```bash
khudi mcp use bank --here               # previews workspace MCP configs in this folder
khudi mcp use bank --project ~/books    # or target an explicit folder
khudi mcp list --here                   # check what is active in this workspace
khudi mcp use off --here                # disconnect only this workspace's managed entries
```

Workspace scope writes native project configs for **Claude Code** (`.mcp.json`), **Cursor** (`.cursor/mcp.json`), **Codex** (`.codex/config.toml`), and **Gemini CLI** (`.gemini/settings.json`), keeping each workspace's ownership ledger separate from global user settings and from every other project. Apps that only read user-scope settings (`antigravity`, `hermes`, `t3`) are clearly marked as `user-scope only`.

If a workspace is inside a Git repository and a server uses host-local secrets (`url_env`, `headers_env`, or `env_from`), Khudi checks `.gitignore` first and **refuses to write secrets into an unignored workspace config file**.

## Services that need signed URLs or auth headers

Portable `~/.khudi/mcp.toml` never holds secrets. For services that require a pre-authorised signed URL (such as Zoho Connect) or an API key header (such as Consensus or PixelLab), store only the **variable name** in `mcp.toml` and keep the secret value strictly in host-local XDG state (`~/.local/state/khudi/<host>/mcp-secrets.env`, `0600`, never synced inside `~/.khudi/`):

```bash
khudi mcp add dsq-comms --url-env DSQ_COMMS_URL --apps claude codex cursor antigravity --profile ea
khudi mcp add consensus --url https://mcp.consensus.app/mcp --header-env Authorization=CONSENSUS_AUTH --apps claude cursor --profile research
khudi mcp secret set DSQ_COMMS_URL      # prompts silently (or reads stdin; never a CLI argument)
khudi mcp secret list                   # prints variable names only, never values
```

Previews (`khudi mcp use NAME`) print `<secret:DSQ_COMMS_URL (set)>` and never reveal secret URLs or headers. When applied, Khudi writes each app's native header field (`http_headers` in Codex TOML, `headers` in Claude Code, Cursor, Antigravity, Gemini CLI, T3, and Hermes).

## DeepSeek Harness

`khudi sync` installs [memory and skills](08-under-the-hood.md#deepseek-harness) without changing DeepSeek's plugins. To let the assistant look up and save cases over MCP, you can opt in for one launch. Save this [Cordis patch](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/user/guide/mcp-memory.md) as a new file called `~/khudi.cordis.yml`.

```yaml
- insert:
    - id: memory-khudi
      name: '@deepseek-ai/dsh-mcp-client'
      config:
        serverName: khudi
        transport: stdio
        command: khudi
        args: [mcp]
        cwd: !!js process.cwd()
```

Start DeepSeek from a terminal where `khudi` works.

```sh
dsh web --patch "$HOME/khudi.cordis.yml"
```

Ask the assistant to call `mcp__khudi__khudi_hydrate` with a topic you recognise. Leave out `--patch` on the next launch to disconnect. Khudi's MCP profiles do not manage this patch, so `khudi mcp list` reports no adapter.

## Earlier setups

If you used `mcp-fleet`, `khudi mcp legacy` lists your existing groups and `khudi mcp legacy NAME` compares a group against user settings. To migrate server and profile definitions safely into `~/.khudi/mcp.toml` without copying any secrets:

```bash
khudi mcp import-legacy                                     # dry-run preview
khudi mcp import-legacy --apply                             # writes secret-free mcp.toml
khudi mcp secret import-env ~/.cursor/mcp-fleet/urls.env    # imports referenced keys to 0600 local state
```

Nothing is activated until you explicitly review and apply a profile with `khudi mcp use NAME` (or `--here`).

For an app that accepts standard MCP but has no adapter, the server command is still `khudi mcp`. Configure it using the app's instructions. Report any gaps with the app name and version and leave private settings out of the report.

## Why you still need to try a question

A tool can be installed, available and quite useless to you because the assistant fails to find it. In [LiveMCPBench](https://arxiv.org/html/2508.01780v2#S4.SS5), agents tackled 95 tasks with a pool of 527 tools. The authors traced a substantial share of the failures they examined to tool retrieval. That gives us a reason to test discovery. It gives us no magic number of servers to install.

A [study of the security and maintenance of MCP servers](https://doi.org/10.1145/3814959) also found problems in the servers themselves. Khudi cannot tell you whether a server is trustworthy by looking at its name.

Try a question with a public answer you can check. Ask which tool the assistant used and have it show you the source. If it cannot see the tool, check the registration, open a new session and check sign-in before changing the skill.

Next: [find out if a skill helps, and make it better](05-better-skills.md).
