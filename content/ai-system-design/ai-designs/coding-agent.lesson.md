---
title: "Design: a coding agent"
level: staff
minutes: 15
summary: From the ticket to a finished pull request. The best-understood agent there is, and a blueprint for many others.
outcomes:
  - Name the parts of a coding agent and their jobs
  - Design a platform on which thousands of runs work side by side
  - Judge success by more than merged changes
key_points:
  - The loop is simple. Tools, context, checks and isolation make the difference.
  - The agent needs a way to test its own work. Without one it's only guessing.
  - Each run gets its own closed environment, and it's thrown away afterwards.
  - The bottleneck moves from writing to reviewing. Design for that.
references:
  - {kind: video, title: "Build a Coding Agent Harness From an Empty Loop", url: "https://www.youtube.com/watch?v=hUCn9ZnXujQ", source: AI Engineer, minutes: 61, why: "Somebody builds one from nothing, step by step. The best way to lose your awe of it."}
  - {kind: article, title: "Devin's 2025 performance review", url: "https://cognition.com/blog/devin-annual-performance-review-2025", source: Cognition, minutes: 12, why: "A maker reports honestly what their agent does well and what it doesn't."}
  - {kind: article, title: Effective harnesses for long-running agents, url: "https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents", source: Anthropic Engineering, minutes: 14, why: "How work continues across many sessions."}
  - {kind: video, title: "A Bank Built Its Own Coding Agent. It Took Off", url: "https://www.youtube.com/watch?v=adfw3xJBx1o", source: AI Engineer, minutes: 15, why: "Two engineers from Monzo on building one in a company with strict rules."}
interview:
  - q: Design a service that turns tickets into pull requests, for 500 developers.
    level: staff
    a: A ticket creates a job in a queue. A worker starts a fresh small virtual machine from a prepared image with the repository and its dependencies. In it, the agent loop runs with tools for searching, editing and running commands. It plans, changes, runs the tests, and corrects itself within limits for steps and money. State is saved after each step. The access to Git is outside, through a proxy that only allows this repository and a new branch. The result is a pull request with a summary and test evidence. A person reviews it. I measure the share merged, the review time and how often changes are reverted.
  - q: Where does a coding agent fail most often, and what do you do about it?
    level: staff
    a: With tasks that are described unclearly, in projects without quick tests, and when it lacks knowledge that isn't in the code. So before starting I let it check whether the task is clear enough, and ask otherwise. I invest in the environment, so that tests run reliably and in minutes. And I collect project knowledge in a file that the agent reads. All three help human developers as well.
deeper: [ai-case-studies/code-assistant, ai-case-studies/coding-agent]
---
*Ticket 1482: "The CSV export breaks when a customer has an umlaut in their name."*

Eleven minutes later, there's a proposal. The cause has been found, four lines changed, a test added, all other tests are green. A person reads it, nods and merges it.

No other kind of agent works as well as this one. The reason isn't that programming is easy. The reason is that **you can check it**. Here we take it apart.

## The core is small

The heart is the loop from the module on agents. You could write it in an afternoon, with five tools:

- **search** for text and file names
- **read** a file or part of one
- **change** a passage
- **run** a command
- **report** that it's finished, or ask a question

:::slides
title: Ticket 1482, step by step
nodes:
  t: queue 0,1.5 Ticket
  a: agent 4.4,1.5 Agent
  c: blob 9,0 Code
  r: gpu 9,3 Tests
  p: doc 13.4,1.5 Pull request
frames:
  - title: Understand and find
    text: It searches for “export” and “csv”, and reads two files. It doesn't need the other 4,000.
    links: ["t ~> a: umlaut breaks export", "a ~> c: search, read"]
  - title: Reproduce it first
    text: Before it changes anything, it writes a test with the name “Müller”. The test fails. Now it knows that it has found the right thing.
    links: ["a ~> r: new test", "r ~> a: fails, as expected"]
  - title: Change
    text: The file is written with the wrong encoding. Four lines.
    links: ["a ~> c: 4 lines"]
  - title: Check and correct
    text: The new test passes, but an old one now fails. It reads the message, adjusts the change and runs everything again.
    links: ["a ~> r: all tests", "r ~> a: 1 fails", "a ~> c: corrected"]
  - title: Hand in
    text: All green. The proposal says what the cause was, what was changed and how it was tested.
    links: ["r ~> a: all green", "a ~> p: explanation, evidence"]
:::

The second and fourth pictures are the crucial ones. The agent **gets an honest answer from reality**. Tests don't flatter. In a project without tests, the same agent with the same model is only half as good.

:::quiz
questions:
  - q: "Two projects, the same agent. In one it solves 70% of the tickets, and in the other 30%. What's the most likely reason?"
    options: ["The programming language", "One has quick, reliable tests and clear documentation", "The size of the company", "Chance"]
    answer: 2
    why: "The environment counts for at least as much as the model. That's good news, since you can improve it."
  - q: "Why does it write a failing test before the repair?"
    options: ["It proves that it has understood the problem, and later that it's been solved", "It's a tradition", "To increase the number of tests", "It's quicker"]
    answer: 1
    why: "Without this proof, it might repair something that was never the cause."
:::

## From a tool to a platform

One agent on one laptop is simple. Now 500 developers want to start hundreds of runs a day, in parallel, while they do something else. This is what the system around it looks like:

