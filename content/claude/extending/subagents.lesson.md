---
title: Subagents
level: intermediate
minutes: 12
summary: Hand a side job to a helper with its own context, its own tools and its own model, and get a short report back.
outcomes:
  - Say what a subagent knows when it starts, and what it doesn't
  - Write a subagent with a focused job and limited tools
  - Decide when the main session should do the work itself
key_points:
  - The main reason to use a subagent is to keep your own context clean.
  - A subagent starts fresh. It knows your project's instructions but not your conversation, so the brief must stand alone.
  - Limit its tools. A reviewer that can't edit is a guarantee, not a request.
  - Only its final report comes back, so say exactly what the report should contain.
references:
  - {kind: docs, title: Create custom subagents, url: "https://code.claude.com/docs/en/sub-agents", source: Claude Code docs, minutes: 30, why: "All settings, built-in agents and example files."}
  - {kind: article, title: How we built our multi-agent research system, url: "https://www.anthropic.com/engineering/multi-agent-research-system", source: Anthropic Engineering, minutes: 20, why: "The section on delegating is the best guide to writing a brief for a subagent."}
  - {kind: docs, title: Best practices for Claude Code, url: "https://code.claude.com/docs/en/best-practices", source: Claude Code docs, why: "Includes the reviewer agent used in this lesson."}
interview:
  - q: A subagent came back with a confident but wrong answer. What went wrong, most likely?
    level: intermediate
    a: The brief. It starts without the conversation, so anything you knew and didn't pass on, it had to guess. State the goal, the relevant paths, what is already ruled out, and ask for evidence such as file and line, so the main agent can check the claim.
  - q: When is a subagent slower and worse than doing the work in the main session?
    level: intermediate
    a: When the work needs the conversation's history, when there is much back and forth, or when the task is small. The subagent then spends its time rebuilding context the main session already has, and important detail is lost in the summary.
---
Ask a colleague "who uses this function?" and you get an answer, not the forty files they opened to find it. A **subagent** gives you the same deal. It goes away, does the reading, and returns with a paragraph.

## A clean room

A subagent is a second Claude, started by the first for one job. It has its own context window, and its work never enters yours. Only the final report does.

:::slides
title: What goes in, and what comes back
nodes:
  main: agent 0,1.4 Main session | your conversation
  brief: note 3.2,0.2 The brief
  proj: doc 3.2,2.6 CLAUDE.md
  sub: agent 6.4,1.4 Subagent | clean context
  work: search 9.6,1.4 30 files | 25 searches
frames:
  - title: Claude writes a brief
    text: The main session decides to delegate and writes a prompt. This is the only thing the subagent hears from your conversation.
    links: ["main ~> brief: writes"]
  - title: The subagent starts almost empty
    text: It gets the brief, its own instructions, and usually your `CLAUDE.md`. It doesn't see what you discussed, or the files already read.
    links: ["brief ~> sub", "proj ~> sub"]
  - title: It works alone
    text: It may use tens of thousands of tokens. None of that shows up in your session.
    links: ["sub <-> work: reads"]
  - title: One report comes back
    text: Its last message becomes a tool result in your session. Whatever it leaves out is gone.
    links: ["sub ~> main: a few hundred tokens"]
:::

Claude Code has several built in. **Explore** searches quickly and can't change anything. **Plan** gathers facts during plan mode. **General-purpose** can do everything. Claude uses them by itself, and you can ask: "use a subagent to find out how sessions are stored".

:::quiz
q: You discussed for ten minutes why the cache must not be touched. Then Claude sends a subagent to fix a slow page. Does it know about the cache?
options:
  - Yes, it sees the whole conversation
  - Only if it uses the same model
  - Yes, but only the last message
  - Only if the brief or CLAUDE.md mentions it
answer: 4
why: It starts fresh. (A forked subagent, started with `/subtask`, is the exception, since it takes a copy of the conversation along.)
:::

## Write your own

A custom subagent is a markdown file. This one is a reviewer, saved as `.claude/agents/reviewer.md`:

