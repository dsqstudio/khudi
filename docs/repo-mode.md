# 8 · Share project decisions

Your API sends prices in cents. When it returns `1250`, the shop and the mobile app should both display **$12.50 AUD**. Where should you tell your AI what the number means?

Keep the decision in the API repository. Choose which other repositories can look it up. When you work on a checkout screen, your AI can find the rule and see where it came from. Your personal notes stay on your computer.

| What you need | Where to start |
| :--- | :--- |
| Let teammates use a decision in the same repository | [Record a case](#record-a-case) |
| Use a rule from one other repository | [Link a single checkout](#link-a-single-checkout) |
| Review several checkouts together | [Review a workspace](#review-a-workspace) |
| Find out why a rule is missing | [Check a lookup](#check-a-lookup) |
| Update or withdraw a rule | [Change what you share](#change-what-you-share) |

## Record a case

A **case** is a short Markdown file with a decision, its source and any exceptions. Anyone who can read the repository can read the file. Give the team the decision in words you are happy to commit.

Run `khudi repo init` inside each Git repository you want to use. It creates the missing files and leaves existing ones alone.

```text
api/
└── .khudi/
    ├── repo.toml       File format
    ├── README.md       Notes for contributors
    └── cases/          One Markdown file per decision
```

In `api`, record the pricing rule.

```sh
khudi remember "The API sends prices in cents." --repo \
  --surface price --share-with shop --share-with mobile
khudi lint --repo
```

Use `--surface` to name the field, path or operation that should bring the rule up. The two `--share-with` flags name repositories that may use it. Check the exact names with `khudi repo status`. **Leave both flags out** for a decision that belongs only in `api`.

For a real decision, add a reference your team can check with `--source "PR #412"`. Use `--context`, `--limits` and `--counterexample` when the rule has exceptions. Commit the case through your usual review process. Git carries the file to your teammates. Each person chooses whether to use it locally.

### Use a decision you already saved

Run `khudi repo share --list` to find a personal entry. Replace the sample ID and source below. Inspect the draft before writing it.

```sh
khudi repo share 2026-12-27-price-units --source "PR #412" --dry-run
khudi repo share 2026-12-27-price-units --source "PR #412"
```

Khudi replaces personal quotations with `quote: house text` and removes private chat references and personal metadata. Read the remaining text for sensitive details. An intentionally attributed team quote needs `--keep-quote` and `--author`. Only cases written as house text can travel across repositories.

To offer an existing case to other repositories, put these fields below its decision. Use each label once, at the start of a line. Leave out quoted passages and fenced examples.

```text
**Surface:** price
**Share with:** shop, mobile
```

## How teammates pick it up

A new clone starts with project memory off. From inside the repository, run `khudi repo review`. Read the files, including any instructions an AI might follow. If you approve them, run `khudi repo trust`. That pins the exact file contents on this computer. A teammate can make a different choice.

For one repository, you are done. For several new clones you can also [review initial trust together](#review-a-workspace).

## Share a case across repositories

A **project link** lets a receiving checkout look up approved cases in one other local checkout. The original stays in `api/.khudi/cases/`. The shop and mobile app keep their own cases. Neither can forward a case from `api` to a third repository.

```mermaid
flowchart TD
    api["api/.khudi/cases/<br/>Prices are in cents"]
    api -->|Approved for| shop["shop<br/>Web checkout"]
    api -->|Approved for| mobile["mobile<br/>App checkout"]
```

Choose **one** of the following routes. Both use the same lookup and the same checks. T3 Code is optional.

### Review a workspace

Start in the folder containing `api`, `shop` and `mobile`. Each is a Git repository with its own `.khudi/` folder. The pricing rule lives in `api`.

**1. Review the files in fresh clones.** Skip this step if you already granted pinned trust in each repository.

```sh
khudi project review api shop mobile --trust
```

The preview groups identical files and lists every path. Review all the files, including local decisions that stay in their own repository. If you agree, run the confirmation command Khudi prints. This grants initial trust only. It leaves previous approvals alone and creates no links.

**2. Choose who can use the pricing rule.**

```sh
khudi project review api shop mobile
```

Read the first path as the **source** and the rest as **recipients**. The preview shows the rule once and lists both links with the exact paths. To leave out the mobile app, run the preview again with just `api shop`.

**3. Confirm the preview you want.** Run the printed command with its `--confirm` token. Khudi rechecks the proposal before saving the links together. If a checkout or proposed revision changed, preview again. You can now [test the result](#check-a-lookup).

### Link a single checkout

The original command still works. After reviewing and trusting both repositories, run this **inside shop**.

```sh
khudi project link ../api
```

Read the preview and run the printed confirmation command if you agree. A workspace review keeps an individual link to that source unchanged. To update it, repeat the individual review. To move it into a group, unlink it first.

### Several teams or repeated checkouts

A JSON file can describe several groups. Create `links.json` beside the folders it names. Each source must offer cases to its recipients. The paths below select two different copies of `shop`.

```json
{
  "groups": [
    {"source": "a/api", "recipients": ["a/shop", "a/mobile"]},
    {"source": "b/api", "recipients": ["b/shop"]}
  ]
}
```

```sh
khudi project review --file links.json
```

Add `--trust` for the separate initial review. Use `--json` for structured output. A preview with changes includes a token. Keep reviews local because they can include full file contents and paths.

Paths are relative to the file. You can also name a parent repository and its nested children. List each receiving checkout once. Khudi never watches the file, scans for new clones or grants future approval by name. Omitting a path preserves its current link. [See the 315-checkout test](apps.md#workspace-review).

## Check a lookup

From `shop` or `mobile`, try these requests.

```sh
khudi project status
khudi hydrate "Format the price at checkout"
khudi hydrate "Change the checkout font"
```

The first lookup should return a **Project example** with the pricing rule and source. The second should leave it out. Your AI can use the rule to write the conversion. Khudi itself does no currency conversion.

| If you see | Check |
| :--- | :--- |
| No link | Run `khudi project status` in the exact receiving checkout. A second clone with the same name needs its own approval. |
| No approved cases | Check `khudi repo status` in the source, the spelling of `Share with` and any edits awaiting review. Both ends need pinned trust. |
| An access hint | Open both repositories or a parent folder you intend the agent to access. Pass a directory inside the receiving repository as `cwd`. |
| Equally good matches | Name the field or add words from the decision. Khudi skips ambiguous matches. |
| A missing exception | Keep the decision and its qualifications short. If they cannot fit together Khudi skips the example. |

An explicit lookup can name several interfaces, such as `price` and `tax_code`. Khudi can return one clear match for each in request order. A prompt hook can add at most one linked example. Personal and local matches have first use of the space. A case can also match a topic. Without a surface or topic, at least three words from the decision or observation must match.

### Use it in your AI app

- **Claude Code and Codex** can use prompt hooks when enabled. Include the field or error in your request. Khudi does not monitor your files or build logs.
- **MCP clients** can call `khudi_hydrate`. Pass `cwd` inside the receiving repository, especially with multiple folders open. If your app supplies workspace roots, they must cover both checkouts. Access pauses during a refresh. For a client without roots, pass `cwd` or start `khudi mcp --cwd .` in the receiving repository.
- **[T3 Code](connections.md#t3-code)** supports [explicit lookups](apps.md#t3-code). Run `khudi mcp t3` to check existing connections. A project link adds no MCP server. A T3 connection can give other agents access to the connected personal profile. It grants no repository trust.

## Change what you share

**Edit a rule.** Once the edit reaches a checkout, the changed version waits for approval. Unchanged approved cases remain available. Run `khudi repo review` in the source, then `khudi repo trust` if you agree. Repeat the link review. A workspace preview shows added, changed, restored and removed revisions with their fingerprints.

**Stop sharing.** In a receiving repository run `khudi project unlink`. To review several removals together, run `khudi project review --remove shop mobile` from their parent. A plan can also include `"remove": ["a/mobile"]` alongside `groups`. Group removals apply only to workspace links. Removing a link keeps local cases and file trust. Use `khudi repo untrust` to withdraw file trust and associated links.

**Retire a decision at its source.** Remove the recipient from the case or run `khudi repo supersede ID` with the actual case ID. Supply a new `--call` and `--source` to record a replacement. Commit the change. Offline clones need to receive it. Previous chat messages stay in those chats.

## Is repository case law safe from prompt injection?

Treat every case as text an AI may follow. Read the content before granting trust. In a pull request, run `khudi lint --repo` to check the format, sources, citations, personal quotations, hidden characters and common secret patterns. It works in CI without a personal Khudi folder. A clean result cannot tell you whether the advice is sound.

- **File trust** applies to a Git repository on this computer. Linked worktrees share the trust record and have separate search indexes. Independent clones need separate approvals. The optional `khudi repo trust --follow` reads committed files from the current Git revision and accepts future commits. Cross-repository sharing requires pinned files at both ends.
- **Links** belong to exact worktrees. A replacement clone needs fresh link approval. The receiving index never stores a copy of the linked case. Recipient names filter recall. Git permissions still govern who can read the original files.
- **Personal memory** stays separate. Khudi ignores a repository's `WISDOM.md`, tools and skills. A repository may add a `playbooks.md` with up to 20 lines per topic, citing its own cases. Share reusable skills through a [layer](06-layers.md).
- **Approval** happens in the terminal. An agent can draft an unstaged change via `khudi_append` or `khudi_supersede` with explicit confirmation and a `repo_path` inside an initialised repository. Those tools cannot grant trust or approve a link.

Next, [keep your memory portable](07-keep-it-yours.md).
