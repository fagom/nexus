---
title: The packing list for the trek
level: advanced
minutes: 9
summary: "Before a Himalayan trek you write a packing list. Not because you're stupid, but because you'll be tired on day three. When a to-do list helps an agent, why it's now optional, and what a good plan looks like."
outcomes:
  - Switch the to-do list on and read it
  - Say what it's for, and when it's unnecessary
  - Have a plan approved before it's expensive
  - Tell "done" from "ticked off"
key_points:
  - A plan at the end of the context reminds the agent of the goal.
  - Stronger models often need no list. Users like to see one all the same.
  - Items must be checkable. "Research" isn't one.
  - Ticked off isn't checked. Check the result, not the list.
references:
  - {kind: docs, title: "Deep Agents overview: Task planning", url: "https://docs.langchain.com/oss/python/deepagents/overview", source: LangChain, minutes: 10, why: "The section on planning: why it's opt-in now, and for what."}
  - {kind: docs, title: "Built-in middleware: To-do list", url: "https://docs.langchain.com/oss/python/langchain/middleware/built-in", source: LangChain, minutes: 10, why: "The TodoListMiddleware also works with a plain create_agent."}
  - {kind: article, title: "Effective context engineering for AI agents", url: "https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents", source: Anthropic, minutes: 15, why: "The section on long tasks: taking notes, summarising, splitting."}
interview:
  - q: What use is a to-do tool that does nothing?
    level: intermediate
    a: "It only writes a list into the state, but by writing it the model puts the goal and the state of things at the end of its context, where it's noticed most. That helps against drifting off after thirty steps. And I can show the list to the user, or have it approved. For strong models and short tasks the benefit is small, which is why Deep Agents has made it optional."
  - q: How do you know an agent's really finished?
    level: advanced
    a: "Not by its saying so, and not by a ticked list. I define at the start what can be checked, tests pass, the file exists with these sections, every claim has a source. The check is done by code, or a second model with clear criteria, and if it fails, the reason goes back. After a fixed number of rounds it ends with an honest statement of what's missing."
---
Seven days in the Himalayas. The evening before, you write a list: water filter, headlamp, pills, socks. You could remember it. But on day three at 4,000 metres, tired and cold, you're glad that you only need to **look** instead of thinking.

An agent gets "tired" too: the longer its history, the further away the original task. After 40 steps it's still working, but perhaps on something else.

## A tool that does nothing

```python
from deepagents import create_deep_agent
from langchain.agents.middleware import TodoListMiddleware
from langchain.chat_models import init_chat_model

model = init_chat_model("claude-sonnet-5-6", model_provider="anthropic", max_tokens=8000)
agent = create_deep_agent(model=model, middleware=[TodoListMiddleware()])

r = agent.invoke({"messages": [("user", "Plan our trek to Kedarkantha.")]})
[(t["status"], t["content"]) for t in r["todos"]]
# [('completed', 'Check the weather'), ('in_progress', 'List the gear'), ('pending', 'Book the bus')]
```

`write_todos` stores a list with three possible states. That's all. No reminder, no execution. So what's the point?

:::slides
title: Why it helps
frames:
  - title: "Step 1"
    text: "The task's right at the end of the context, so directly \"before the eyes\"."
    viz:
      - {type: array, title: "context", values: [task], tones: {0: found}}
  - title: "Step 30, without a list"
    text: "The task's far to the front. At the end there's a long web page about hiking boots. What was it again?"
    viz:
      - {type: array, title: "context", values: [task, "…", "…", "…", boots], tones: {0: dim, 4: bad}}
  - title: "Step 30, with a list"
    text: "When updating it, the model **writes the goal itself at the end again**: what's done, what's open."
    viz:
      - {type: array, title: "context", values: [task, "…", "…", boots, "list: 4 of 6"], tones: {0: dim, 4: found}}
:::

## Why optional?

Up to version 0.7 it was always included. Then it was made optional, since strong models stay on course even without it, and every update costs a round. According to the documentation it's still good for:

