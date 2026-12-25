---
title: The specialist departments
level: advanced
minutes: 12
summary: "A hospital has departments because one doctor can't do everything. Does your agent need that too? Subgraphs, supervisors and handovers, and the honest question of whether one good agent wouldn't be better."
outcomes:
  - Use a graph as a building block in another
  - Build a supervisor with specialists
  - Say what several agents cost
  - Decide in favour of one or several
key_points:
  - A compiled graph is a node. That's the whole trick.
  - The commonest pattern is specialists as tools of one boss.
  - Every handover loses knowledge. Pass on everything necessary explicitly.
  - Several agents for reading and researching, one for writing.
  - Begin with one. Split when you can measure the reason.
references:
  - {kind: docs, title: "Subgraphs", url: "https://docs.langchain.com/oss/python/langgraph/use-subgraphs", source: LangChain, minutes: 15, why: "Shared or separate state, and how it's saved."}
  - {kind: docs, title: "Multi-agent", url: "https://docs.langchain.com/oss/python/langchain/multi-agent", source: LangChain, minutes: 12, why: "Compares the patterns, with the number of model calls each needs."}
  - {kind: article, title: "How we built our multi-agent research system", url: "https://www.anthropic.com/engineering/multi-agent-research-system", source: Anthropic, minutes: 20, why: "When it's worth it. With measurements, and the mistakes on the way."}
  - {kind: article, title: "Don't Build Multi-Agents", url: "https://cognition.ai/blog/dont-build-multi-agents", source: Cognition, minutes: 12, why: "The opposite position. Read both, one after the other."}
interview:
  - q: When do you split one agent into several?
    level: advanced
    a: "If the task falls apart into independent parts, mostly reading and researching, then they run in parallel, each with a context of its own. Or if the areas need different tools and permissions, or belong to different teams. I don't do it because it looks tidy. Anthropic writes that their research system uses about 15 times the tokens of a chat. And with tasks whose parts depend on one another, like writing code, information gets lost at the handovers."
  - q: How do agents communicate in LangGraph?
    level: intermediate
    a: "Through the state. Either a subgraph shares fields with the parent graph, or I convert at the boundary, so call it inside a node with exactly the input it needs and take only the result. I prefer the latter for specialists, because their entire message history doesn't end up with the boss. For handovers, a node returns Command with goto and update."
---
In a hospital you first come to reception. Somebody asks what's wrong, and sends you to cardiology, or to the bone doctors. In every department there are people who can do **one** thing really well.

And you know the other side too: at each door you tell your story again. The X-ray's in the other building. Nobody has the overall view.

Both of these are true for agents.

## A graph inside a graph

A compiled graph is a node like any other:

```python
import operator
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END

class Lab(TypedDict):
    sample: str
    result: str

lab = StateGraph(Lab)
lab.add_node("measure", lambda s: {"result": f"{s['sample']}: normal"})
lab.add_edge(START, "measure")
lab.add_edge("measure", END)
lab_graph = lab.compile()

class Hospital(TypedDict):
    patient: str
    findings: Annotated[list[str], operator.add]

def send_to_lab(s: Hospital) -> dict:
    out = lab_graph.invoke({"sample": f"blood of {s['patient']}"})     # hand over only what's needed
    return {"findings": [out["result"]]}                               # take over only the result

h = StateGraph(Hospital)
h.add_node(send_to_lab)
h.add_edge(START, "send_to_lab")
h.add_edge("send_to_lab", END)
h.compile().invoke({"patient": "Asha", "findings": []})["findings"]    # ['blood of Asha: normal']
```

If both have **the same fields**, you can hang the subgraph in directly: `h.add_node("lab", lab_graph)`. If they have different ones, you translate in a node, as above. The lab doesn't need the whole patient file, and the ward doesn't need the measuring log.

## Three ways of working together

:::compare
title: Who has the say?
tabs:
  - label: Boss with specialists
    text: |
      One agent talks to the user. The specialists are its **tools**. It asks, gets a result, and decides on.

      The normal case. Clear responsibility, easy to follow.
  - label: Handover
    text: |
      Reception hands the conversation over completely: "I'll put you through to accounting." From then on accounting talks to the user.

      Good for customer service, where the areas have different rules.
  - label: Fixed sequence
    text: |
      A newsroom: research → write → fact check. The path is certain, every step may be an agent.

      Strictly speaking that's a workflow. Often the best solution.
:::

The first one, in code:

