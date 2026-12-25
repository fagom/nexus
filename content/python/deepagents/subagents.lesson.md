---
title: The editor doesn't write everything themselves
level: advanced
minutes: 11
summary: "A magazine editor sends three reporters off, gets three pages back, and makes an issue out of them. The most important thing they do is the assignment. How to hand out tasks so that the right thing comes back."
outcomes:
  - Define specialists and have them called
  - Write assignments that need no queries
  - Choose between isolated and forked
  - Recognise when delegating does harm
key_points:
  - The gain is a clean context, not a second brain.
  - The subagent sees only the assignment. Everything it needs has to be in it.
  - Short results back. The rest into a file.
  - Independent things in parallel, dependent things not at all.
references:
  - {kind: docs, title: "Subagents", url: "https://docs.langchain.com/oss/python/deepagents/subagents", source: LangChain, minutes: 25, why: "All fields, the isolated and forked modes, and the advice at the end."}
  - {kind: article, title: "How we built our multi-agent research system", url: "https://www.anthropic.com/engineering/multi-agent-research-system", source: Anthropic, minutes: 20, why: "What goes wrong when assigning tasks, and what a good assignment looks like."}
  - {kind: article, title: "Don't Build Multi-Agents", url: "https://cognition.ai/blog/dont-build-multi-agents", source: Cognition, minutes: 12, why: "The counterarguments. Especially good on writing in parallel."}
interview:
  - q: What do you gain with subagents?
    level: intermediate
    a: "Mainly context isolation. The subagent reads thirty pages, and the main agent gets ten lines. It stays clear-headed and cheap. On top of that parallelism for independent parts, tools and permissions of its own, and possibly a cheaper model. The price is that it knows only what's in the assignment, and that I need more tokens overall."
  - q: Isolated or forked subagent?
    level: advanced
    a: "Isolated is the default, it sees only the assignment, good for separate tasks such as research. Forked inherits the entire history, good if it's to continue something that the main agent has already worked out, for example writing the review comments on the problems found. It costs more context, but can use the parent's prompt cache. In Deep Agents forking is still marked as beta."
---
The editor of a magazine is planning an issue about tea. They don't travel to Assam themselves. They call a reporter: "Assam, 600 words, how do small farmers live from tea, two quotes, by Friday."

On Friday there's one page. Not the 40 hours of recordings, not the bus tickets. **One page.** That's why the editor can keep the whole issue in their head.

## Hiring specialists

```python
from deepagents import create_deep_agent
from langchain.chat_models import init_chat_model
from langchain.tools import tool

@tool
def search_reviews(product: str) -> str:
    """Search customer reviews of a product."""
    return "412 reviews. Often praised: taste. Often criticised: the lid leaks."

model = init_chat_model("claude-sonnet-5-6", model_provider="anthropic", max_tokens=8000)
small = init_chat_model("claude-haiku-5-5", model_provider="anthropic", max_tokens=4000)

agent = create_deep_agent(
    model=model,
    subagents=[{
        "name": "review-reader",
        "description": "Reads customer reviews of ONE product and reports the three most frequent points. "
                       "Give it the product name.",
        "system_prompt": "Search the reviews. Answer in at most 5 lines: point, how often, one short quote.",
        "tools": [search_reviews],
        "model": small,
    }],
    system_prompt="You write product reports. Let review-reader read reviews, one call per product.",
)
r = agent.invoke({"messages": [("user", "What do customers say about the travel mug?")]})
r["messages"][-1].text                  # 'They like the taste, but the lid leaks.'
```

The main agent gets a tool `task(description, subagent_type)`. It chooses by the `description`, just as with every other tool.

:::slides
title: What the main agent sees
nodes:
  m: agent 0,1.4 Main agent
  s: agent 5.4,1.4 review-reader | own context
  t: tool 10.8,1.4 search_reviews
frames:
  - title: "The assignment"
    text: "One message. **More than this the subagent doesn't know.**"
    links: ["m ~> s: Travel mug: top 3 complaints"]
    hot: [s]
  - title: "The work"
    text: "It searches, reads, searches again. 30,000 tokens, in its own context."
    links: ["m -> s", "s <-> t"]
    hot: [t]
  - title: "The result"
    text: "Five lines come back. The rest is discarded."
    links: ["s ~> m: 5 lines"]
    hot: [m]
:::

If the main agent calls `task` several times in one round, the subagents run **at the same time**.

## The assignment decides

