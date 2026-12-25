---
title: An assistant with house rules
level: advanced
minutes: 12
summary: "An agent is a model that calls tools in a loop until it's finished. Middleware is the control at the airport: at fixed points, somebody looks at the hand luggage. That way a demo becomes something you can let loose on customers."
outcomes:
  - Build an agent with create_agent
  - Say what can be hooked in where
  - Use built-in middleware for limits, approval and personal data
  - Decide when no agent is needed
key_points:
  - Agent = model + tools + loop.
  - Middleware intervenes before and after the model and around every tool.
  - "First the limits: steps, costs, time."
  - Rules that must hold belong in middleware, not in the prompt.
  - If you know the steps beforehand, write them down. No agent.
references:
  - {kind: docs, title: "Agents", url: "https://docs.langchain.com/oss/python/langchain/agents", source: LangChain, minutes: 15, why: "create_agent with all its settings."}
  - {kind: docs, title: "Built-in middleware", url: "https://docs.langchain.com/oss/python/langchain/middleware/built-in", source: LangChain, minutes: 15, why: "The list of what's ready-made. Look here before writing your own."}
  - {kind: docs, title: "Custom middleware", url: "https://docs.langchain.com/oss/python/langchain/middleware/custom", source: LangChain, minutes: 15, why: "The hooks, their order, and what each may change."}
  - {kind: article, title: "Building effective agents", url: "https://www.anthropic.com/engineering/building-effective-agents", source: Anthropic, minutes: 20, why: "When a fixed workflow is better than an agent. Read it before the first one."}
interview:
  - q: What's an agent, and when don't you build one?
    level: intermediate
    a: "A model that decides itself in a loop which tool it calls next, until it's finished. I need this if the path can't be known beforehand. If I can write down the steps, I write a workflow, it's cheaper, faster and testable. Often it's a mixture, a fixed run in which one step is an agent with few tools."
  - q: What do you use middleware for?
    level: intermediate
    a: "For everything that applies to every run and that I don't want to leave to the model. Limits on model and tool calls, approval for risky tools, masking personal data, retrying and switching to a second model, shortening the history. It sits around the model call and around each tool call, so it can check, change, or prevent. A rule in a prompt is a request, one in middleware is enforced."
---
You run a small shop and hire an assistant. You don't say every single step. You say: "Take care of Mrs Rao's complaint", and give them access to the order list and the till.

They think, look things up, think again, do something, and in the end report back. That's an **agent**: a model that calls tools in a loop until the task is finished.

And because you're not standing beside them, there are **house rules**: above 500 rupees, ask me. Never read out a card number.

## An agent

```python
from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain.tools import tool

ORDERS = {"A-17": {"customer": "Rao", "total": 450, "status": "delivered damaged"}}

@tool
def get_order(order_id: str) -> str:
    """Look up an order: customer, total in rupees, status."""
    return str(ORDERS.get(order_id, f"No order {order_id}. Ask the customer for the number."))

@tool
def refund(order_id: str, amount: int) -> str:
    """Refund an amount in rupees. Look up the order first."""
    return f"Refunded {amount} rupees for {order_id}."

model = init_chat_model("claude-sonnet-5-6", model_provider="anthropic", max_tokens=2000)
agent = create_agent(model, [get_order, refund],
                     system_prompt="You help customers of a small shop. Be brief and honest.")

result = agent.invoke({"messages": [("user", "Order A-17 arrived broken, I want my money back.")]})
result["messages"][-1].text
```

:::slides
title: The loop
nodes:
  u: user 0,1.4 Customer
  m: llm 4.4,1.4 Model
  t: tool 9,0 get_order
  r: tool 9,2.8 refund
frames:
  - title: "Round 1"
    text: "\"I'd first look at the order.\""
    links: ["u -> m", "m ~> t: A-17"]
    hot: [m, t]
  - title: "Round 2"
    text: "It sees: 450 rupees, damaged. Next wish: refund 450."
    links: ["u -> m", "t ~> m: 450, damaged", "m ~> r: 450"]
    hot: [r]
  - title: "Round 3"
    text: "No further wish, but text. The loop ends."
    links: ["r -> m", "m ~> u: Your money is on its way."]
    hot: [u]
:::

Nobody has written down that `get_order` comes first. The model decided it, and it can decide differently tomorrow. That's its strength, and the reason why you need house rules.

## Middleware: control at fixed points

At the airport it doesn't matter where you're flying. Before the gate, your luggage is checked. **Always.**

:::diagram
title: Where you can hook in
nodes:
  s: user 0,1.4 Start
  bm: guardrail 3.4,1.4 before_model
  m: llm 7,1.4 Model | wrap_model_call
  am: guardrail 10.6,1.4 after_model
  t: tool 7,4 Tool | wrap_tool_call
links: ["s -> bm", "bm -> m", "m -> am", "am -> t: wish", "t -> bm: result"]
hot: [bm, am, t]
caption: "Two kinds: before/after (look and change) and wrap (around it: also prevent, repeat, replace)."
:::

A rule of your own:

```python
from langchain.agents.middleware import wrap_tool_call
from langchain.messages import ToolMessage

@wrap_tool_call
def refund_limit(request, handler):
    call = request.tool_call
    if call["name"] == "refund" and call["args"]["amount"] > 500:
        return ToolMessage("Refused: refunds above 500 need the owner. Tell the customer.",
                           tool_call_id=call["id"])
    return handler(request)            # otherwise carry on as normal
```

