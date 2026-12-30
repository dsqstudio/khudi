# 9 · Keep it yours

You can try another model without moving a single file. In an app you have already connected, choose the model and start a fresh chat. Ask it about something you settled last week. A different model may make something quite different of your words. That is part of the pleasure of asking.

For a new app on the same computer, install and open it, run `khudi sync`, then start a fresh session. Check the [app table](apps.md). Some apps can read a skill, some can call a tool, and some can do both. A vendor's chat history and subscriptions stay with the vendor.

## The folder

<p align="center">
  <img src="assets/diagrams/layers-and-ownership.svg" alt="Keep your brain and tool profiles private. Share the layers you make. Update Khudi separately." style="max-width: 100%; border-radius: 8px;" />
</p>

The part worth taking to another computer looks like this by default.

```text
~/.khudi/
├── khudi.toml                 your choice of layers and active profile
├── khudi.lock                 pins for layers from Git, if any
├── mcp.toml                   private tool definitions, if any
└── profiles/
    └── default/
        └── brain/             your words, personal skills and data
```

There can be more than one brain. When we say `brain/` in this book we mean the one belonging to the profile you are using. The list of layers is common to them all. A profile can turn individual skills off. Your choice of tools is independent of both.

## A new computer

1. Install Khudi. Copy the files above privately from a machine you trust, preserving the folder names. Bring only the profiles you need. Read the settings before using them, especially any commands, paths and sources of layers. Bring local layers and any brain you keep elsewhere separately.
2. Run `khudi init`. Bundled layers come with the program. Khudi fetches missing Git layers at the revisions in your lock file, so you need access to their repositories. If the old drive is still mounted, the new installation still gets its own checkout.
3. Run `khudi mcp profiles`. To connect a set of tools, [review it here](#moving-your-connections). Check `khudi help`, `khudi doctor` and your new app's own list of skills and tools.

For a computer you already use, compare the files first. Replacing a setup can change the active profile. Replacing a log can lose a year of conversations about how you like to work.

## Three computers

Say you write on a laptop, check the proofs on a desktop and leave a little machine running overnight with a personal agent on it. Each can run several apps. You might give the agent the Research layer and access to a library and see no earthly reason to give it your address book.

Set up each computer once. If you want the same memory tomorrow, use your own way of moving files between trusted machines. **`khudi sync` applies the files on this computer.** It makes no copies over the network for you.

- **Memory.** Share only the brain you intend to share. It can include private notes, skills, executable tools and layer data. For an agent you trust with less, give it a separate profile and copy only that profile. Keep live databases and lock files out of the transfer.
- **Skills.** Copy the reviewed layer list and pins when setting up a fresh machine. To pass on one new layer later, add it by name on each machine. Keep local checkouts (`layers/`), app receipts (`installed.json`) and the search index (`profiles/default/khudi.sqlite`) local.
- **Tools.** Bring the definitions you want from `mcp.toml`. Choose the tool profile and sign in on each machine. Keep credentials out of the file.

### One way to keep the words together

We tried [Syncthing](https://syncthing.net/) with three separate home folders on one Linux computer. Each ran its own copy of Syncthing. We shared just `~/.khudi/profiles/default/brain/`, saved “Use the full title of each paper.” on the laptop and ran `khudi sync` after the files arrived. `khudi hydrate --offline "full title paper"` returned the same words in all three. You can try the same exercise with a private file transfer.

For Syncthing, put these exclusions in `.stignore` inside the shared brain on **each** computer.

```text
people.sqlite*
*.lock
```

If you use People, run `khudi people snapshot` on the computer that owns your contacts. The snapshot is a copy you can transfer. It won't merge two address books.

Let one computer write the log. For example, use the laptop for that. On the desktop save a note with `khudi remember "Show the original title." --call "Citing papers." --inbox desktop`. Give the agent its own `--inbox agent`. Once the files arrive, run `khudi merge-inbox` on the laptop and let the changes travel back before writing again. Ordinary saves through MCP write directly to the log. They don't choose an inbox for you. Avoid simultaneous edits, including edits by unattended agents.

## Back up

In a year this folder will hold something that you could never buy again, which is a record of how you think, in your own words. It is worth looking after.

Close anything writing to the files first. For a local archive of the usual folder, run this in a private directory.

```bash
(umask 077 && tar czf khudi-$(date +%F-%H%M%S).tar.gz -C ~ .khudi) && touch ~/.khudi/last-backup
```

Keep a copy on another disk and test that you can open it. Back up external folders too. Restore the parts in the tree above. Sync alone won't save you from deleting the same file on three computers.

## Work, home, and apart

```bash
khudi init --profile work
khudi hydrate --profile work "quarterly report"
```

Each profile has its own memory. The first command makes `work` active across your connected apps. Running `khudi init` again keeps that profile. Use `khudi sync` to refresh the active profile. To switch back, run `khudi init --profile default` and start a new chat. Restart any running Khudi MCP server when you switch profiles.

## Moving your connections

Your private `mcp.toml` can travel with you. Khudi keeps the [approval and its record of installed entries](08-under-the-hood.md#mcp) outside the folder. Copying your setup to a fresh computer leaves third-party servers off.

Run `khudi mcp profiles` and review a profile with `khudi mcp use NAME`. Check each program, address and app. Each provider may need a fresh sign-in. You can change memory profiles without switching tools, and the other way round. [Connect your tools](connections.md) walks through an example.

## Updates

If you installed Khudi with `uv tool install khudi`, interactive setup or a notice to your AI can ask once on this computer. Nothing installs automatically until you say yes. You can decide later.

```bash
khudi update --auto on       # enable daily stable upgrades and sync
khudi update --auto status   # check the setting and last recorded result
khudi update --auto off      # stop upgrades and remove the scheduled job
```

This uses a systemd user timer on Linux or a LaunchAgent on macOS. It runs around 10 am local time when your user session is available. The job runs uv outside your chats. It excludes pre-releases and runs the new version’s `khudi sync` after an upgrade. This refreshes skills, rules, hooks and approved MCP settings. It can also connect newly detected apps. If you maintain these settings yourself, leave it off. Disable the job before uninstalling or moving the installation.

Only standard unpinned uv tool installations are eligible. Use the original installer for pip, custom sources, editable installs and pinned versions. No automatic Git pulls. Community layers stay pinned. Enabling one machine leaves other machines alone.

With automatic installation off, an online Claude Code hook or a normal text lookup in the terminal can check for updates and pass a notice to your AI. Successful online checks are cached for 24 hours. Codex’s offline hook and MCP can use that cache, but neither checks PyPI itself.

Run `khudi update --check` to refresh the result now. Use the same installer you used originally. For a standard uv tool install, `khudi update --apply` upgrades and syncs once. For a Git checkout, run `khudi update --apply`, then `khudi sync` with the new version. If a plugin pins Khudi, update the plugin. Restart your app and verify with `khudi --version` and `khudi doctor`.

```bash
khudi update --check
uv tool upgrade khudi && khudi sync   # or: pip install -U khudi && khudi sync
khudi layer update --check            # compare Git revisions without changing files
khudi layer update                    # preview and ask in a terminal
khudi layer update example --apply    # explicitly approve one source
```

Community layers stay pinned during a Khudi upgrade. A layer check contacts the Git remote once per checkout. It reports a changed revision. Validation happens when you apply. All layers from that checkout move together. Scripts must now pass `--apply` to update layers. Add `--no-hooks` if you manage your own rules and hooks.

An update never touches your brain. If you have your own version of a skill that changed, yours stays in use, and Khudi tells you how to [compare the two](05-better-skills.md). Set `KHUDI_NO_UPDATE_CHECK=1` to skip automatic checks in that process. To stop the separate daily job, use `khudi update --auto off`.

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

Run `khudi mcp profiles` to find this installation’s local state directory. If you are leaving, remove that directory after disconnecting the tools. Otherwise reinstalling at the same path can reuse your earlier choices.

You can now uninstall the program with the same tool you used to install it, for example `uv tool uninstall khudi`. Delete `~/.khudi/` only when you have everything you want to keep.

Next, if you are curious, look [under the hood](08-under-the-hood.md).