```python
from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain.tools import tool

model = init_chat_model("claude-sonnet-5-6", model_provider="anthropic", max_tokens=2000)

@tool
def price_table(item: str) -> str:
    """Current price of an item in rupees."""
    return {"chai": "15", "samosa": "20"}.get(item, "unknown")

price_expert = create_agent(model, [price_table], system_prompt="You know prices. Answer in one line.")

@tool
def ask_price_expert(question: str) -> str:
    """Ask the price expert. Give the full question with item and quantity: they see nothing else."""
    out = price_expert.invoke({"messages": [("user", question)]})
    return out["messages"][-1].text

boss = create_agent(model, [ask_price_expert], system_prompt="You serve customers.")
```

:::diagram
title: The boss sees only the result
nodes:
  u: user 0,1.4 Customer
  b: agent 4,1.4 Boss
  p: agent 9,0 Price expert | own context
  l: agent 9,2.8 Delivery expert | own context
  t: tool 13,0 price_table
links: ["u <-> b", "b <-> p: question / answer", "b <-> l", "p <-> t"]
hot: [b]
caption: "The expert may try out ten things. One line comes back. That keeps the boss's context clean, and that's the real benefit."
:::

## What gets lost at the door

:::quiz
questions:
  - q: "The customer said in turn 1 that they're allergic to nuts. In turn 8 the boss asks the dessert expert: \"Recommend a dessert.\" What happens?"
    options: ["The expert knows it from the history", "They ask", "They don't know, and may recommend nut cake. They only see what's in the question", "LangGraph passes it on"]
    answer: 3
    why: "Hence the sentence in the tool description: \"Give everything, they see nothing else.\" With several agents, this handing over is the main work."
  - q: "Two agents write two halves of an app at the same time. What's the typical result?"
    options: ["Twice as fast", "Two halves that don't fit together, because each made its own assumptions", "Better quality", "Nothing"]
    answer: 2
    why: "Every action contains unspoken decisions. When reading in parallel that's harmless, when writing it isn't."
:::

## What it costs

:::bars
title: Token usage compared with a chat (according to Anthropic, about their research system)
unit: "times"
caption: "A single agent uses about 4 times as many tokens as a chat, a system of several about 15 times. In return it was 90% better in their internal research test."
items:
  - {label: "Chat", value: 1}
  - {label: "One agent", value: 4}
  - {label: "Several agents", value: 15}
:::

For researching across many sources, worth it. For "Where's my parcel?", not.

:::sort
prompt: One agent or several?
buckets: [One, Several]
items:
  - {text: "Compare the annual reports of 20 companies", into: Several, why: "Independent, much to read, small results."}
  - {text: "Fix a bug in a module", into: One, why: "Everything's connected with everything."}
  - {text: "A support bot with 6 tools", into: One, why: "That's not many."}
  - {text: "HR questions and server administration", into: Several, why: "Different permissions. The HR agent shouldn't even have the server tools."}
:::

:::order
prompt: "Before you split up"
items:
  - "Build one agent with good tools"
  - "Measure where it fails"
  - "Improve tools and descriptions"
  - "Is it the context (too much read) or the permissions?"
  - "Then take out exactly one specialist, and measure again"
why: "Mostly you stop at step 3. And if you do split, you know what for."
:::

:::note
kind: tip
title: Different models for different roles
text: "One real advantage: the boss may use a strong model, the specialists that only search and summarise a small, cheap one. But first try the strong one alone with lower effort. It's often similarly cheap, and simpler."
:::

:::video
youtube_id: hvAPnpSfSGo
title: "LangGraph: Multi-Agent Workflows"
channel: LangChain
minutes: 24
why: "Builds the patterns one after the other: shared notepad, supervisor, hierarchy."
:::

:::think
prompt: |
  A design for a travel app: flight agent, hotel agent, budget agent, planning agent, critic agent, all talk with each other until they agree. It looks impressive on the slide. What do you ask, and what would you try first?
answer: |
  Questions:

  - **Who decides?** If hotel and budget disagree, who gives way? "Until they agree" isn't an end but a hope.
  - What does an agent do here that a **function** couldn't? "Budget" is an addition: `flights + hotel <= budget`. For this nobody needs a language model.
  - How do you find the mistake when a trip becomes too expensive? In the conversation of five agents?
  - How many model calls per trip? With five agents and four rounds quickly 20 to 40.

  First attempt: **one** agent with `search_flights`, `search_hotels`, and the budget check in code, which rejects plans that are too expensive with a reason ("₹4,200 too much"). Perhaps 6 calls. On 30 test trips, count: how many meet all the wishes?

  If this shows that it gets bogged down in 80 hotel offers, then take out **the hotel search**: a specialist that reads 80 offers and returns the best three. That's a good reason for a second agent: a lot goes in, a little comes out.

  Agents aren't employees. An organisation chart isn't an architecture. Split along the *context*, not along job titles.
:::
