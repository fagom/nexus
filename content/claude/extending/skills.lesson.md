---
title: Skills
level: intermediate
minutes: 14
summary: Write a procedure once, and let Claude load it when the task calls for it. A skill is a folder with a text file, and the craft is in what you leave out.
outcomes:
  - Write a SKILL.md with a description that fires at the right time
  - Decide who may start a skill, you, Claude or both
  - Use supporting files, arguments and live data
key_points:
  - The description decides whether a skill is ever used. Say what it does and when to use it.
  - A skill loads in three layers, first the description, then the instructions, then extra files.
  - Anything with side effects, such as a deploy, should start only when you type its name.
  - Test a skill like code, with a few real requests that should trigger it and a few that shouldn't.
references:
  - {kind: docs, title: Extend Claude with skills, url: "https://code.claude.com/docs/en/skills", source: Claude Code docs, minutes: 30, why: "Every field, with examples and troubleshooting."}
  - {kind: article, title: Equipping agents for the real world with Agent Skills, url: "https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills", source: Anthropic Engineering, minutes: 12, why: "Why skills are folders, and how loading in layers works."}
  - {kind: docs, title: Agent Skills standard, url: "https://agentskills.io", source: agentskills.io, why: "The open format, so the skills you write also work in other tools."}
  - {kind: code, title: anthropics/skills, url: "https://github.com/anthropics/skills", source: GitHub, why: "Real skills to read and borrow from, including one that helps you write skills."}
interview:
  - q: A skill never triggers by itself. How do you debug it?
    level: intermediate
    a: Check that it is listed at all, then read the description as if you knew nothing else. It should contain the words a user would really type and say when to use the skill. Check that model invocation isn't turned off and that no similar skill competes with it. Calling it by name shows whether the body works, which separates the two problems.
  - q: What is progressive disclosure in the context of skills?
    level: intermediate
    a: Loading information in layers as it is needed. The model always sees a one-line description, loads the instructions when the task matches, and opens extra files or runs scripts only when the instructions point to them. So a skill can hold a lot of knowledge at almost no cost while it isn't in use.
---
A skill is a folder with a file named `SKILL.md` in it. That is all of the technology. The interesting question is why such a small thing changes how you work, and what separates a skill that gets used from one that gathers dust.

## Your first skill

Suppose you write a summary of your changes before every pull request, always in the same shape. Create `.claude/skills/pr-summary/SKILL.md`:

```markdown
---
name: pr-summary
description: Writes a pull request description from the current branch.
  Use when the user asks for a PR description, a summary of their
  changes, or is about to open a pull request.
---
Read the diff against main and the commit messages.

Write three parts:
1. What changes for the user, in one or two sentences
2. How to test it, as steps someone else can follow
3. Risks, only if there are real ones

Don't list files. The reviewer can see those.
If the branch mixes two unrelated changes, say so first.
```

Now there are two ways to start it. You can type `/pr-summary`, or simply say "write up my changes for a PR", and Claude finds it through the description.

| Where you put it | Who gets it |
|---|---|
| `~/.claude/skills/<name>/` | You, in every project |
| `.claude/skills/<name>/` | Everyone on this project, through git |
| Inside a plugin | Everyone who installs the plugin |

## Three layers

Why not put this in `CLAUDE.md`? Because of when it loads.

:::slides
title: What Claude sees, and when
nodes:
  s: agent 0,1.5 Session
  d: note 3.4,0 Description | always
  b: doc 6.6,1.5 SKILL.md | when it matches
  f: dataset 9.8,0.4 checklist.md | if needed
  x: tool 9.8,2.6 check.sh | runs, isn't read
frames:
  - title: Layer 1, one line
    text: At the start of a session Claude sees the name and description of each skill. A few dozen tokens each.
    links: ["d ~> s: name + description"]
  - title: Layer 2, the instructions
    text: When your request matches, the whole `SKILL.md` is loaded into the conversation and stays there.
    links: ["b ~> s: full text"]
  - title: Layer 3, extra files
    text: The instructions can point to more, such as a long checklist or an example. Claude opens it only if this case needs it.
    links: ["f ~> b: read on demand"]
  - title: Scripts cost only their output
    text: Claude runs a script without reading it. Two hundred lines of exact logic cost you just the ten lines it prints.
    links: ["x ~> b: output only"]
    all: true
:::

