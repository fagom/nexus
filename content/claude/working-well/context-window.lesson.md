---
title: The context window is your budget
level: intermediate
minutes: 14
summary: See what fills a session, why more context can mean worse answers, and which of five tools to reach for when it gets full.
outcomes:
  - Name what fills a session's context, before and after you type
  - Explain context rot and why a large window does not remove it
  - Choose between clear, compact, rewind, a subagent and a fresh session
key_points:
  - Everything in the session shares one window, including instructions, files, command output and every earlier message.
  - A bigger window delays the limit. It does not make irrelevant text harmless.
  - Clear between unrelated tasks. It is the cheapest habit with the largest effect.
  - Compaction keeps the thread and loses detail, so tell it what to keep and put lasting facts in a file.
references:
  - {kind: docs, title: Explore the context window, url: "https://code.claude.com/docs/en/context-window", source: Claude Code docs, minutes: 10, why: "An interactive replay of a session filling up. The numbers in this lesson come from it."}
  - {kind: article, title: Effective context engineering for AI agents, url: "https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents", source: Anthropic Engineering, minutes: 15, why: "The clearest explanation of the attention budget and context rot."}
  - {kind: docs, title: "Model configuration: auto-compaction", url: "https://code.claude.com/docs/en/model-config", source: Claude Code docs, why: "When sessions compact by default and how to change it."}
interview:
  - q: Models now accept a million tokens. Why still care about context size?
    level: intermediate
    a: Three reasons. Accuracy in finding and using a fact tends to fall as unrelated text grows. Every token in the context is processed again on every step, so cost and delay rise. And old, wrong statements stay in view next to the right ones. The window size is a limit, not a target.
  - q: How would you handle a task that must read 200 files to answer one question?
    level: intermediate
    a: Give the reading to subagents, which have their own windows, and have each return a short answer with file references. The main session receives a page of findings and not 200 files. If the scan repeats often, a script or an index is better still.
---
A long session often follows the same curve. The first hour is brilliant. By the third, Claude forgets a decision, reopens a file it has already read, or slips back to an approach you rejected. Nothing is broken. The context has filled up with things that no longer matter.

## What fills the window

Before you type a single word, a session already holds instructions, memory notes and lists of tools. Then each step adds more. The Claude Code docs publish an example session, in which a developer fixes an authentication bug. These are its numbers:

