# 4 · Batteries included

Some people come to Khudi for a single skill a friend has sent them. Others spend months quite happily using memory alone. Either way, there are six layers in the box. You are welcome to take them apart. Each one is a working example of something you could make and pass on.

```bash
khudi layer list --all      # what is on, and what else there is
khudi layer add writing     # turn one on
khudi layer remove writing  # turn it off. What it stored stays
```

Just ask in plain English. Say “Khudi help” to see examples for your active profile. Shortcuts depend on the app. With the day layer enabled, try `$brief` in Codex or `/khudi-brief` in Claude Code after sync.

## The core, always on

| Skill | Say |
| :--- | :--- |
| `mcp-profile` | *"Which of my AI apps have access to my calendar, and which ones have only the library?"* |
| `khudi` | *"Khudi help"* |
| `setup` | *"Set up Khudi with me"* |
| `remember` | *"Please remember that I like to see at most three options when I am choosing a venue."* |
| `recall` | *"What have I said about deadlines?"* |
| `dream` | *"What patterns have you noticed about me?"* |
| `distil` | *"Look through my old chats for things I keep correcting"* |
| `migrate` | *"Bring my Cursor rules into Khudi"* |
| `make-layer` | *"Please turn the way we prepare a weekly report into a layer I can share with my team."* |
| `improve` | *"Our meeting notes keep giving people jobs that have been cancelled. Can we turn that mistake into a test and improve the skill?"* |

## `people`

*Who do I know at Harbour Lab? How did I meet Maya? Who could introduce me to Jordan?*

This is a private contact book that also records how you know each thing in it. Every fact has a source, and nobody counts as a friend because they once liked a post.

| Skill | Say |
| :--- | :--- |
| `people` | *"I met Maya Lin at the Civic meetup, she builds compilers"* · *"Who can introduce me to Jordan Patel?"* |
| `social-loop` | *"Give me a one-page brief before tonight's event"* · *"Who have I drifted from?"* |

<p align="center">
  <img src="assets/diagrams/social-loop.svg" alt="The social loop: warmth, proof, bridge, option, and win, each with its own evidence" style="max-width: 100%; border-radius: 8px;" />
</p>

The loop is about building real social capital, and it has nothing to do with sales. Its five parts feed one another, and one good evening can bring several at once. Each part asks what really happened and how you know, so that your AI never tells you about an introduction, an invitation, or a win that didn't take place. Whatever it doesn't know, it shows as unknown. Most good relationships rest at Warmth, and that is a fine place to be.

## `day`

*What needs me today?*

| Skill | Say |
| :--- | :--- |
| `brief` | *"What matters today?"* Five lines: what needs you, opportunities, people, events, and what can wait |
| `inbox` | *"Triage my inbox."* Real people and invitations first, noise last |
| `calendar` | *"Any clashes next week?"* · *"I'm waiting on the plumber, don't let me forget"* |
| `outbox` | *"Is this safe to send?"* · *"Who hasn't replied?"* |

These four are how one real person keeps their days in order, with the private parts taken out. The method suits most people. The labels are theirs, so the first time you use it, your AI asks for yours.

Your AI app needs its own connection to your mail or calendar for this, because Khudi never logs in to anything.

## `writing`

| Skill | Say |
| :--- | :--- |
| `write` | *"Ask Sam to move Thursday by an hour"* · *"This sounds cold, warm it up"* |

The writing skill joins two traditions. One is Simplified Technical English (ASD-STE100), made so that nobody could misread an aircraft manual, and it keeps every page short and clear. The other comes from negotiation, with models such as DEAR and AAA, and it makes sure that your reader feels understood and that you still ask for what you need.

It knows five kinds of message beyond a plain note. *Asking* is for when you want a yes that matters. *Refusing* keeps a no short, warm, and clear, and *apologising* owns a mistake and puts it right. An *action* message asks for one thing with the least possible effort for the reader. A *pack* holds a short list of decisions with the evidence in a table. It writes as you, or as your agent in practical matters if you prefer, and then it takes care to cost the other person as little time as possible. Nothing goes out until you approve that exact text, and personal messages are always yours to send.

## `research`

The [research walkthrough](connections.md#try-a-research-question) shows how to use Consensus for the first search, expand it with OpenAlex and check which claims the papers support.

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
| `upkeep` | *"Do the weekly check-up"* · *"Help me back this up somewhere I control"* |

## Make them yours

Each skill is one text file. If you would like one to work differently, tell your AI, and it saves your version in `brain/skills/<name>/`. From then on yours is used in every app, and updates leave it alone.

If you are not sure that your change is an improvement, you can say *"Test my version against the original."* The next chapter explains [how that works](05-better-skills.md).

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