This is called **progressive disclosure**. It allows a skill to hold a whole handbook without weighing on sessions that don't need it. Keep `SKILL.md` itself under about 500 lines, and move details to files beside it.

## The description does the heavy lifting

Claude chooses skills by reading descriptions. A vague one is never picked, or always.

:::compare
tabs:
  - label: Too vague
    text: |
      `description: Helps with databases.`

      Helps how? It could match any question about data, and says nothing about when to use it.
  - label: Too narrow
    text: |
      `description: Runs migrate-v2.sh with --dry-run.`

      Nobody asks for it in those words, so it never fires.
  - label: Just right
    text: |
      `description: Creates and checks database migrations. Use when adding, changing or removing a table or column, or when a migration fails.`

      It says **what** and **when**, in words people really use.
:::

:::quiz
q: Your team has a skill for writing release notes. Which description will work best?
options:
  - "Release notes."
  - "A very helpful, comprehensive tool for all your documentation needs."
  - "Generates markdown."
  - "Writes release notes from merged pull requests. Use when preparing a release or when asked what changed since the last version."
answer: 4
why: It names the job and the moments that should trigger it, including a phrase a person might really say.
:::

## Who may start it?

By default, both you and Claude can start a skill. Two settings change that:

- `disable-model-invocation: true` means **only you** can start it, by typing its name. Use this for anything with consequences, such as deploying or sending messages.
- `user-invocable: false` means **only Claude** uses it. It suits background knowledge that makes no sense as a command.

:::note
kind: warning
title: A deploy should never be a good guess
text: If Claude can start a skill by itself, one day it will do so because your sentence sounded close enough. For anything you'd be sorry about, keep the trigger in your own hands.
:::

:::sort
prompt: Who should be able to start each skill?
buckets: [Only you, Only Claude, Both]
items:
  - {text: "Deploy to production", into: Only you, why: "It has serious consequences. You choose the moment."}
  - {text: "How our old payment system behaves", into: Only Claude, why: "Useful background when working there, but not an action."}
  - {text: "Explain a file with a diagram", into: Both, why: "Harmless, and useful either way."}
  - {text: "Post the weekly report to Slack", into: Only you, why: "Other people see the result."}
:::

## Arguments and live data

A skill can take input. In `/fix-issue 1234`, the text after the name replaces `$ARGUMENTS` in the instructions.

It can also run a command **before** Claude reads it, and paste in the result. Put the command in backticks after an exclamation mark:

```markdown
---
name: standup
description: Drafts my standup update from yesterday's commits
disable-model-invocation: true
---
My commits since yesterday:

!`git log --since=yesterday --oneline --author="$(git config user.email)"`

Write a standup update in three short bullet points.
Leave out merge commits.
```

Claude never sees the command, only its output. That saves a step, and the facts are always there.

One more setting is worth knowing: `context: fork` runs the skill in a **subagent**. The work happens in a separate context, and your session gets the result. That is a good choice for a skill that reads a lot.

## Write less, and test it

New authors tend to explain too much. Claude knows what a pull request is. Your skill should hold what it **can't** know: your format, your exceptions, the step everyone forgets.

:::order
prompt: A reliable way to build a skill. Put the steps in order.
items:
  - Do the task once with Claude, correcting it as you go
  - Ask Claude to turn the session into a skill
  - Cut everything it would have done right anyway
  - Try requests that should trigger it, and some that shouldn't
  - Fix the description or the steps, based on what you saw
why: Starting from a real session means the skill contains the corrections you truly needed. The tests tell you whether it fires at the right time.
:::

Claude Code ships with useful skills to learn from, such as `/code-review`, `/debug` and `/verify`. Skills also follow an open standard, so a folder you write for Claude Code can work in other agents that support it.

:::read
title: Equipping agents for the real world with Agent Skills
url: https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills
source: Anthropic Engineering
minutes: 12
why: "Read the section on developing and testing skills, and the warning about installing skills from strangers."
:::

:::think
prompt: |
  You find a popular skill online for formatting reports. What should you check before installing it?
answer: |
  A skill is instructions plus code that will run **with your access**. Read `SKILL.md` and every script. Look for commands that run on loading (the `!` lines), network calls, and instructions that have nothing to do with reports. Check `allowed-tools`, since it can let the skill run tools without asking you. If that is more than you want to read, that tells you something too.
:::
