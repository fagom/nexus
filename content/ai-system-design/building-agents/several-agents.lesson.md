---
title: Several agents
level: advanced
minutes: 12
summary: When one agent should become many, why it's usually too early, and how to divide work without losing the thread.
outcomes:
  - Name the three good reasons for more than one agent
  - Divide work so that the parts fit together at the end
  - Estimate the extra cost and weigh it against the benefit
key_points:
  - More agents mean more tokens, more waiting and more misunderstandings. You need a reason.
  - Reading can be divided well, and writing badly.
  - Each helper knows only what it's told. The assignment is everything.
  - One agent keeps the overview and makes the decisions.
references:
  - {kind: article, title: How we built our multi-agent research system, url: "https://www.anthropic.com/engineering/multi-agent-research-system", source: Anthropic Engineering, minutes: 20, why: "A system in production, with honest numbers on cost and on what went wrong."}
  - {kind: article, title: "Don't build multi-agents", url: "https://cognition.com/blog/dont-build-multi-agents", source: Cognition, minutes: 10, why: "The counter-argument, from the makers of a coding agent. Read both, one after the other."}
  - {kind: article, title: Building effective agents, url: "https://www.anthropic.com/engineering/building-effective-agents", source: Anthropic Engineering, minutes: 20, why: "Shows how far you get with one agent or none."}
interview:
  - q: One article says "don't build multi-agents", another reports a great success with them. Who's right?
    level: advanced
    a: Both, for different tasks. The success was research, where helpers read independently in different directions and return findings that can simply be put together. The warning was about writing code, where every part makes silent decisions that must fit the others. So I ask whether the parts can be done without knowing about each other. If yes, dividing helps. If not, one agent with a good context is better, perhaps with helpers that only read.
  - q: What do you put in the assignment for a sub-agent?
    level: intermediate
    a: The goal and why it matters, what it should and shouldn't look at, what is already known, which tools to use, the form of the result with a maximum length, and when to stop. I imagine handing it to a competent freelancer who has never heard of the project and can't ask questions. If two helpers have similar assignments, I also say where the border between them is.
deeper: [agents/multi-agent]
---
The idea is tempting. If one agent is good, a whole team must be better: a planner, a researcher, a writer, a critic, a boss. It looks great on a slide.

In practice, many of these teams do worse than a single agent. They cost many times more, too. The reason is the same as with people. **Work can be divided, and understanding can't.**

## The price first

Each additional agent needs its own instructions, reads its own material and writes its own report. When Anthropic built a research system, it measured the use of tokens compared with an ordinary chat:

:::bars
title: Token use compared with a chat
unit: "×"
caption: "Measured by Anthropic in its own products in 2025. Several agents use nearly four times as much as one."
items:
  - {label: "Chat", value: 1}
  - {label: "One agent", value: 4}
  - {label: "Several agents", value: 15}
:::

This can be worth it. In their tests on research tasks, the system with several agents was clearly better than a single one. But you should have a reason that justifies a factor of four.

## Three good reasons

:::compare
title: When several are better than one
tabs:
  - label: Breadth
    text: |
      Many **independent** places have to be searched, at the same time.

      *Compare the terms of twelve suppliers. Twelve helpers, one each.*
  - label: A clean desk
    text: |
      One part needs a lot of reading, and only a small result is of interest.

      *Read 200 log files and say when the error first appeared.* The main agent keeps its context free.
  - label: A fresh pair of eyes
    text: |
      Someone should judge who wasn't involved.

      *Review this change without knowing the reasons of its author.*
:::

"Because a real team has different roles too" isn't on the list. A model doesn't need a colleague who's better at planning. It's the same model.

## Why writing is hard to divide

Reading results can simply be put side by side. With **decisions** that isn't so. An example that has become famous among engineers: two agents are to build a small game together. One draws the background, the other the bird.

:::slides
title: Two agents, one game
nodes:
  c: agent 0,1.5 Main agent
  a: agent 5,0 Helper A
  b: agent 5,3 Helper B
  r: doc 10,1.5 Result
