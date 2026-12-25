---
title: From day labourer to project manager
level: advanced
minutes: 10
summary: "For a dripping tap you call someone for ten minutes. For building a house you need somebody who keeps files, delegates and holds out for weeks. What Deep Agents adds to a plain agent, and when that's too much."
outcomes:
  - Name what create_deep_agent comes with
  - Choose between create_agent, LangGraph and Deep Agents
  - Build a first deep agent with sensible limits
  - Judge what it costs
key_points:
  - The same loop as always, with a desk, a filing cabinet and staff.
  - Files, subagents, automatic tidying up of the context.
  - Planning has been optional since version 0.7.
  - Short tasks only get slower and more expensive with it.
references:
  - {kind: docs, title: "Deep Agents overview", url: "https://docs.langchain.com/oss/python/deepagents/overview", source: LangChain, minutes: 15, why: "What's in it. Moves quickly, so look here first, then at older articles."}
  - {kind: docs, title: "Deep Agents quickstart", url: "https://docs.langchain.com/oss/python/deepagents/quickstart", source: LangChain, minutes: 10, why: "A research agent in a few minutes."}
  - {kind: article, title: "Deep Agents", url: "https://www.langchain.com/blog/deep-agents", source: LangChain, minutes: 8, why: "Where the idea comes from: what do Claude Code, Deep Research and Manus have in common?"}
  - {kind: code, title: "langchain-ai/deepagents", url: "https://github.com/langchain-ai/deepagents", source: GitHub, minutes: 15, why: "The source, with examples. The default prompts are worth reading."}
interview:
  - q: What does a deep agent have that a simple tool agent doesn't?
    level: intermediate
    a: "The loop is the same. In addition it has a virtual file system to put things aside, subagents with a context of their own, and the harness tidies up the context by itself, large results go into files and old history is summarised. Optionally there's a to-do list. Together that lets it work for hundreds of steps without drowning in its own history."
  - q: When don't you take Deep Agents?
    level: intermediate
    a: "If the task is done in a few steps, create_agent is enough, with fewer tools and tokens. If I know the sequence, I write a graph, which I can test. And if I need tight control over each step, the harness gets in my way more than it helps. I take it for open tasks with lots of material, research, analysis, working on many files."
---
The tap drips. You call somebody, they come, ten minutes, done. They need a wrench and no filing system.

You're building a house. Now you need somebody who keeps the drawings in order, brings in electricians and plumbers, writes down what's been decided, and still knows in week 8 why the wall is where it is.

`create_agent` is the first. **Deep Agents** is the second.

## Why does a plain agent fail on long tasks?

Everything it reads stays in its context. After 40 web pages, the actual task is somewhere at the top, among 300,000 tokens of notes.

:::slides
title: The desk fills up
nodes:
  a: agent 0,1.6 Agent
  w: tool 5,0 Web pages
  c: panel 5,3.2 Context
  f: blob 10,1.6 Files
  s: agent 10,3.6 Subagent
frames:
  - title: "Plain agent"
    text: "Each page lands in the context, and stays there. Step 40 is slow, expensive and muddled."
    links: ["a -> w", "w ~> c: 40 pages", "c -> a"]
    hot: [c]
  - title: "Put aside"
    text: "Large results go into a **file**. In the context only: \"saved under /research/page7.md\", plus the first lines."
    links: ["a -> w", "w ~> f", "a -> c: only a note"]
    hot: [f]
  - title: "Delegate"
    text: "A **subagent** reads ten pages in a context of its own, and returns half a page."
    links: ["a ~> s: Read these ten", "s ~> a: half a page", "a -> f"]
    hot: [s]
:::

You can see it working. A tool here returns 400,000 characters. What reaches the model are about 700: the place where it was saved, and the beginning and the end (measured with deepagents 0.7.49).

## The first one

```python
from deepagents import create_deep_agent
from langchain.agents.middleware import ModelCallLimitMiddleware
from langchain.chat_models import init_chat_model
from langchain.tools import tool

@tool
def read_report(company: str) -> str:
    """Read the annual report of a company."""
    return {"Acme": "Revenue 120 crore, 15 % growth.", "Zeta": "Revenue 80 crore, flat."}[company]

model = init_chat_model("claude-sonnet-5-6", model_provider="anthropic", max_tokens=8000)

agent = create_deep_agent(
    model=model,
    tools=[read_report],
    system_prompt="You compare companies. Write your result to /report.md.",
    middleware=[ModelCallLimitMiddleware(run_limit=40)],
)
result = agent.invoke({"messages": [("user", "Compare Acme and Zeta.")]})
result["files"]["/report.md"]["content"]      # '# Acme vs Zeta\nAcme grows, Zeta stands still.'
```

