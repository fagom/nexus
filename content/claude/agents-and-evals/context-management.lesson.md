---
title: Context management for long tasks
level: advanced
minutes: 13
summary: An agent that works for hours sees far more than fits in its head. Decide what stays, what is fetched and what is written down.
outcomes:
  - Decide what belongs in the context at each step
  - Choose between clearing, compaction, notes and a fresh start
  - Hand work over from one session to the next
key_points:
  - Aim for the smallest set of tokens that lets the next step succeed.
  - Let the agent fetch details when it needs them. Give it paths and ids, and not whole documents.
  - Clearing old tool results is the gentlest cut. Compaction loses more, and a fresh start with notes loses the most and gives the clearest head.
  - Files survive everything. Put plans, progress and decisions there.
references:
  - {kind: article, title: Effective context engineering for AI agents, url: "https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents", source: Anthropic Engineering, minutes: 15, why: "The foundation for this lesson."}
  - {kind: article, title: Effective harnesses for long-running agents, url: "https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents", source: Anthropic Engineering, minutes: 14, why: "Progress files, feature lists and small steps, in a real project."}
  - {kind: article, title: Harness design for long-running application development, url: "https://www.anthropic.com/engineering/harness-design-long-running-apps", source: Anthropic Engineering, minutes: 20, why: "What changed with newer models, and which parts of a harness became unnecessary."}
  - {kind: docs, title: Context windows, url: "https://platform.claude.com/docs/en/build-with-claude/context-windows", source: Claude docs, why: "How tokens are counted, and the tools the API offers."}
interview:
  - q: What is the difference between context engineering and prompt engineering?
    level: intermediate
    a: Prompt engineering is about the wording of instructions. Context engineering is about everything the model sees at each step, which includes instructions, tool definitions, results, history and notes, and how that changes over a long run. In an agent, most of the context was never written by a person, so choosing it is the larger job.
  - q: An agent that runs for hours starts repeating work it has already done. What do you check?
    level: advanced
    a: Whether progress is written down anywhere outside the context. After a compaction, the memory of finished steps may be gone. I would add a progress file that is updated after each step and read at the start, keep the list of remaining work in a fixed format, and commit finished work to git, so that the truth can be checked and not remembered.
---
Working on one bug, an agent may read a hundred files, run forty commands and see a megabyte of logs. Most of that matters for one step only. What remains in the context shapes every decision that follows. Keeping it in good order is called **context engineering**.

## The smallest useful set

The aim fits in one sentence: *give the model the smallest set of tokens that makes the next step likely to succeed.* Four parts compete for room:

| Part | What goes wrong | Better |
|---|---|---|
| Instructions | Fifty special cases, or a vague "be helpful" | Clear goals and rules, with a few good examples |
| Tools | Thirty that overlap | A few that are clearly different |
| Results | Whole files and full logs | Extracts, with a way to get more |
| History | Everything since the start | The decisions, and the last few steps |

### Fetch, don't preload

It's tempting to put every document in at the beginning. Usually it's better to give the agent **pointers**: file names, ids, links. It opens what it needs when it needs it. You work the same way, with a table of contents and not with the entire library on your desk.

:::compare
tabs:
  - label: Everything up front
    text: |
      All 30 documents go into the first message.

      Fast to start and simple. It works if the material is small or needed in full each time, and it caches well. With more, the important part drowns.
  - label: On demand
    text: |
      A list of titles, and a tool to open them.

      The context stays lean, and the material can be of any size. It takes more steps, and the agent must be able to tell from the titles where to look.
  - label: Both
    text: |
      The short, always relevant part goes in at the start, and the rest on demand.

      This is what Claude Code does: `CLAUDE.md` is loaded, and the code is searched when needed. A good default.
:::

## When it gets full

:::slides
title: Four ways to make room
nodes:
  c: doc 0,1.6 Context | nearly full
  e: tool 3.6,0 1 Clear results | keep the calls
  k: llm 3.6,1.6 2 Compact | write a summary
  n: note 3.6,3.2 3 Notes | outside the context
  f: agent 7.4,1.6 4 Fresh agent | clean start