:::compare
title: The same request
tabs:
  - label: "Bad"
    text: |
      > "Find out about the semiconductor shortage."

      Since when? For whom? How much? Three subagents with this assignment all search the same thing, and bring back three general overviews.
  - label: Good
    text: |
      > "Which car makers named delivery problems with chips in their **quarterly reports for 2026**? Only the original reports, not newspapers. Return: company, quarter, one sentence, link. If you find nothing, say so. Not your job: prices and politics, someone else is doing that."

      Goal, sources, format, boundary, and what to do in case of failure.
:::

Anthropic describes exactly this as an early mistake with its research system: with short, vague instructions the subagents did the same work twice, or left gaps.

:::quiz
questions:
  - q: "The user said at the start: \"Only sources in English.\" The subagent brings back German ones. Why?"
    options: ["It's a bad model", "Coincidence", "Its tool is defective", "The sentence wasn't in the assignment. It doesn't see the conversation"]
    answer: 4
    why: "Tell the main agent in its system prompt: \"Repeat all the user's requirements in every assignment.\""
  - q: "The subagent returns 4,000 words. What did you lose?"
    options: ["The advantage: the main agent's context fills up again", "Nothing", "Time", "Quality"]
    answer: 1
    why: "Limit it in the system prompt (\"at most 5 lines\"), and have the long version written to a file. Then only its path comes back."
:::

## Isolated or forked?

By default a subagent starts empty. Sometimes that's a nuisance: the main agent has examined a mistake for 20 minutes, and now somebody is to write the report. Explaining everything again?

For that there's `"mode": "fork"`: the subagent inherits the whole history.

:::sort
prompt: Which mode?
buckets: [Isolated, Forked]
items:
  - {text: "Read the reviews of ten products", into: Isolated, why: "The history is of no use here, it only costs."}
  - {text: "Write the comments on the problems already found", into: Forked, why: "All the knowledge is in the history."}
  - {text: "Check the result with fresh eyes", into: Isolated, why: "Deliberately! Whoever knows the way there overlooks the same mistakes."}
  - {text: "Write the incident report after the search for the cause", into: Forked, why: "A continuation of the same work."}
:::

:::note
kind: warning
title: Forking is still new
text: "It needs deepagents 0.7.13 or newer, and is marked as beta in the documentation. Things may still change. Isolated is and remains the default."
:::

## When delegating does harm

:::diagram
title: Two halves that don't fit
nodes:
  m: agent 0,1.4 "Main agent"
  a: agent 5,0 Frontend | "date as text"
  b: agent 5,2.8 Backend | "date as number"
  x: panel 10,1.4 Doesn't fit together
links: ["m -> a", "m -> b", "a -> x", "b -> x"]
hot: [x]
caption: "Neither made a mistake. Each decided something that the other didn't know about."
:::

Reading in parallel is harmless: two reporters who both read about tea don't get in each other's way. **Writing** something connected in parallel is different. One agent, one after the other. Or define the interface beforehand.

:::order
prompt: "Introduce a subagent"
items:
  - "In the trace: what fills up the context?"
  - "Is this work self-contained?"
  - "Can the assignment be written in five sentences?"
  - "Define it, with few tools and a limited answer"
  - "Read the assignments that the main agent writes"
  - "Compare: quality, costs, duration, before and after"
why: "The fifth step shows nearly all the mistakes. You read an assignment and immediately know why nonsense came back."
:::

:::video
youtube_id: 5AkdMangfNk
title: "Dynamic Subagents: How to Run Parallel Agents Reliably in Deep Agents"
channel: LangChain
minutes: 25
why: "The next step: the agent starts subagents out of code, for hundreds of items."
:::

:::think
prompt: |
  Your agent is to compare 12 suppliers. It starts 12 subagents, each brings back half a page. The comparison is useless: one gives prices per kilo, another per box, three without tax, two found nothing and don't say so. What do you change?
answer: |
  The assignment allowed for twelve different interpretations. So **force the same form**:

  ```python
  from pydantic import BaseModel

  class Supplier(BaseModel):
      name: str
      price_per_kg_inr: float | None      # without tax
      delivery_days: int | None
      source_url: str | None
      missing: list[str]                  # what could not be found
  ```

  A subagent can have a `response_format`. The main agent then gets JSON instead of prose. "Per kilo, without tax" is now in the definition, and `missing` makes gaps visible.

  Then the next question: does the **main agent** even have to do the comparing? Twelve objects with numbers are a table. Sorting by price is done by `sorted()`, without error and free of charge.

  And the one after that: does it have to **start** the subagents? You know the 12 suppliers. A loop in the code (or `Send`) starts exactly 12, not 11.

  What's left for the model: reading each supplier's website, and at the end two sentences of recommendation. That's what it's good at. Often a design gets better by taking work **away** from the agent.
:::
