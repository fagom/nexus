---
title: Skills in a plugin
level: beginner
minutes: 13
summary: The heart of most plugins. What to put in a skill, what to leave out, and how to keep a long one light.
outcomes:
  - Split a skill into a short core and files that load on demand
  - Decide who may start a skill, you or Claude
  - Write the part that helps most, a list of traps
key_points:
  - A skill is a folder. SKILL.md is only its front page.
  - Write what Claude can't know. Leave out what it does well anyway.
  - The traps section is worth more than the instructions.
  - Skills with side effects should start only when a person asks.
references:
  - {kind: article, title: "Lessons from building Claude Code: how we use skills", url: "https://claude.com/blog/lessons-from-building-claude-code-how-we-use-skills", source: Claude blog, minutes: 11, why: "The source for several ideas in this lesson, with many examples of real internal skills."}
  - {kind: docs, title: Skill authoring best practices, url: "https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices", source: Claude docs, minutes: 20, why: "Concrete advice on length, structure and testing."}
  - {kind: docs, title: Extend Claude with skills, url: "https://code.claude.com/docs/en/skills", source: Claude Code docs, minutes: 25, why: "The full list of frontmatter fields, arguments and permissions."}
interview:
  - q: Your skill file has grown to 900 lines. What do you do?
    level: intermediate
    a: Keep the steps and the traps in SKILL.md and move the rest into separate files in the same folder, such as an API reference or examples. In SKILL.md I say what each file contains and when to read it. The body stays short whenever the skill runs, and Claude opens a file only when the task needs it. I'd also delete what Claude does well without being told.
  - q: When would you stop Claude from starting a skill by itself?
    level: intermediate
    a: When running it has an effect that somebody should choose, such as deploying, publishing or sending a message. I set disable-model-invocation to true, so that only a person can start it by name. A useful side effect is that its description no longer takes space in every session.
---
If you read through ten good plugins, you'll find that most of their value sits in skills. A hook enforces and a server connects, but a skill carries **know-how**: the way your team does a thing.

You wrote a small one in the last module. Now let's make it good.

## A skill is a folder

The file `SKILL.md` is only the front page. The folder around it can hold anything that helps with the job.

```text
skills/notes/
├── SKILL.md              the steps, kept short
├── examples.md           three good release notes
├── reference/
│   └── product-areas.md  which team owns which feature
└── scripts/
    └── merged-since.sh   lists what was merged since a tag
```

Claude reads these in stages, and each stage costs only what it must.

:::slides
title: Reading a skill in three stages
nodes:
  c: llm 0,1.5 Claude
  d: doc 4,0 Description | every session
  b: doc 4,3 SKILL.md | when it runs
  r: doc 8,3 examples.md | if needed
  s: tool 11.5,1.5 merged-since.sh | only its output
frames:
  - title: "Always: the description"
    text: One or two sentences, there from the start. This is how Claude knows the skill exists.
    links: ["d ~> c: about 40 tokens"]
  - title: "When it runs: the body"
    text: The request matches, so Claude loads `SKILL.md`. It should hold what is needed every time.
    links: ["b ~> c: a page"]
  - title: "If needed: the other files"
    text: The body says “for the tone, see examples.md”. Claude opens it only if this task needs it.
    links: ["b -> r: see", "r ~> c: a page"]
  - title: "Scripts: only the result"
    text: Claude runs the script and reads what it prints. The code itself never enters the context.
    links: ["c -> s: run", "s ~> c: 14 changes"]
:::

This idea is called **progressive disclosure**: show a little, and make the rest easy to find. It only works if the front page says what the other files are for. A file that nobody mentions is never opened.

Scripts deserve a special mention. Finding the merged changes since a tag takes several exact commands. Let Claude work them out each time and it will sometimes get them wrong. Put them in a script and the answer is the same every time.

## What to write, and what to leave out