:::sort
prompt: A list or not?
buckets: [List, No list]
items:
  - {text: "Rework 25 files according to the same pattern", into: List, why: "Without it, it easily forgets three."}
  - {text: "Answer a question about an invoice", into: No list, why: "Two steps."}
  - {text: "A small, cheap model with a long task", into: List, why: "It benefits the most."}
  - {text: "The user is to see what's happening for ten minutes", into: List, why: "The list is the best progress display. Even if the model doesn't need it."}
  - {text: "\"Translate this text\"", into: No list, why: "One item is no list."}
:::

:::quiz
questions:
  - q: "You're unsure whether the list brings anything for your task. What do you do?"
    options: ["Leave it in, it does no harm", "Ask the model", "20 tasks with and without, compare success, costs and duration", "Leave it out"]
    answer: 3
    why: "It does cost: rounds and tokens. That's precisely the sort of question that evals answer in half an hour."
  - q: "All items are \"completed\". Is the task solved?"
    options: ["Yes", "Only with a strong model", "If there are more than 5", "Not necessarily. The model has ticked them off itself. Check the result"]
    answer: 4
    why: "A schoolchild ticks off \"tidied my room\" too."
:::

## What does a good item look like?

:::compare
title: The same plan, twice
tabs:
  - label: Vague
    text: |
      1. Do research
      2. Analyse
      3. Write report

      When is 1 finished? Never, or at once. This plan steers nothing.
  - label: Checkable
    text: |
      1. Current prices of the 4 competitors, with links, into `/prices.md`
      2. Table: price per user for 10, 100, 1,000 users
      3. Report, at most one page, recommendation first

      With each one, anybody can say whether it's done.
:::

You can get this through the system prompt: *"Every item names a result that somebody can check."*

## Approve the plan, not every step

With long tasks there's a good moment to ask a person: **after planning, before working.** The plan's ten lines long, and correcting it costs nothing. A wrong report after 12 minutes costs 12 minutes.

:::diagram
title: One stop in the right place
nodes:
  p: agent 0,1.4 Plan | 20 seconds
  u: user 4.6,1.4 Person | reads 10 lines
  w: agent 9.2,1.4 Work | 12 minutes
  c: guardrail 13.6,1.4 Check
links: ["p -> u", "u ~> w: ok", "u ..> p: not this one", "w -> c"]
hot: [u]
caption: "The cheapest correction is the one before the work. Coding agents call it plan mode."
:::

You can build that with two agents, or with an interrupt between planning and execution, as you know it from LangGraph.

:::note
kind: tip
title: The plan is allowed to change
text: "On day two the pass is closed. Whoever sticks to the packing list now gets stuck. A plan's a tool, not a contract. Tell the agent: \"Adjust the list if you learn something new.\" And if it changes a lot, it's worth telling the user."
:::

:::order
prompt: "A long task that ends well"
items:
  - "Fix how success is checked"
  - "Have a plan made with checkable items"
  - "A person looks at the plan"
  - "Work, and keep the list up to date"
  - "Check with code or criteria, not with the list"
  - "Say honestly what's missing"
why: "Most people begin at step 4. The first one is the most valuable: if you can't say how you'll recognise success, neither can the agent."
:::

:::video
youtube_id: GbzEDgcuGJU
title: "Deep Agents Explained"
channel: LangChain
minutes: 42
why: "Builds planning, files and subagents one after the other. Made before planning became optional, the ideas remain."
:::

:::think
prompt: |
  Your agent is supposed to check 80 product texts for errors. It makes a list, works through 23 of them, then writes: "I've checked all the texts, here's the summary." In the list, everything's ticked. What went wrong, and how do you prevent it?
answer: |
  Not a planning problem but one of **counting**. The model has lost the overview, has perhaps combined items ("check texts 24–80") and ticked them off. It isn't lying, it really continues what sounds plausible.

  A better prompt ("Check really ALL of them!") helps a little. This helps more:

  1. **Let code do the loop.** 80 texts are known. `for text in texts:` with one small call each, or `Send`. The model judges, the code counts. Then 23 out of 80 is impossible.
  2. If an agent has to do it: results per text into a file, and at the end a check in code: `len(checked) == 80`? If not, go back with "57 are missing: no. 24, 25 …".

  The general rule: whatever you can **count or enumerate** belongs in code. Models are good at judgement and bad at bookkeeping.

  And in the final report never only "done" but: "80 of 80 checked, 11 with errors". A number can be verified.
:::
