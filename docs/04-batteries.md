# 4 · Batteries included

Memory works alone. But knowing how you like things is worth more when your AI can also *do* things, so six layers come in the box. They are useful as they are, and they are there to be taken apart: each is a working example of what you could build.

```bash
khudi layer list --all      # what is on, and what else there is
khudi layer add writing     # turn one on
khudi layer remove writing  # turn it off. What it stored stays
```

There is nothing to learn after that. Ask for what you want, and your AI picks the skill. If you like typing commands, each skill is also `/khudi-<name>`, for example `/khudi-brief`. (Installed as a plugin, it is `/khudi-day:brief`.)

## The core, always on

| Skill | Say |
| :--- | :--- |
| `setup` | *"Set up Khudi with me"* |
| `remember` | *"Remember this: never more than three options"* |
| `recall` | *"What have I said about deadlines?"* |
| `dream` | *"What patterns have you noticed about me?"* |
| `distil` | *"Look through my old chats for things I keep correcting"* |
| `migrate` | *"Bring my Cursor rules into Khudi"* |
| `make-layer` | *"Turn this into something I can share"* |

## `people`

*Who do I know at Harbour Lab? How did I meet Maya? Who could introduce me to Jordan?*

A private contact book that records how you know things. Every fact has a source, and nobody counts as a friend because they once liked a post.

| Skill | Say |
| :--- | :--- |
| `people` | *"I met Maya Lin at the Civic meetup, she builds compilers"* · *"Who can introduce me to Jordan Patel?"* |
| `social-loop` | *"Give me a one-page brief before tonight's event"* · *"Who have I drifted from?"* |

<p align="center">
  <img src="assets/diagrams/social-loop.svg" alt="The social loop: warmth, proof, bridge, option, and win, each with its own evidence" style="max-width: 100%; border-radius: 8px;" />
</p>

The loop is a ladder of evidence, not a list of leads. Most good relationships rest at Warmth, and that is a fine place to be. It exists so that your AI never tells you that you have an introduction, an invitation, or a win that did not happen. What it does not know, it shows as unknown.

## `day`

*What needs me today?*

| Skill | Say |
| :--- | :--- |
| `brief` | *"What matters today?"* Five lines: what needs you, opportunities, people, events, and what can wait |
| `inbox` | *"Triage my inbox."* Real people and invitations first, noise last |
| `calendar` | *"Any clashes next week?"* · *"I'm waiting on the plumber, don't let me forget"* |

Reading your mail or calendar needs a connection in your AI app. Khudi does not log in to anything.

## `writing`

| Skill | Say |
| :--- | :--- |
| `write` | *"Ask Sam to move Thursday by an hour"* · *"This sounds cold, warm it up"* |
| `outbox` | *"Is this safe to send?"* · *"Who hasn't replied?"* |

Short, clear sentences, and real care for the person reading. Nothing goes out until you approve that exact text, and personal messages are always yours to send.

## `research`

| Skill | Say |
| :--- | :--- |
| `research` | *"Does magnesium help with sleep?"* It looks for reviews and human trials, says how strong they are, and names the best study that disagrees |
| `verify` | *"Are you sure?"* It opens the source, runs the real test, and checks that the test can fail |

## `craft`

| Skill | Say |
| :--- | :--- |
| `make-tool` | *"We do this every Monday. Make a script"* |
| `test-tool` | *"Test this properly"* |
| `dataviz` | *"Show me this as one clear page"* |
| `delegate` | *"Split this between a few agents and bring me one answer"* |
| `retro` | *"What did we miss?"* |

## `upkeep`

| Skill | Say |
| :--- | :--- |
| `upkeep` | *"Do the weekly check-up"* |
| `own-tech` | *"Help me back this up somewhere I control"* |

## Make them yours

Each skill is one text file. To change one, tell your AI what you want different. It saves your version in `brain/skills/<name>/`, and yours wins over ours from then on, in every app and through every update.

Not sure that your change is an improvement? Say *"Test my version against the original."* [Here is how that works](05-better-skills.md).

To switch off a single skill, add it to `disabled_skills` under your profile in `khudi.toml` and run `khudi sync`.

Next: [find out if a skill helps, and make it better](05-better-skills.md).

<details>
<summary>Editable Mermaid source</summary>

```mermaid
flowchart LR
    W["1) Warmth<br/>Two-way relationships<br/>(warm vs one-way engaged)"] --> P["2) Proof<br/>Work & attendance<br/>(candidate -> confirmed)"]
    P --> B["3) Bridge<br/>Visibility, routes & intros<br/>(signal · recommended · offered · made · accepted)"]
    B --> O["4) Option<br/>Bookers & open rooms<br/>(offered · agreed · booked · attended)"]
    O --> N["5) Win<br/>Confirmed outcomes<br/>(landed)"]
    N -->|"feeds Warmth again"| W
```

</details>