The tool isn't even called. And the model gets a sentence with which it can carry on.

:::quiz
questions:
  - q: "You write into the system message: \"Never refund more than 500.\" Is that enough?"
    options: ["Yes, models follow instructions", "Only with a large model", "No. It's a request. A persuasive customer or an error suffices. The limit belongs in the code", "Yes, in capital letters"]
    answer: 3
    why: "Put it in the prompt too, so the model doesn't even try it. But middleware is what you rely on."
  - q: "What happens to an agent without a limit when a tool always answers \"try again later\"?"
    options: ["It stops after 3 attempts", "It may keep trying, and you pay for each round, with a history that keeps growing", "LangChain notices", "It crashes"]
    answer: 2
    why: "The built-in emergency brake of LangGraph is at about 10,000 steps. You need one of your own, far below."
:::

## What's already there

```python
from langchain.agents.middleware import (
    HumanInTheLoopMiddleware, ModelCallLimitMiddleware, PIIMiddleware)
from langgraph.checkpoint.memory import InMemorySaver

safe_agent = create_agent(
    model, [get_order, refund],
    middleware=[
        ModelCallLimitMiddleware(run_limit=10),
        PIIMiddleware("credit_card", strategy="mask"),
        refund_limit,
        HumanInTheLoopMiddleware(interrupt_on={"refund": True}),
    ],
    checkpointer=InMemorySaver(),          # required so that it can pause
)
```

:::cards
title: Ready-made in LangChain
items:
  - {front: "ModelCallLimit, ToolCallLimit", back: "An end after n calls. Put it in **first**, always."}
  - {front: "HumanInTheLoop", back: "Pauses before certain tools, until a person agrees."}
  - {front: "PII", back: "Recognises email, card number and so on, and masks or blocks them."}
  - {front: "Summarization", back: "Summarises the old history when it gets too long."}
  - {front: "ModelRetry, ModelFallback", back: "Repeats in the event of an error, or switches to a second model."}
  - {front: "LLMToolSelector", back: "With very many tools: a small model preselects."}
:::

:::sort
prompt: Prompt or middleware?
buckets: [Prompt, Middleware]
items:
  - {text: "Answer kindly and briefly", into: Prompt, why: "Style. If it's a bit longer once, nothing happens."}
  - {text: "Never delete without approval", into: Middleware, why: "Must always hold."}
  - {text: "Look up the order before you promise something", into: Prompt, why: "A recommended way of working."}
  - {text: "At most ₹20 per conversation", into: Middleware, why: "Costs aren't a matter of persuasion."}
:::

## Do you need an agent at all?

:::compare
title: Three levels
tabs:
  - label: One call
    text: |
      "Sort this email." In, out. Cheap, fast, easy to test. Suffices surprisingly often.
  - label: A workflow
    text: |
      You know the steps: sort → look up → write a reply → check. **You** write the sequence, the model does the individual steps.
  - label: An agent
    text: |
      You don't know the steps. "Find out why the invoice is wrong." Here the freedom's worth its price.
:::

:::order
prompt: "From the idea to an agent in operation"
items:
  - "Try whether one call or a workflow is enough"
  - "Two or three tools, limits from the start"
  - "Collect 30 real tasks with the desired result"
  - "Watch the individual steps (tracing), improve tools and prompt"
  - "Approval for everything with an effect"
  - "A few users, observe, then more"
why: "Most people begin with twelve tools and without a limit. Then you can't tell what an error is due to."
:::

:::note
kind: warning
title: With structured results
text: "`create_agent(…, response_format=MySchema)` returns an object under `result[\"structured_response\"]`. For the current Claude models, write `ProviderStrategy(MySchema)` from `langchain.agents.structured_output`. Otherwise LangChain (checked with 1.6.0) forces a tool, and the API answers with error 400."
:::

:::video
youtube_id: ecqPrHBCY2s
title: "LangChain v1 Middleware: Building Safe, Reliable & Controllable AI Agents"
channel: Vaibhav Arora
minutes: 39
why: "Goes through the built-in ones and builds one itself."
:::

:::think
prompt: |
  Your agent resolves 80% of the complaints by itself. In the remaining 20%, it calls tools again and again until the limit takes effect. The first idea: raise the limit from 10 to 30. What do you do instead?
answer: |
  Look at what it does in those rounds, before giving it more of them. Read 20 of the traces. Typically you'll find:

  - **A tool doesn't help it any further.** `get_order` says "not found", without a hint. It tries A17, a-17, A 17 … → a better error message, or a search that forgives typing errors.
  - **It lacks a tool.** It'd need the delivery status and searches in the order for it in vain.
  - **It isn't allowed to give up.** Nothing says what to do if it can't be solved. → A tool `hand_over_to_human(reason)`. Often the biggest improvement of all!
  - **The task isn't solvable** (the customer hasn't stated a number). → Ask the customer rather than search.

  With a limit of 30 you'd have the same failures at three times the cost, and the customers would wait longer.

  And consider: 80% solved, 20% handed over cleanly with a summary is a **good** system. 20% that end in a dead end are what customers remember.
:::
