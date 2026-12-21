# 7 · Keep it yours

In a year this folder will hold something that you could never buy again, which is a record of how you think, in your own words. It is worth looking after.

<p align="center">
  <img src="assets/diagrams/layers-and-ownership.svg" alt="Keep your brain and tool profiles private. Share the layers you make. Update Khudi separately." style="max-width: 100%; border-radius: 8px;" />
</p>

| What | Where in `~/.khudi/` | Back it up? | Share it? |
| :--- | :--- | :--- | :--- |
| **Your brain** | `profiles/<name>/brain/` | Yes, weekly | Never |
| **Your setup** | `khudi.toml`, `khudi.lock` | Yes | Keep private and review before restoring |
| **Your tool profiles** | `mcp.toml` | Yes, privately | Keep private |
| **Layers you made** | wherever you keep them | With git | That is what they are for |
| **Layers you added** | `layers/` | No need, `khudi sync` fetches them | Check with the author |
| **Search index** | `khudi.sqlite` | No need, it rebuilds itself | No |

## Back up

Say *"help me back up Khudi"*, or:

```bash
tar czf ~/khudi-$(date +%F).tar.gz --exclude=.khudi/mcp-active.json --exclude=.khudi/mcp-installed.json -C ~ .khudi && touch ~/.khudi/last-backup
```

Keep the copy on another disk or an encrypted drive. The second half of that command tells Khudi that it worked, so that it stops reminding you. Once in a while, open a backup and look inside, because you can't rely on one that you have never opened.

## A new computer

Install Khudi, put `khudi.toml`, `khudi.lock` and `profiles/` back in `~/.khudi/` and run `khudi init`. Review any local paths. If you use tool profiles, bring `mcp.toml` too. Leave the two machine-specific files below behind, even if you made a full backup.

## Three computers

Say you write on a laptop, check the proofs on a desktop and leave a little machine running overnight with an agent on it. You may like a different assistant on each. Give each computer its own Khudi installation. Choose the layers you want there and review the tools each machine may use.

![One correction travels from the laptop to the desktop and personal agent via Syncthing.](assets/portable.gif)

We tried this with three separate home folders on one Linux computer. Each had its own Syncthing process and its own Khudi setup. We shared just `~/.khudi/profiles/default/brain/`, wrote one correction on the laptop and ran `khudi sync` after the files arrived. `khudi hydrate --offline "full title paper"` returned the same words in all three. [The app checks](apps.md) are a separate test.

You can use [Syncthing](https://syncthing.net/) or something like it to share the `brain/` folder. There are two things to know first:

1. **Live databases do not like being synced.** Put this in a file called `.stignore` inside `brain/`:

   ```text
   people.sqlite*
   *.lock
   ```

   If you use the `people` layer, run `khudi people snapshot` on your main computer. It writes a clean copy that is safe to sync.
2. **Let one computer own the log.** On the others, add `--inbox laptop` when you use `khudi remember`. Then run `khudi merge-inbox` on the main one, so that neither overwrites the other.

Please don't count syncing as a backup. If you delete something on one computer, it disappears from all three.

## Work, home, and apart

```bash
khudi init --profile work
khudi hydrate --profile work "quarterly report"
```

Each profile has its own memory. The first command makes `work` active across your connected apps. Running `khudi init` again keeps that profile. Use `khudi sync` to refresh the active profile. To switch back, run `khudi init --profile default` and start a new chat. Restart any running Khudi MCP server when you switch profiles.

## Moving your connections

Your private `mcp.toml` travels with you. The selection in `mcp-active.json` and the record of entries Khudi can remove in `mcp-installed.json` belong to one computer. Exclude both JSON files from sync and restore.

Run `khudi mcp profiles` and review a profile with `khudi mcp use NAME`. Check each program, address and app. Each provider may need a fresh sign-in. You can change memory profiles without switching tools, and the other way round. [Connect your tools](connections.md) walks through an example.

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

Keep a copy of your profiles first. If you want to keep your third-party servers, leave them in the apps. Otherwise [disconnect them](connections.md#change-your-mind) while Khudi still has a record of what it installed.

Remove the `khudi` memory server from each app. In Codex you can run `codex mcp remove khudi`. Remove Khudi's skills, its rule file or marked block and its hook entries. Check for any community skills you want to keep. Restart the apps and check that they no longer try to start Khudi.

You can now uninstall the program with the same tool you used to install it, for example `uv tool uninstall khudi`. Delete `~/.khudi/` only when you have everything you want to keep.

Next, if you are curious, look [under the hood](08-under-the-hood.md).