It looks like `create_agent`, and what comes back is the same kind of thing: a LangGraph graph. Streaming, checkpoints, approvals, all of it works as you know it.

:::cards
title: What's in it without your doing anything
items:
  - {front: "Files", back: "`ls`, `read_file`, `write_file`, `edit_file`, `delete`, `glob`, `grep`. By default in the state, not on your disk."}
  - {front: "`task`", back: "Starts a subagent. A general one is always there, you can add specialists."}
  - {front: "`execute`", back: "Runs commands, but only if you connect a sandbox. Without one, it reports an error."}
  - {front: "Tidying up", back: "Large results go into files, old history is summarised. Prompt caching is switched on for Claude."}
:::

:::note
kind: warning
title: Many texts are out of date here
text: "Until version 0.7, a to-do list (`write_todos`) was always included, and nearly every article says so. Now you switch it on: `middleware=[TodoListMiddleware()]`. When it's worth it is in the next lesson."
:::

:::quiz
questions:
  - q: "The agent writes `/report.md`. Where's the file?"
    options: ["On your hard disk", "In the state of the graph. After the run you'll find it under result[\"files\"]", "In the cloud at LangChain", "In the context"]
    answer: 2
    why: "The default is virtual: harmless and temporary. If it should last, choose a different storage (two lessons further on)."
  - q: "You use a deep agent for \"What's the VAT on 500 rupees?\". What do you notice?"
    options: ["The same answer, but with a dozen extra tool descriptions and instructions in every call: slower and more expensive", "It's better", "It doesn't work", "It's cheaper"]
    answer: 1
    why: "The equipment is weight. For short trips you leave the tent at home."
:::

## Which one?

:::compare
title: Three layers of the same house
tabs:
  - label: LangGraph
    text: |
      **You determine the path.** Nodes, edges, branches. For runs that must be right and testable: applications, payments, approvals.
  - label: create_agent
    text: |
      **The model determines the path**, over few steps. Support bot, assistant with five tools.
  - label: create_deep_agent
    text: |
      **The model determines the path**, over many steps with much material. Research, analysis, reworking many files.
:::

They fit into each other: a deep agent can be a node in your graph, and your graph can be a subagent.

:::sort
prompt: What do you take?
buckets: [LangGraph, create_agent, Deep Agent]
items:
  - {text: "Loan application: check, wait for approval, pay out", into: LangGraph, why: "The path is fixed, and must be."}
  - {text: "Answer customer questions on opening hours and orders", into: create_agent, why: "Two or three steps."}
  - {text: "Read 60 contracts, and write a report on unusual clauses", into: Deep Agent, why: "Much material, open path, a document as the result."}
  - {text: "Move a project to a new library version", into: Deep Agent, why: "Many files, much to try out. (Or straight away a finished coding agent.)"}
:::

:::order
prompt: "Before letting it loose on something"
items:
  - "A limit on model calls"
  - "Only the tools it needs for this"
  - "Tracing on, or you don't know what it's doing"
  - "Three real tasks, and read the traces in full"
  - "Then look at how to improve the prompt and tools"
why: "A deep agent runs for ten minutes. Without a trace you only know at the end that it was wrong, and not from where on."
:::

:::video
youtube_id: ty8i2zl9q2c
title: "LangChain vs. LangGraph vs. Deep Agents: When to Use Each One"
channel: LangChain
minutes: 3
why: "The same question in three minutes, from the makers."
:::

:::think
prompt: |
  A deep agent researches a competitor for 9 minutes, 62 model calls, and delivers a good report. A colleague builds the same as a fixed run: 5 search queries, summarise each, one report. 50 seconds, 7 calls. The report is "nearly as good". Which one do you put into operation?
answer: |
  Probably the fixed one, and that's not a defeat. It costs perhaps a tenth, always takes about the same time, and if it's wrong you know in which of the seven steps.

  But look closely at "nearly":

  - Read ten reports side by side, without knowing which is which. Do the readers notice a difference?
  - **Where** is the agent better? Perhaps with unusual companies, where the five fixed queries find nothing.

  Then the combination is obvious: the fixed run for everything, and if it finds too little (fewer than 3 usable sources), the deep agent takes over. Most of it cheap, the difficult ones thorough.

  And the agent has shown you **which steps** are worthwhile. Many good workflows come about like this: let an agent run, read its traces, write down what it does every time.

  The freedom of an agent is worth its price if you **don't know** the path. As soon as you know it, write it down.
:::