:::bars
title: Tokens in the example session, largest groups
unit: tokens
caption: "From the example in the Claude Code docs. The total was 22,225 tokens. Your own session will differ."
items:
  - {label: Files Claude read, value: 6900, note: Four source files}
  - {label: System prompt, value: 4200, note: Before you type}
  - {label: Claude's own replies, value: 2400, note: Analysis and summaries}
  - {label: Your CLAUDE.md files, value: 2120, note: Before you type}
  - {label: Test output, value: 1200, note: One run of npm test}
  - {label: Your prompts, value: 85, note: Two messages}
:::

Two things stand out. Your own messages are a rounding error. And one run of the test suite cost more than ten times what you typed. In real projects, a noisy build log can cost more than everything else together.

Run `/context` in a session to see the same breakdown for your own work.

:::quiz
q: Claude feels slow and forgetful after an hour of debugging. What is most likely filling the context?
options:
  - Your long messages
  - The names of your MCP tools
  - Log output and files it read along the way
  - The model's training data
answer: 3
why: Tool results, such as logs, files and search output, usually make up most of a working session. Training data is not in the context at all.
:::

## Why more is not better

Current models accept a million tokens, so why not leave everything in? Because attention is limited. Researchers use the name **context rot**: as the context grows, a model gets worse at finding and using the one fact that matters.

A person has the same problem. You can find a phone number on a page in a second. In a box of a thousand pages the number is still there, and you may still copy the wrong one.

:::note
kind: definition
title: Context rot
text: The gradual loss of accuracy as unrelated or outdated text piles up in the context. It is a slope, not a cliff, so there is no error message to warn you.
:::

There is a cost side as well. The model reads the full context again at every step. Prompt caching makes the repeated part cheap, but not free, and a step at 300,000 tokens is slower and dearer than one at 30,000.

## Five ways to make room

:::compare
title: Which tool, when?
tabs:
  - label: /clear
    text: |
      **A new session with an empty context.** Your `CLAUDE.md` loads again, and the old conversation is still saved.

      Use it whenever you move to unrelated work. It costs nothing and prevents most long-session problems.
  - label: /compact
    text: |
      **Replaces the conversation with a summary** and carries on. In the example above, 22,225 tokens became 10,195, and the summary itself took only 1,725.

      Use it at a natural pause in one long task. Say what matters: `/compact keep the migration steps and the failing test names`.
  - label: /rewind
    text: |
      **Goes back to an earlier message**, or summarises only a part of the conversation.

      Use it when the last twenty minutes were a wrong turn.
  - label: Subagent
    text: |
      **Does the reading somewhere else.** It has its own window and returns only a summary.

      Use it for wide searches and noisy output. In the example session, a subagent read almost 10,000 tokens and handed back 420.
  - label: Fresh session + file
    text: |
      **State goes into a file, and a new session reads it.**

      Use it between the phases of large work, such as a spec first and the build after.
:::

:::slides
title: Research with and without a subagent
nodes:
  you: user 0,1 You
  main: agent 3,1 Main session
  sub: agent 6.2,2.8 Subagent | own window
  files: doc 9.2,1 40 files
frames:
  - title: Without one, the main session reads everything
    text: Forty files pass through your main context. The answer needs three of them, and the other 37 stay for the rest of the session.
    links: ["you -> main: question", "files ~> main: 60k tokens"]
  - title: With one, the reading happens elsewhere
    text: The subagent starts with a clean window and fills it with files. Your session only waits.
    links: ["main ~> sub: task", "files ~> sub: 60k tokens"]
  - title: Only the answer comes back
    text: A few hundred tokens with file names and line numbers. When the subagent ends, its context goes with it.
    links: ["sub ~> main: 400 tokens", "main -> you: answer"]
:::

:::sort
prompt: What would you do?
buckets: [/clear, /compact, Subagent, /rewind]
items:
  - {text: "The bug is fixed. Next you'll write release notes for another feature", into: /clear, why: "Nothing about the bug helps with the release notes."}
  - {text: "Halfway through a long migration, and the context is filling up", into: /compact, why: "The same task goes on, so you want to keep the thread."}
  - {text: "Find every place that reads the old config format", into: Subagent, why: "Lots of reading for a short answer."}
  - {text: "The last three messages went down a dead end", into: /rewind, why: "Remove the detour rather than carry it along."}
:::

## What survives compaction

You don't have to compact by hand. Claude Code does it when a session gets long. Current models with a million-token window compact at around 400,000 tokens by default, because that is a better balance of quality and cost than filling the window.

A summary is a summary, though. These things come back reliably:

- your project's `CLAUDE.md` and memory, because they are loaded again from disk
- the main decisions and the current state of the task
- skills you used, up to a size limit

And these may get lost: the exact wording of something you said an hour ago, a detail in a file Claude read early on, a limit you mentioned once.

:::think
prompt: |
  Early in a session you type: *"Whatever happens, don't touch the billing module."* Two hours and one compaction later, Claude edits the billing module. How could you have prevented it?
answer: |
  A sentence in a conversation is only as durable as the conversation. For this task, you could have put it in the spec or a notes file that Claude reads again. If it applies always, it belongs in `CLAUDE.md`, which is reloaded after compaction. If it must **never** happen, add a deny rule such as `Edit(src/billing/**)`. That one doesn't depend on anyone remembering.
:::

A short list to take with you: clear between tasks, send wide reading elsewhere, keep command output short, and put anything that has to last in a file. The next lesson is about the other half of a good session, which is knowing whether the result is right.
