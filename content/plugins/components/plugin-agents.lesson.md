---
title: Subagents in a plugin
level: intermediate
minutes: 11
summary: Give your plugin a second pair of eyes, with its own instructions, its own context and only the tools it needs.
outcomes:
  - Decide between a skill and a subagent for a task
  - Define an agent with limited tools and a clear report
  - Avoid the fields that plugins may not set
key_points:
  - A subagent works in its own context and sends back a short answer.
  - Use one for heavy reading, a fresh opinion, or fewer permissions.
  - Its first message is all it knows. Say what to look at and what to report.
  - A plugin's agent can't bring its own hooks, servers or permission mode.
references:
  - {kind: docs, title: Create custom subagents, url: "https://code.claude.com/docs/en/sub-agents", source: Claude Code docs, minutes: 30, why: "Every field, with example agents to copy."}
  - {kind: docs, title: "Add components: agents", url: "https://code.claude.com/docs/en/plugins/components", source: Claude Code docs, minutes: 5, why: "How agents in a plugin are named, and which fields are ignored there."}
  - {kind: article, title: How we built our multi-agent research system, url: "https://www.anthropic.com/engineering/multi-agent-research-system", source: Anthropic Engineering, minutes: 20, why: "What goes wrong when agents get vague instructions, and how to write better ones."}
interview:
  - q: Why does a reviewer work better as a subagent than as a skill?
    level: intermediate
    a: A skill runs in the main conversation, where Claude has just spent an hour deciding that this design is right. A subagent starts with an empty context and sees only the change and the instructions. That gives a less biased view. It also keeps all the reading out of the main context, so only the findings come back.
  - q: What do you put in the prompt of a plugin's agent, knowing that you never see the project it runs in?
    level: advanced
    a: The role, what to read first, what counts as a finding, what to ignore, and the exact form of the report. I tell it to look for the project's own rules rather than assume mine. I limit the tools to reading, and I state what to do when nothing is wrong, since otherwise it will invent something to report.
---
Claude wrote the release notes. They're accurate and tidy, and slightly wrong in a way it can't see: one line says "improved token refresh handling", and no customer knows what that means.

The author is the worst person to spot this. So the second part of `release-kit` is a reader who has never seen the code.

## What a subagent is good for

A **subagent** is a separate Claude with its own instructions and its own empty context. The main session hands it a task, and it works alone and returns one answer.

:::slides
title: A fresh reader
nodes:
  m: llm 0,1.5 Main session | wrote the notes
  c: agent 5,1.5 customer | empty context
  n: doc 9,0 The draft
  g: doc 9,3 Product glossary
frames:
  - title: A task is handed over
    text: "The main session asks: “Read this draft as a customer. What is unclear?” The reader knows nothing of the last hour."
    links: ["m ~> c: read this draft"]
  - title: It does its own reading
    text: It opens the draft and the glossary. All of that stays in its own context.
    links: ["n ~> c", "g ~> c"]
  - title: Only the findings come back
    text: Three lines return to the main session. The pages it read don't.
    links: ["c ~> m: 3 unclear lines"]
:::

There are three good reasons to use one:

- **A fresh opinion.** Reviewing, criticising, testing.
- **A lot of reading for a small answer.** Searching logs, or checking 60 files for one pattern.
- **Fewer permissions.** An agent that can only read can't break anything.

If none of these applies, a skill is simpler. A subagent starts cold, and that costs time and tokens each time.

:::sort
prompt: Skill or subagent?
buckets: [Skill, Subagent]
items:
  - {text: "Write a migration the way our team does", into: Skill, why: "The main session needs the know-how, and needs to see the result."}
  - {text: "Check a finished change for security problems", into: Subagent, why: "A fresh look is worth more than the author's own."}
  - {text: "Find which of 200 log files mentions this order", into: Subagent, why: "Much reading, one short answer."}
  - {text: "How to name branches here", into: Skill, why: "A few lines of know-how. Starting an agent for that would be wasteful."}
