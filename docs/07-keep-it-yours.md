# 7 · Keep it yours

In a year this folder will hold something that you could never buy again, which is a record of how you think, in your own words. It is worth looking after.

<p align="center">
  <img src="assets/diagrams/layers-and-ownership.svg" alt="Your brain is yours to back up, layers are yours to share, and the core updates without touching either" style="max-width: 100%; border-radius: 8px;" />
</p>

| What | Where in `~/.khudi/` | Back it up? | Share it? |
| :--- | :--- | :--- | :--- |
| **Your brain** | `profiles/<name>/brain/` | Yes, weekly | Never |
| **Your setup** | `khudi.toml`, `khudi.lock` | Yes | If you like |
| **Layers you made** | wherever you keep them | With git | That is what they are for |
| **Layers you added** | `layers/` | No need, `khudi sync` fetches them | They are already public |
| **Search index** | `khudi.sqlite` | No need, it rebuilds itself | No |

## Back up

Say *"help me back up Khudi"*, or:

```bash
tar czf ~/khudi-$(date +%F).tar.gz -C ~ .khudi && touch ~/.khudi/last-backup
```

Keep the copy on another disk or an encrypted drive. The second half of that command tells Khudi that it worked, so that it stops reminding you. Once in a while, open a backup and look inside, because you can't rely on one that you have never opened.

## A new computer

Install Khudi, put `khudi.toml`, `khudi.lock`, and `profiles/` back in `~/.khudi/`, and run `khudi sync`. You will have the same memory and the same layers, at the same versions.

## Two computers

You can use [Syncthing](https://syncthing.net/) or something like it to share the `brain/` folder. There are two things to know first:

1. **Live databases do not like being synced.** Put this in a file called `.stignore` inside `brain/`:

   ```text
   people.sqlite*
   *.lock
   ```

   If you use the `people` layer, run `khudi people snapshot` on your main computer. It writes a clean copy that is safe to sync.
2. **Let one computer own the log.** On the others, add `--inbox laptop` when you use `khudi remember`. Then run `khudi merge-inbox` on the main one, so that neither overwrites the other.

Please don't count syncing as a backup. If you delete something on one computer, it disappears from both.

## Work, home, and apart

```bash
khudi init --profile work
khudi hydrate --profile work "quarterly report"
```

Each profile has its own memory. The first command makes `work` active across your connected apps. Running `khudi init` again keeps that profile. Use `khudi sync` to refresh the active profile. To switch back, run `khudi init --profile default` and start a new chat. Restart any running Khudi MCP server when you switch profiles.

## Find MCP servers across apps

Ask “Which apps have my studio servers?” or select `$mcp-profile` in Codex.
An MCP profile groups server names independently of the memory profile.
Keep your catalogue in `~/.khudi/mcp.json`. For example:

```json
{
  "servers": {"calendar": {}, "notes": {}},
  "profiles": {"studio": {"servers": ["calendar", "notes"]}}
}
```

Run `khudi mcp profiles` to see the groups and `khudi mcp profiles studio`
to compare user settings in detected apps. An optional `targets` list limits
the group to app IDs such as `codex` and `claude`. If you already have
`~/.cursor/mcp-fleet/fleet.json`, Khudi can read its names and restrictions
when there is no Khudi catalogue. Keep secrets out of the catalogue.

This is a read-only inventory. It never enables a server, reads a separate
credential file or contacts a provider. Project overrides, permissions and
live tools can differ from user settings. Check your session before relying
on a tool. Bare `khudi mcp` still serves Khudi's memory over standard input
and output.

## Updates

Khudi checks for a new version at most once a day and, if there is one, your AI mentions it. It never updates anything until you agree.

```bash
khudi update --check
uv tool upgrade khudi && khudi sync   # or: pip install -U khudi && khudi sync
khudi layer update --check            # compare Git revisions without changing files
khudi layer update                    # preview and ask in a terminal
khudi layer update example --apply    # explicitly approve one source
```

Community layers stay pinned during a Khudi upgrade. A layer check contacts the Git remote once per checkout. It reports a changed revision. Validation happens when you apply. All layers from that checkout move together. Scripts must now pass `--apply` to update layers. Add `--no-hooks` if you manage your own rules and hooks.

An update never touches your brain. If you have your own version of a skill that changed, yours stays in use, and Khudi tells you how to [compare the two](05-better-skills.md). Set `KHUDI_NO_UPDATE_CHECK=1` to switch the check off.

### Coming from 0.6

Run any `khudi` command after you upgrade. It copies the originals to `~/.khudi/backups/pre-0.7/`, then:

- moves your contacts from `codex.sqlite` to `people.sqlite`, and checks every table before it lets go of the old file. The command is now `khudi people`. `khudi codex` still works.
- turns on all six bundled layers, so no skill disappears. Remove the ones you do not use.
- gives skills shorter names, and renames your own versions to match.
- keeps anyone on your do-not-contact list blocked.

It doesn't change a single letter of your log.

If you use more than one computer, upgrade all of them before you sync.

## Leaving

Delete `~/.khudi/`, and run `uv tool uninstall khudi`. In your AI apps, remove the skills that start with `khudi-`, the `khudi` rule file or block, and any `khudi hook` lines in the app's settings. For Codex, also run `codex mcp remove khudi`. Your brain is only text, so you can take it wherever you go next.

Next, if you are curious: [under the hood](08-under-the-hood.md).