```markdown
---
name: reviewer
description: Reviews changed files against the spec they were built
  from. Use after a feature is implemented, before opening the PR.
tools: Read, Grep, Glob
model: opus
---
You review code changes against a written spec.

For every requirement in the spec, find the code that implements it.
Report a requirement as missing only after you have searched for it.

For each finding give: file and line, what goes wrong and for which
input, and how sure you are. Leave out style. If there is nothing
to report, say so in one line.
```

Four choices in there deserve a closer look:

1. **`description`** tells Claude when to use it. As with skills, name the moment.
2. **`tools`** is a real limit. This agent can't edit, whatever it is told.
3. **`model`** can differ from your session. Use a cheaper one for simple searches and a strong one for judgement.
4. **The report format** is spelled out, because the report is all you get.

:::note
kind: insight
title: Limits you can trust
text: "“Please don't change anything” is a request. Leaving out the edit tools is a fact. When you need to be certain, take the ability away. Note that `Bash` can write files too, so a truly read-only agent shouldn't have it."
:::

## A brief that stands alone

Most disappointing results from subagents come from a thin brief. Compare:

:::compare
tabs:
  - label: Thin
    text: |
      ```text
      Look into the timeout issue.
      ```

      Which timeout? What has been tried? What should come back?
  - label: Complete
    text: |
      ```text
      Requests to POST /orders time out after 30 s since Tuesday's
      release (tag v2.14). The database is ruled out: queries take
      under 50 ms.

      Find what changed between v2.13 and v2.14 in the code this
      request passes through. Report the three most likely causes,
      each with file:line and one sentence on how it could cause a
      30 s wait. Don't change anything.
      ```

      It has a goal, the known facts, what is ruled out, limits, and the shape of the answer.
:::

You usually don't write these briefs yourself, since Claude does. But you can steer it: "Tell the subagent that we've already ruled out the database."

## When not to delegate

:::sort
prompt: Subagent, or main session?
buckets: [Subagent, Main session]
items:
  - {text: "Find every caller of a function in a large codebase", into: Subagent, why: "Much reading, and a short answer."}
  - {text: "Adjust the layout with you, step by step", into: Main session, why: "It needs quick back and forth with you."}
  - {text: "Review the change with fresh eyes", into: Subagent, why: "Not knowing the conversation is an advantage here."}
  - {text: "Change one constant", into: Main session, why: "Writing the brief takes longer than the change."}
  - {text: "Run a noisy test suite and report only failures", into: Subagent, why: "It keeps thousands of lines of output out of your context."}
:::

Three warnings from practice:

- **Every handover loses something.** If the main session needs the details, a summary isn't enough.
- **Many descriptions cost context.** Each agent's description is loaded in every session. Claude Code warns when they add up to more than 15,000 tokens.
- **Parallel writers collide.** If several subagents edit files at once, give each a worktree with `isolation: worktree`.

:::quiz
questions:
  - q: "Your reviewer agent keeps reporting twenty tiny style remarks. What do you change?"
    options: ["Tell it what counts as a finding and to leave out style", "Remove its Read tool", "Run it three times", "Use a bigger model"]
    answer: 1
    why: A reviewer asked for problems will find some. Define which ones matter, and allow "nothing to report" as an answer.
  - q: "What is the main benefit of a research subagent?"
    options: ["It is always more accurate", "It remembers more between sessions", "The reading stays out of your main context", "It is free"]
    answer: 3
    why: It uses tokens like any session. What you gain is a clean main context, and often some speed.
:::

:::think
prompt: "Skill or subagent? You want Claude to follow your security checklist whenever it reviews code."
answer: |
  Quite possibly both. The checklist is **knowledge**, so it is a skill, and you can use it in any session. The review is better done by **fresh eyes** with no edit tools, so it is a subagent. Combine them by listing the skill under `skills:` in the agent's file, or by giving the skill `context: fork`. The skill says *how*, and the subagent says *who*.
:::