:::

## The file

An agent is one Markdown file in `agents/`. The top part describes it and the body becomes its instructions.

```markdown
---
name: customer
description: Reads release notes, emails or help pages as a customer would and lists what is unclear. Use after drafting text for customers.
model: haiku
tools: Read, Grep, Glob
---
You are a customer of this product. You use it every day and have never seen
its code.

Read the text you are given. For each line, ask: would I know what changed for
me, and what I can do now?

Report at most five problems, the worst first:
- the line, quoted
- what is unclear about it
- a clearer version

If the text is clear, say so in one sentence. Don't invent problems.
```

Four details make this one work:

1. **The description says when.** Claude picks agents in the same way as skills, by reading it.
2. **The tools are limited.** It can read and search, and nothing else. A reader has no reason to edit.
3. **The report has a shape and a limit.** Without "at most five", a reviewer tends to return a page.
4. **There's a way to find nothing.** Asked to find problems, a model finds problems, even in perfect text. Give it permission to stop.

The model is a choice too. A small, quick one is enough for reading a page as a customer. For a security review you'd want a strong one.

:::quiz
questions:
  - q: "Your reviewer agent always reports exactly five issues, some of them silly. What do you change?"
    options: ["Ask for ten", "Give it more tools", "Use a longer description", "Tell it what to do when there's nothing wrong"]
    answer: 4
    why: "It treats the number as a target. Say that fewer is fine, and that “no problems” is a valid answer."
  - q: "What does the subagent know about your conversation?"
    options: ["Everything", "The last ten messages", "Only what the main session writes in the task", "Whatever is in the plugin"]
    answer: 3
    why: "It starts empty. If the task says “check the draft” without saying which draft, it has to guess."
:::

## What changes inside a plugin

The agent gets the plugin's name in front, like everything else: `release-kit:customer`. A person can call it directly by typing `@agent-release-kit:customer`.

And a few fields that work in your own agents are **ignored** in a plugin's agents: `permissionMode`, `hooks`, `mcpServers` and `initialPrompt`.

There's a good reason. Those fields can widen what an agent is allowed to do, and somebody who installs your plugin shouldn't have to search each agent file for such surprises. Hooks and servers belong at the top level of the plugin, where they're easy to see.

:::note
kind: tip
title: You don't know the project
text: |
  Your own agents can say “our tests are in `spec/`”. A plugin's agent runs in places you've never seen. Write instructions that **discover**: “look for a glossary or style guide, and follow it if there is one”. Assumptions about folder names are the most common reason that a shared agent disappoints.
:::

## Working with a skill

Agents are at their best when a skill calls on them at the right moment. The `notes` skill can end like this:

```markdown
5. When the draft is ready, ask the `release-kit:customer` agent to read it.
   Fix what it finds. Do this once, not in a loop.
```

Notice "once". Two agents can be polite to each other for a very long time, and each round costs money. State when to stop.

:::order
prompt: Put a sensible release notes run in order.
items:
  - A script lists what was merged
  - The main session drafts the notes
  - The customer agent reads the draft with fresh eyes
  - The main session fixes what was unclear
  - A person approves the text
why: "Exact work first, by script. Then judgement, then a fresh view, and the last word goes to a person, because customers will read it."
:::

:::think
prompt: |
  A teammate proposes five agents for `release-kit`: a planner, a writer, an editor, a fact checker and a publisher. What's your reaction?
answer: |
  Each handover loses information, because every agent knows only what it is told. The writer, the editor and the planner need the same knowledge, so splitting them mostly adds translation errors and cost. Keep the writing in the main session. A fact checker might earn its place, as it does a different job: compare each line with the merged changes, without knowing what the author meant. Publishing is an action and belongs to a person. So perhaps two agents, and only if a trial shows that the second one catches things the first one doesn't.
:::