frames:
  - title: Clear old tool results
    text: The model still knows that it read a file, but the text is gone. If it needs it again, it reads it again. The gentlest cut, and often enough.
    links: ["c ~> e: drop old output"]
  - title: Compact the conversation
    text: A summary replaces the history. The thread remains and details are lost. Tell it what must be kept, such as decisions, open problems and file names.
    links: ["c ~> k: summarise"]
  - title: Take notes along the way
    text: The agent writes down plans and findings in a file while it works. Notes survive every kind of clean-up.
    links: ["c ~> n: write down"]
  - title: Start fresh with a handover
    text: A new agent reads the notes and continues with a clear head. You lose the most, and get rid of the confusion too.
    links: ["n ~> f: read notes"]
:::

The API offers the first three as features: **context editing** for old results, **compaction** for summaries, and a **memory tool** for notes. Prefer these to editing the history yourself. The newest models check that the conversation wasn't changed and may reject it if it was.

:::sort
prompt: Which way of making room fits?
buckets: [Clear results, Compact, Notes, Fresh agent]
items:
  - {text: "Forty old search results that nobody needs any more", into: Clear results, why: "They have done their job. The model can search again."}
  - {text: "A long debugging session in the middle of a train of thought", into: Compact, why: "You want to keep the thread and lose the detail."}
  - {text: "Customer preferences that will matter next month", into: Notes, why: "They must survive the end of the conversation."}
  - {text: "The planning is done, and now the building begins", into: Fresh agent, why: "A new phase, and the plan contains all it needs."}
:::

## Work in shifts

Anthropic built agents that worked on an application for many hours, across many sessions. Two problems kept coming up. The agent tried to do everything at once and ran out of room halfway. Or a later session looked around, saw a lot of code, and declared the project finished.

What helped was organising the work like a team that works in shifts:

:::order
prompt: One shift of a long-running agent. Put the steps in order.
items:
  - Read the progress file and the latest commits
  - Run the app, to check that it still works
  - Pick the next unfinished item from the list, only one
  - Build it, and test it the way a user would
  - Commit, and update the progress file
why: Each shift starts by finding out where things stand and ends with a clean handover. If one fails, you lose one small step and not a day's work.
:::

The list of features lives in a file, with a status for each. Here a detail made a difference: they stored it as **JSON** and not as free text, because the model was less likely to rewrite it casually. Every item starts as "failing" and changes to "passing" only after a real test.

:::note
kind: insight
title: The handover note
text: |
  A useful one answers five questions. What is the goal? What is done and checked? What comes next? What was tried and failed? How do I run it? The fourth is left out most often, and it saves the most time.
:::

:::quiz
questions:
  - q: "Your agent reads the same long file four times in an hour. What's the most likely cause?"
    options: ["It likes the file", "The result was cleared or compacted, and the insight wasn't written down", "The file is too short", "The effort is too low"]
    answer: 2
    why: Clearing is fine as long as what was learned survives. Let the agent write down the finding, not the file.
  - q: "Why did the feature list start with every item marked as failing?"
    options: ["To motivate the model", "To save tokens", "Because JSON requires it", "So that “done” needs proof, and a later session can't just assume it"]
    answer: 4
    why: Without a list, unfinished work is invisible. With it, each session sees exactly what's missing.
:::

## Remove scaffolding too

Every clean-up rule and reminder in your harness exists because a model once couldn't do without it. Models improve, and the rule stays. When Anthropic moved the same project to a newer model, some of its machinery had become unnecessary, including the habit of starting over regularly.

So when you change models, don't only test whether everything still works. **Take one piece out at a time** and see whether the results get worse. If they don't, leave it out. Less machinery is cheaper and easier to understand.

:::read
title: Harness design for long-running application development
url: https://www.anthropic.com/engineering/harness-design-long-running-apps
source: Anthropic Engineering
minutes: 20
why: "It shows the same system before and after a model upgrade, and what could be removed."
:::

:::think
prompt: |
  You're building an assistant that supports a customer over many months. What goes into the context of a new conversation?
answer: |
  Not the old conversations. Try a short **profile** with stable facts: plan, language, setup, agreed preferences. Add a few lines about **open matters**, such as "waiting for a replacement since 12 December". And give it a **tool** to search older conversations if the customer refers to one. Let the assistant propose updates to the profile at the end. Give facts a date, because they go out of date. And let the customer see and delete what is stored, which is a matter of fairness and in many places also the law.
:::
