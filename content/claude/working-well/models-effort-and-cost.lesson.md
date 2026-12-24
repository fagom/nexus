---
title: Models, effort and cost
level: intermediate
minutes: 12
summary: Two dials decide how capable, fast and expensive a session is. Learn which one to turn, and where the money really goes.
outcomes:
  - Choose a model and an effort level for a piece of work
  - Find what drives the cost of a session
  - Cut spending without cutting quality
key_points:
  - The model sets the ceiling. Effort sets how much of it you use on each step.
  - Start with Opus at medium effort, and raise effort when missed details are expensive.
  - Long, uncleared sessions cost more than a dear model does.
  - Compare the cost of finished work, not the price per token.
references:
  - {kind: docs, title: Model configuration, url: "https://code.claude.com/docs/en/model-config", source: Claude Code docs, why: "Aliases, defaults per plan, and every way to set effort."}
  - {kind: docs, title: Manage costs, url: "https://code.claude.com/docs/en/costs", source: Claude Code docs, minutes: 15, why: "How to read /usage, team averages, and a long list of ways to save."}
  - {kind: article, title: "Using Claude Code: Spending your effort", url: "https://claude.dev/blog/spending-your-effort/", source: claude.dev, why: "The same tasks run at every effort level, so you can see what changes."}
  - {kind: docs, title: Effort, url: "https://platform.claude.com/docs/en/build-with-claude/effort", source: Claude docs, why: "What each level does in the API."}
interview:
  - q: When would you raise effort, and when would you switch to a bigger model?
    level: intermediate
    a: Raise effort when the model understands the task but misses cases or stops checking too early. Switch model when it misunderstands the problem itself or takes a poor direction even at high effort. Try effort first, since it is one setting and keeps you on a cheaper model.
  - q: A team's Claude Code bill doubled in a month. Where do you look?
    level: intermediate
    a: First at usage by person and by model. Then at long sessions that were never cleared, large CLAUDE.md files loaded everywhere, loops or scheduled runs nobody watches, and many parallel agents. Changing the default model comes after that, because it affects quality and the habits do not.
---
Every session has two dials: which **model** does the work, and how much **effort** it spends on each step. Most people touch only the first, and then worry about the bill. This lesson gives you a sensible starting point and shows where the money goes.

## Dial one: the model

In Claude Code you change model with `/model`, or at the start with `claude --model sonnet`. Short names always point to the current version.

| Name | Now means | A good fit |
|---|---|---|
| `opus` | Opus 5.6 | Most coding work. The default on most plans |
| `sonnet` | Sonnet 5.6 | Smaller, well-described tasks |
| `haiku` | Haiku 5.5 | Simple steps, and searches done by subagents |
| `fable` | Fable 5.2 | The hardest problems and work that runs for many hours |
| `opusplan` | Opus to plan, Sonnet to build | A clear plan followed by routine work |

Per token, Sonnet costs half as much as Opus, and Fable costs twice as much. That sounds decisive until you count finished work. A cheap model that needs three attempts, plus your time to notice, costs more than one good run.

## Dial two: effort

Effort controls how much the model thinks and how thoroughly it works on each step: how many files it checks, whether it verifies, how many edge cases it considers. There are five levels, set with `/effort`:

:::compare
title: What each level is for
tabs:
  - label: low
    text: "You are going back and forth quickly and look at every result yourself: brainstorming, a first sketch, a rename."
  - label: medium
    text: "Everyday engineering with a clear scope. This is the default in Claude Code for all the current models."
  - label: high
    text: "Missed details are expensive: a bug in code you don't know, a flaky test, a change to a database schema."
  - label: xhigh
    text: "Deeper reasoning when high still misses things. It uses noticeably more tokens."
  - label: max
    text: "Hard problems Claude should work through alone, such as a security audit. It can overthink ordinary tasks, so test it before you rely on it."
:::

For a single hard question, put the word `ultrathink` in your message. It asks for deeper reasoning on that turn and leaves your setting alone. Phrases like "think hard" no longer do anything special.

:::quiz
title: Which dial?
questions:
  - q: "Claude's fix is right, but it missed two other places that read the same column. What do you try first?"
    options: ["Raise the effort", "Switch to Haiku", "Write the prompt in capitals", "Clear the context and give up"]
    answer: 1
    why: It understood the problem and wasn't thorough enough. That is what effort controls.
  - q: "Even at high effort, Sonnet keeps choosing a design that can't work for your problem. What now?"
    options: ["Set effort to low", "Repeat the request", "Add more MCP servers", "Try the same task on Opus"]
    answer: 4
    why: The understanding is what's missing here, and a stronger model raises that ceiling.
:::

## Where the money goes

Anthropic reports that Claude Code costs companies about **$13 per developer per active day** on average, and $150 to $250 a month. Nine in ten users stay below $30 a day. Your own number depends less on the model than on how long your sessions get.

Each step sends the whole context to the model again. **Prompt caching** makes the repeated part much cheaper, down to a twentieth of the normal input price on Opus 5.6. Still, a long context is paid for on every single step.

:::bars
title: Input cost of 50 more steps on Opus 5.6, by size of the context
unit: "$"
caption: "Our own arithmetic, assuming the whole context is read from the cache each time at $0.20 per million tokens. New input and output come on top."
items:
  - {label: "20,000 tokens", value: 0.2, note: Just after /clear}
  - {label: "100,000 tokens", value: 1, note: A busy hour}
  - {label: "350,000 tokens", value: 3.5, note: Never cleared}
:::

The cache also goes cold. After a long break, the next message has to process the full context at the normal price again, or more. Coming back to a huge session after lunch is one of the most expensive single messages you can send.

`/usage` shows what the current session has used. On a subscription, it also shows which skills, subagents and MCP servers take the most, with suggestions.

:::note
kind: insight
title: Fast mode is a third choice
text: "`/fast` makes a supported model answer up to 2.5 times faster, for a higher price per token. It is worth it when you are waiting on every reply, and wasted on work that runs while you do something else. As of December 2026 it covers Fable 5.2 and Opus 5.5, and isn't generally available for Opus 5.6."
:::

## Savings that cost you nothing

:::order
prompt: Order these by what to try first, from "no downside" to "may lower quality".
items:
  - Clear the context between unrelated tasks
  - Trim CLAUDE.md and turn off MCP servers you don't use
  - Send wide searches and noisy output to a subagent on a cheaper model
  - Lower the effort for routine work
  - Move your main work to a cheaper model
why: The first three remove waste, so quality stays or improves. The last two trade quality for money, which is fine as long as you check the results.
:::

:::think
prompt: |
  Your team runs a nightly job that asks Claude to label 5,000 log lines. It uses Opus at high effort and costs $40 a night. What would you try?
answer: |
  Labelling is simple and easy to check, which makes it a good case for a smaller model. Label a few hundred lines by hand, or with Opus and a human check. Run **Haiku 5.5** on them and compare. If it agrees nearly always, switch, and send only uncertain lines to a bigger model. Then use the **Batch API**, which halves the price for work that can wait. Together that is often a saving of well over 90%, and you have the numbers to show that quality held. Module 7 explains how to build that comparison.
:::

:::cards
title: Quick decisions
items:
  - {front: "New task, no idea how hard", back: "Opus at medium effort."}
  - {front: "Right idea, sloppy details", back: "Same model, higher effort."}
  - {front: "Wrong idea, again and again", back: "A stronger model, or a better brief."}
  - {front: "The bill is too high", back: "Look at session length before model choice."}
:::
