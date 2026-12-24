---
title: Multi-agent systems
level: advanced
minutes: 13
summary: Several agents can beat one by a wide margin, or cost fifteen times as much for the same result. Learn to tell in advance which it will be.
outcomes:
  - Judge whether a task gains from several agents
  - Write a delegation that prevents gaps and duplicate work
  - Name the typical failures and their remedies
key_points:
  - Several agents help mostly because they can use more context in parallel.
  - They suit wide searches with independent parts, and suit tightly connected work badly.
  - Most failures come from delegation, meaning unclear tasks, overlaps and missing facts.
  - Compare against one good agent with the same budget before you commit.
references:
  - {kind: article, title: How we built our multi-agent research system, url: "https://www.anthropic.com/engineering/multi-agent-research-system", source: Anthropic Engineering, minutes: 20, why: "The source for the numbers in this lesson, with honest remarks about what went wrong."}
  - {kind: article, title: Harness design for long-running application development, url: "https://www.anthropic.com/engineering/harness-design-long-running-apps", source: Anthropic Engineering, minutes: 20, why: "Shows a planner, a builder and a tester working together."}
  - {kind: docs, title: Agent teams, url: "https://code.claude.com/docs/en/agent-teams", source: Claude Code docs, why: "Try several cooperating agents without building anything."}
interview:
  - q: Why do multi-agent systems do well at research and often poorly at coding?
    level: advanced
    a: Research splits into independent questions, and the results can simply be put together. In code, the parts depend on each other. One agent's choice of a name or data format affects all the others, and they don't see each other's reasoning. So decisions conflict. Reading and reviewing code splits well, though. Writing usually works best with one agent, or after the interfaces are fixed.
  - q: How do you find out whether several agents are worth it?
    level: advanced
    a: Give one agent the same model, tools and token budget, and compare on the same tasks. Look at quality, cost and time. Many comparisons only show that more tokens help. If a single agent with a bigger budget is just as good, it wins, because it is simpler to run and debug.
---
If one agent is good, ten must be better? In one test at Anthropic, a team of agents beat a single one by 90%. In other cases, a team costs many times as much and delivers a mess. Both are true, and what matters is the kind of task.

## Why several can be better

The main reason isn't that they "discuss". It's **room**. Each agent has its own context window. Five agents can read five times as much, and each hands back only the essence.

Anthropic's research feature works like this: a lead agent plans, sends out several researchers at the same time, and writes the report from their findings. On an internal test it scored **90.2% higher** than a single agent using the same strongest model (Opus 4 at the time, in mid 2025).

:::slides
title: A research team at work
nodes:
  u: user 0,1.6 Question
  l: agent 2.8,1.6 Lead agent | plans
  a: agent 6.2,0 Researcher A
  b: agent 6.2,1.6 Researcher B
  c: agent 6.2,3.2 Researcher C
  r: doc 2.8,3.8 Report | with sources
frames:
  - title: The lead makes a plan
    text: “Which chip suppliers could we switch to?” It splits this into questions that can be answered independently, and saves the plan.
    links: ["u ~> l: question"]
  - title: Each researcher gets one clear part
    text: Suppliers in Asia, suppliers in Europe, and rules on exports. Each with a goal, limits and a format for the answer.
    links: ["l ~> a: Asia", "l ~> b: Europe", "l ~> c: export rules"]
  - title: They search at the same time
    text: Each fills its own context with dozens of pages. The lead sees none of that.
    hot: [a, b, c]
  - title: Only findings come back
    text: A page from each, with sources. The lead notices a gap and may send someone out again.
    links: ["a ~> l: findings", "b ~> l: findings", "c ~> l: findings"]
  - title: One author writes the report
    text: Writing isn't split up. One agent sees all the findings, so that the text is consistent.
    links: ["l ~> r: writes"]
:::

## What it costs

:::bars
title: Tokens used, compared with a normal chat
unit: "×"
caption: "From Anthropic's report on its research system, June 2025."
items:
  - {label: Chat, value: 1}
  - {label: One agent, value: 4}
  - {label: Several agents, value: 15}
:::