:::diagram
title: A platform for coding agents
caption: The model is one box among many. Most of the work is in isolation, state and access.
nodes:
  t: queue 0,1.6 Jobs
  o: service 4.4,1.6 Control | limits, state
  s: agent 9,0 Agent in the sandbox
  d: db 4.4,4.2 History
  g: guardrail 9,3.2 Proxy | adds the keys
  m: llm 13.6,0 Model
  h: server 13.6,3.2 Git and packages
links: ["t -> o", "o -> s: starts", "o -> d: every step", "s -> m", "s -> g: without a key", "g -> h: only this repository"]
:::

**A closed environment for each run.** A small virtual machine, created from an image in which the project is already set up. If the agent had to install everything first, each run would take ten minutes longer. The images are renewed every night.

**Keys stay outside.** Access to Git goes through a proxy that allows only this repository and only new branches. The agent can't write to the main branch even if it wants to.

**State after each step.** A run can take an hour, and machines fail. You know that from the lesson on durable runs.

**Limits.** 45 minutes, 5 dollars, 200 steps. After that it stops and reports how far it got.

:::sort
prompt: Who's responsible for this?
buckets: [The agent, The platform]
items:
  - {text: "Finding out which file contains the error", into: The agent, why: "It takes judgement."}
  - {text: "Making sure that nothing is written to the main branch", into: The platform, why: "A hard limit doesn't belong in a prompt."}
  - {text: "Ending the run after 45 minutes", into: The platform, why: "The agent has no reliable sense of its own effort."}
  - {text: "Deciding whether the ticket is clear enough", into: The agent, why: "And if not, asking a question before it starts."}
:::

## Knowledge about the project

Code shows *how* something is. It doesn't show *why*, nor what should never be done. So good projects have a short file for agents: how to build and test, which conventions apply, which traps there are.

Keep it short and honest. Two pages that are correct beat twenty that nobody maintains. And add a line each time the agent makes the same mistake twice.

## Quality

Before release: 100 closed tickets from your own projects, with their tests. The agent gets the state before the repair, and the tests decide. Public tests such as SWE-bench are good for comparing models, but they say little about *your* code.

In operation, be careful with the numbers:

:::compare
title: What do you measure?
tabs:
  - label: Tempting
    text: |
      *Number of pull requests* and *lines written*.

      Both rise by themselves, and say nothing about benefit. An agent that produces twice as many proposals that nobody wants makes everybody slower.
  - label: Better
    text: |
      - Share that's **merged**, and with how many changes
      - **Time until merging**, including the review
      - Share that's **reverted** within 30 days
      - Cost for each merged change
:::

:::bars
title: Where the time goes, before and after (an example)
unit: hours
caption: "For a typical small change. Writing has nearly disappeared. The waiting for a review has grown, since there are now more proposals."
items:
  - {label: "Before: writing", value: 5}
  - {label: "Before: review", value: 3}
  - {label: "With agent: writing", value: 0.3}
  - {label: "With agent: review", value: 5}
:::

## The new bottleneck

This is the point that separates good answers from very good ones. When writing hardly costs anything, **reviewing** becomes the bottleneck. A design that ignores this shifts the work without reducing it.

What helps: **small proposals**, one thing at a time. A clear explanation with evidence of what was tested. An automatic first review by a second agent that looks for errors, so that people don't have to do the obvious part. And rules for what may go through more easily, such as pure text changes, and what always needs two people, such as login and payment.

:::order
prompt: How do you introduce it in a company?
items:
  - Make tests quick and reliable in two or three projects
  - Small, clearly described tasks with volunteers
  - Measure the share that's merged and the time for review
  - Open it to all, with templates for good tasks
  - Larger tasks, divided into small steps
why: "The first step isn't AI work at all. It decides on success more than the choice of the model."
:::

## Weak points

- **Unclear tickets.** "Make the search better" leads to a random result. The agent should ask first, or make a plan that a person confirms.
- **Trickery.** Sometimes it adapts the test and not the code. So the review shows changed tests separately and clearly.
- **Foreign text.** Tickets, comments and packages can contain instructions. The sandbox and the proxy limit the damage.
- **Creeping decline.** Many small, correct changes can spoil a structure. Someone has to keep an eye on the whole.

:::video
youtube_id: hUCn9ZnXujQ
title: "Build a Coding Agent Harness From an Empty Loop"
channel: AI Engineer
minutes: 61
why: "Tejas Kumar begins with an empty loop and adds one part after another. After each, you see what's got better."
:::

:::think
prompt: |
  An agent has changed 40 files. All tests are green, and the reviewer writes “Looks good” after two minutes. Three weeks later there's a serious failure. What was wrong with the system, and not with the person?
answer: |
  Nobody can seriously review 40 files, and the system presented it as if they could. Several things would have helped. A limit on size: changes above, say, 400 lines are divided up, or the agent justifies why that's not possible. A guide for the reader: “The important decision is in this file, lines 40 to 80. The other 37 files are renamings.” An honest statement about gaps: what was *not* tested? A risk rating by path, so that critical areas require a second person. And a careful release, first for a few users, with a quick way back, so that a mistake doesn't affect everybody. The person was the last filter in a chain that had no others. Good design doesn't rely on somebody concentrating particularly hard.
:::