frames:
  - title: The work is divided
    text: "“You make the background, you make the bird.” Both assignments sound clear."
    links: ["c ~> a: background", "c ~> b: bird"]
  - title: Each makes silent decisions
    text: A chooses a cheerful comic style with pixels. B draws a realistic bird in 3D. Neither knows of the other.
    links: ["a ~> r: pixel comic", "b ~> r: realistic 3D"]
  - title: The parts don't fit
    text: Each is well made, and together they're useless. The main agent now has to repair what it could have done right from the start.
    links: ["r ~> c: doesn't fit"]
  - title: Better
    text: One agent decides and builds. It uses helpers for reading and checking, where silent decisions do no harm.
    links: ["c ~> r: builds it alone", "a ~> c: found examples", "b ~> c: checked it"]
:::

Hence the rule of thumb: **read in parallel, write alone.** If you do have to write in parallel, first fix everything that the parts share: style, names, interfaces. In writing.

:::sort
prompt: Can this be divided among several agents?
buckets: [Divides well, Better with one]
items:
  - {text: "Collect reviews of 30 products", into: Divides well, why: "Thirty independent searches."}
  - {text: "Write a novel, one agent for each chapter", into: Better with one, why: "Each chapter depends on what happened before."}
  - {text: "Look for security, speed and style problems in one change", into: Divides well, why: "Three independent readings of the same text."}
  - {text: "Redesign the login and all the pages behind it", into: Better with one, why: "Full of decisions that must fit together."}
:::

## The assignment decides

A helper starts with an empty desk. It knows nothing of the conversation, the customer or the detours so far. Everything it needs has to be in its assignment.

**Bad:** *"Research the chip shortage."* Three helpers with this assignment read the same five articles.

**Good:**

> Find out how the chip shortage affected European car makers in 2026. Another helper covers Asia, so leave that out. Prefer company reports to news articles. Report at most ten points, each with a source and a date. Stop after 15 searches, even if something is still open, and say what is missing.

A goal, a border, a preference, a form, an end. That's the same thing you'd write for a freelancer.

:::quiz
questions:
  - q: "Three research helpers return nearly the same results. What went wrong?"
    options: ["The model is too small", "The assignments didn't draw borders between them", "There were too few helpers", "The search engine is bad"]
    answer: 2
    why: "Same assignment, same path. Tell each one what the others are doing."
  - q: "What should a helper return?"
    options: ["Everything it has read", "Its complete history", "A short result in a fixed form, with sources", "Only “done”"]
    answer: 3
    why: "The point was to keep the main agent's desk clean. For long material, return the name of a file."
:::

## If you do it, do it like this

The arrangement that has proved itself in practice is simple. **One** agent leads. It talks to the user, knows the goal, hands out work, and puts it together. Helpers do their job and report. They don't talk to each other.

Free conversations among agents sound fascinating. In operation they're hard to control. They agree with each other, thank each other and go in circles, at your expense.

And set limits: the number of helpers, their steps, the total budget. Without them, an eager main agent will send out fifty helpers for a simple question.

:::order
prompt: Your single agent isn't good enough. What do you try, in which order?
items:
  - Read its transcripts and find the reason
  - Improve its tools and its context
  - Hand over heavy reading to one helper
  - Several helpers in parallel for independent parts
  - Compare result, time and cost with the single agent
why: "Often the first two are enough. And without the comparison at the end, you'll never know whether the team was worth its money."
:::

:::note
kind: insight
title: A moving border
text: "The better models get, the more a single one can do. Many divisions that made sense in 2024 are superfluous today. Look at your architecture once a year, and take helpers away on a trial basis. If nothing gets worse, you've made it cheaper and simpler."
:::

:::think
prompt: |
  An agent writes offers for customers. A colleague suggests adding a “critic agent” that checks each offer and sends it back until it's satisfied. What do you think of that?
answer: |
  The core is good: a fresh look finds things the author can't see. Three points need care. First, “until it's satisfied” has no end, because a critic that's asked to criticise will always find something. So one round, two at most. Second, give it concrete points: are the prices from the current list, does it answer all the customer's questions, are the delivery dates realistic? Without them it comments on style. And whatever can be checked exactly, such as prices and sums, shouldn't be done by an agent at all, but by code. Third, measure: 50 offers with and without the critic, judged blind by a salesperson. If nobody sees a difference, leave it out.
:::