The same report has a sobering detail. On one hard search test, the **number of tokens used** alone explained 80% of the difference in results. In other words, a good part of the advantage came from spending more. So make a fair comparison: one agent with the same budget.

:::sort
prompt: Several agents, or one?
buckets: [Several agents, One agent]
items:
  - {text: "Compare 25 suppliers using public sources", into: Several agents, why: "Independent parts and lots of reading."}
  - {text: "Rebuild a login system", into: One agent, why: "Every decision affects the others."}
  - {text: "Check a contract from four points of view", into: Several agents, why: "Separate views of the same text. They shouldn't influence each other."}
  - {text: "Write a consistent 20-page paper", into: One agent, why: "One voice and one line of argument."}
  - {text: "Look for a security hole in 80 modules", into: Several agents, why: "Each module can be searched alone."}
:::

## Delegating is the hard part

Early versions of the research system made mistakes any new manager will recognise. For a simple question, the lead started 50 helpers. Two of them researched the same thing. Others searched endlessly for sources that didn't exist.

Better instructions for **handing out work** fixed most of it:

:::compare
tabs:
  - label: A poor assignment
    text: |
      "Research the chip shortage."

      Three helpers received something like this. One looked at the car crisis of 2021, and two at the supply chains of today, twice.
  - label: A good assignment
    text: |
      **Goal:** find European makers of 32-bit microcontrollers that could replace part X.

      **Out of scope:** Asian makers (another agent has those), and prices.

      **Sources:** makers' websites and data sheets first, news second.

      **Effort:** about 10 to 15 searches. Stop when new searches bring nothing new.

      **Answer:** a table with maker, part, delivery time and source. Mark anything you couldn't confirm.
:::

Each part has a purpose. "Out of scope" prevents duplicate work. "Effort" prevents endless searching. The fixed format makes the answers easy to combine.

:::quiz
questions:
  - q: "Two of your helpers return nearly the same findings. What's the first thing to change?"
    options: ["Use a larger model", "Give each one clear borders, including what the others are covering", "Add a third helper", "Let them talk to each other"]
    answer: 2
    why: The overlap was created when the work was handed out. A helper only knows what's in its assignment.
  - q: "Your five-agent system beats your old single agent. What do you still need to test?"
    options: ["Ten agents", "Nothing", "Whether one agent with the same token budget does just as well", "Whether users like the number five"]
    answer: 3
    why: More tokens alone improve results. Only the comparison with equal budgets shows what the team adds.
:::

## Roles that work

There are three proven uses for more than one agent:

1. **Splitting up a search.** Several look in different places, and one combines the results.
2. **Separating doing from judging.** One builds and another tests. As you saw in the lesson on verification, agents are too kind to their own work.
3. **Keeping rights apart.** One reads untrusted content and has no dangerous tools. Another acts and sees only a checked summary.

Imitating a company with a "CEO agent", a "designer agent" and a "tester agent" usually adds meetings and not quality. Split by **context and rights**, and not by job title.

:::note
kind: warning
title: Errors travel
text: |
  In a chain of agents, each accepts the last one's result as a fact. A guess in step one becomes a certainty in step four. Pass on **sources and doubts** along with the findings, and let someone check the important claims against the original.
:::

## Running it for real

Several agents bring the usual problems of distributed systems. A few things you will need:

- **Traces** that show who gave which task to whom, and what came back.
- **Saved state**, so that a crash in helper four doesn't cost you the other results.
- **Limits** for each agent and for the whole run.
- **Careful releases**, because runs that take an hour are still going when you deploy.

:::think
prompt: |
  A colleague proposes one agent each for frontend, backend and database, so that a new feature is finished three times as fast. What do you suggest?
answer: |
  The three parts meet at their **interfaces**, and that's where parallel agents make different assumptions: field names, error cases, what "deleted" means. Settle that first, in one session: the data model, the API with examples, and one end-to-end test that fails for now. Commit it. **After that**, frontend and backend can run in parallel, each in its own worktree and against the same agreement. At the end, one session joins them and makes the test pass. That is probably not three times as fast. But you'll be spared the afternoon of repairing three versions of the truth.
:::