Claude already knows how to code, how to use git, and what a changelog is. A skill that explains those things adds words and no ability. Ask one question of each sentence: **would Claude get this wrong without it?**

:::sort
prompt: Does this line belong in the release notes skill?
buckets: [Keep it, Cut it]
items:
  - {text: "“Use clear and concise language.”", into: Cut it, why: "It does that anyway, and the line is too vague to change anything."}
  - {text: "“Our customers call workspaces ‘studios’. Use that word.”", into: Keep it, why: "Claude can't know this, and it matters in every note."}
  - {text: "“Git tags mark specific points in a repository's history.”", into: Cut it, why: "It knows."}
  - {text: "“Changes behind the `beta_` flag aren't released. Leave them out.”", into: Keep it, why: "This is a trap that looks fine from the outside."}
:::

The Claude Code team, who maintain hundreds of internal skills, say that the most valuable part of any skill is the **list of traps**. Things such as:

```markdown
## Traps
- A merged change may still be off. Check `flags.yaml` before you announce it.
- "Studio" is our word for a workspace. Never write "workspace".
- The billing team's changes carry the label `customer-visible: no`. Skip those.
```

You can't write this list in advance. Each time the skill gets something wrong, add one line. After a month it is the best page of documentation your team has.

:::note
kind: tip
title: Say where, not how
text: "Give the goal and the limits, and leave some room for judgement. A skill that prescribes twelve exact steps breaks the first time a release looks different. “Group them so that a customer finds what affects them” survives more situations than “create exactly three headings”."
:::

## Who may start it?

By default both of you can: a person by typing `/release-kit:notes`, and Claude when the request matches. For some skills that's wrong.

:::compare
title: Three settings
tabs:
  - label: Both, the default
    text: |
      Good for skills that only read or draft something. If Claude starts one unnecessarily, nothing bad happens.
  - label: Only a person
    text: |
      `disable-model-invocation: true`

      For anything with an effect: deploying, publishing, sending. Nobody wants Claude to conclude that “looks ready” means “release it”.
  - label: Only Claude
    text: |
      `user-invocable: false`

      For background knowledge, such as how the old billing system works. It makes no sense as a command, but Claude should find it at the right moment.
:::

:::quiz
questions:
  - q: "A skill named `publish` pushes a release to customers. How should it start?"
    options: ["Whenever Claude thinks the work is done", "Only when a person types it", "From a hook after each commit", "It doesn't matter"]
    answer: 2
    why: "The effect reaches customers and can't be taken back quietly. That moment belongs to a person."
  - q: "Claude keeps announcing features that are switched off. What is the best fix?"
    options: ["A line in the traps section that says how to check the flag", "“Be more careful” in the description", "A longer introduction", "Rename the skill"]
    answer: 1
    why: "It names the exact mistake and the exact check. General warnings rarely change behaviour."
:::

## Commands and arguments

You'll also meet a `commands/` folder in older plugins, with one Markdown file per command. It still works. For new work use skills: they start by name in the same way and can carry extra files.

Whatever a person types after the name is passed along. In the skill you can place it with `$ARGUMENTS`:

```markdown
Write release notes for version $ARGUMENTS. If no version is given, use the
changes since the last tag.
```

So `/release-kit:notes 2.4` does what you'd expect, and the bare command still works.

:::note
kind: warning
title: Instructions don't enforce
text: "A skill is advice. Claude follows it nearly always, which isn't the same as always. If breaking a rule would hurt, such as pushing to the release branch, put it in a hook. That's the lesson after next."
:::

:::think
prompt: |
  Priya wants the release notes to go to the team's chat channel as well. Should the `notes` skill do that at the end?
answer: |
  Better to keep the two apart. Writing a draft is harmless, so Claude may start it by itself. Posting has an effect that people see. If one skill does both, you either lose the easy start or risk an unwanted post. Make a second skill, `announce`, that only a person can start and that takes the finished text. It also makes each one easier to describe and test. When a skill needs the word “and” in its description, it's often two skills.
:::
