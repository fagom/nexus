---
title: Your first session and the agent loop
level: beginner
minutes: 12
summary: What Claude Code does between your request and the finished change, and how to steer it while it works.
outcomes:
  - Describe the three phases of the agent loop
  - Interrupt, redirect and queue messages while Claude works
  - Choose where Claude Code should run
key_points:
  - "Claude Code works in a loop: gather context, take action, verify the result, repeat."
  - The model decides, and the harness around it supplies tools, context and permissions.
  - You are part of the loop. Press Esc to stop, or type while it works to add a message.
  - Ask for proof, such as a passing test, and the loop has something to verify against.
references:
  - {kind: docs, title: How Claude Code works, url: "https://code.claude.com/docs/en/how-claude-code-works", source: Claude Code docs, minutes: 15, why: "The official explanation of the loop, the tools, sessions and environments."}
  - {kind: docs, title: Quickstart, url: "https://code.claude.com/docs/en/quickstart", source: Claude Code docs, why: "Install Claude Code and run a first session on your own machine."}
  - {kind: video, title: Mastering Claude Code in 30 minutes, url: "https://www.youtube.com/watch?v=6eBSHbLKuN0", source: Anthropic, minutes: 28, why: "Boris Cherny, who created Claude Code, shows how he uses it. Recorded in May 2025, so some commands have changed since."}
interview:
  - q: What is the difference between a model and an agent harness?
    level: beginner
    a: The model reads context and decides what to do next. The harness is the software around it. It provides tools, runs them, manages the context, asks for permission and saves the session. Claude Code is a harness, and the same model behaves differently in a different one.
  - q: Claude Code says a bug is fixed, but it isn't. What does that tell you about the loop?
    level: intermediate
    a: The verify phase had nothing real to check. Give it a command that fails before the fix and passes after, or a page to open and look at. A model judging its own work without evidence tends to be too generous.
---
Open a terminal in a project, type `claude`, and ask for something real:

```bash
cd my-project
claude
> The date filter on the orders page ignores the end date. Find out why, add a test, and fix it.
```

What follows looks like someone else using your computer. Files are opened, searches run, a test appears, a line changes, the test passes. This lesson is about what is behind that.

## The loop

A chat assistant answers once. An **agent** works in a loop: it does something, looks at what happened, and decides what to do next. Claude Code's loop has three phases that blend into each other.

:::slides
title: The orders bug, through the loop
nodes:
  you: user 0,1.2 You
  llm: llm 3,1.2 Claude | decides
  read: search 6.4,0 Gather | read, search
  act: tool 6.4,1.4 Act | edit, run
  test: guardrail 6.4,2.8 Verify | tests, output
frames:
  - title: Your request starts the loop
    text: Claude has the request and some basics about the project, such as your current branch and any `CLAUDE.md` file. It has not read your code yet.
    links: ["you ~> llm: fix the filter"]
  - title: Gather context
    text: It searches for the orders page, opens the filter code, and finds that the end date is compared as midnight. Each result is added to the context.
    links: ["llm ~> read: search", "read -> llm: code"]
  - title: Take action
    text: It writes a test for an order placed at 3 pm on the end date, then changes the comparison.
    links: ["llm ~> act: edit"]
  - title: Verify
    text: It runs the test. If the test fails, the error message becomes new context, and the loop goes round again.
    links: ["llm ~> test: run", "test -> llm: result"]
  - title: Stop
    text: When nothing is left to do, Claude stops calling tools and tells you what changed.
    links: ["llm ~> you: summary"]
:::

A question might need only the first phase. A refactor may go round dozens of times. Claude decides, based on what the last step showed.

## The model decides, the harness does

Two parts are at work, and it pays to keep them apart:

- The **model** reads the context and chooses the next step.
- The **harness**, which is Claude Code itself, offers the tools, runs them, checks permissions, and keeps the context in order.

Claude can't open a file by itself. It asks the harness to, and the harness hands back the contents. The built-in tools fall into a few groups: file operations, search, running commands, the web, and code intelligence such as type errors and "go to definition".

:::note
kind: insight
title: Why this distinction matters
text: |
  Anything you tell the **model** is guidance, and it will usually follow it. Anything you configure in the **harness** happens every time. Much of this course is about knowing which of the two a rule belongs in.
:::

:::quiz
q: You write "always run the formatter after editing" in your instructions. Who makes sure it happens?
options:
  - The harness, every time
  - Nobody, it is ignored
  - The model, so it will happen nearly always but is not guaranteed
  - Git
answer: 3
why: Instructions guide the model. To guarantee it, set up a hook, which the harness runs whatever the model decides.
:::

## You are in the loop too

You don't have to wait for the end. The most useful habits in a session are small:

| You want to | Do this |
|---|---|
| Stop it now | Press `Esc`. Work done so far stays. |
| Add something without stopping it | Type your message and press `Enter`. Claude picks it up as it works. |
| Hand it a file | Type `@` and the path. |
| Show it a design or an error | Paste a screenshot. |
| Run a command yourself, in the session | Start the line with `!`. |
| Undo | Type `/rewind`, or press `Esc` twice with an empty prompt. |

Interrupt early. If Claude is reading the wrong folder, ten seconds of correction now saves ten minutes later. Say what you know: "The filter was rewritten last month. Look in `src/orders/v2`."

:::video
youtube_id: 6eBSHbLKuN0
title: "Mastering Claude Code in 30 minutes"
channel: Anthropic
minutes: 28
why: "Notice how often the presenter starts with questions about a codebase before asking for any change. It is a gentle way to begin on a project you know."
:::

## Good first requests

If the project is new to you, or Claude Code is, begin with questions. Nothing can break, and you learn how it searches:

```text
> Where is the price of an order calculated? Walk me through it.
> Why does retry() take a callback here? Check the git history.
> What would I have to change to add a new payment provider?
```

The second question is a good example of what an agent adds over a chat window. The answer isn't in the file. Claude can run `git log` on it, read the commit that introduced the callback, and tell you what problem it solved.

Next, ask for a small change with a clear check: a failing test, a validation message, a missing field. You will see the whole loop on something you can judge at a glance. Save the big refactor for when you know what a good session looks like.

:::think
prompt: |
  Claude reports: *"I've fixed the date filter. It should work correctly now."* What do you notice, and what do you ask?
answer: |
  "Should" suggests it never checked. Ask for evidence: *"Show me the test you added, its output before the fix and after."* Better still, ask for the check in your first message, so the loop includes it from the start.
:::

## Where it runs

"Where do I type?" and "where does the code run?" are separate questions.

:::compare
title: Where the work happens
tabs:
  - label: Local
    text: On your own machine, with your files, tools and credentials. This is the default, whether you use the terminal, an editor extension or the desktop app.
  - label: Cloud
    text: On a machine that Anthropic manages, or one your organisation runs. Start a task from the browser or phone, close the laptop, and come back to a branch. Good for work that doesn't need your local setup.
  - label: SSH
    text: On a remote machine you can log in to, such as a development server, driven from the desktop app.
  - label: Remote Control
    text: Still on your own machine, but steered from a browser or phone. Start something at your desk and approve the next step from the kitchen.
:::

:::cards
title: Remember the words
items:
  - {front: Agent, back: "A model that uses tools in a loop to reach a goal."}
  - {front: Harness, back: "The software around the model: tools, context, permissions, sessions."}
  - {front: Tool call, back: "The model's request to do something. The harness runs it and returns the result."}
  - {front: Verify, back: "Checking against something real, such as a test or a running page, and not against the model's own opinion."}
:::

Your first session doesn't need any setup beyond this. The next lesson is about getting more out of the first message.
