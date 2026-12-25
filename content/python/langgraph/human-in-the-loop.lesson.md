---
title: The manager has to sign
level: advanced
minutes: 11
summary: "The cashier can pay out ₹10,000 themselves. For ₹5 lakh they need a signature. The whole bank doesn't stand still while they wait. How a graph pauses, for a minute or three days, and what happens a second time when it continues."
outcomes:
  - Pause a graph with interrupt and continue it
  - Avoid double execution
  - Show a person what they really need to decide
  - Decide what needs approval
key_points:
  - interrupt saves and ends. Nothing is waiting in the memory.
  - Continue with Command(resume=…) and the same thread_id.
  - The node starts again FROM THE TOP. So no effects before the interrupt.
  - Show what will happen, not only "OK?".
  - Too many questions, and people click yes without reading.
references:
  - {kind: docs, title: "Interrupts", url: "https://docs.langchain.com/oss/python/langgraph/interrupts", source: LangChain, minutes: 20, why: "Including the rules at the end. Those are the traps."}
  - {kind: docs, title: "Human in the loop (Deep Agents)", url: "https://docs.langchain.com/oss/python/deepagents/human-in-the-loop", source: LangChain, minutes: 10, why: "The ready-made version for tools: approve, change, reject."}
  - {kind: article, title: "Building effective agents", url: "https://www.anthropic.com/engineering/building-effective-agents", source: Anthropic, minutes: 20, why: "On how much independence an agent should get."}
interview:
  - q: What happens technically with an interrupt?
    level: advanced
    a: "The node throws a special exception, LangGraph saves the state in the checkpointer and the call returns, with the interrupt's payload. No process is waiting. Later I call with Command(resume=value) and the same thread_id, possibly on a different server. The node is executed again from the beginning, and this time interrupt returns the value. So everything before it runs twice, and effects belong after it or in a node of their own."
  - q: Which actions do you have approved?
    level: intermediate
    a: "I look at two things, can it be undone, and how large is the damage. Reading never, a draft never, sending and money from a limit on, deleting always. If approval's too frequent, people click it away, so I'd rather have few with a good display. And I measure the rate, if 99.5 percent are approved unchanged, I raise the limit or have a rule decide."
---
At the bank counter. ₹10,000? The cashier pays out. ₹5 lakh? "One moment please, my manager has to sign."

Notice two things. The cashier doesn't stand frozen at the counter for three hours; they put the slip aside and serve the next customer. And the manager doesn't get asked "OK?" but sees the slip: name, account, amount.

## Pause and continue

```python
from typing import TypedDict
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt, Command

class Payout(TypedDict):
    name: str
    amount: int
    status: str

def ask_manager(s: Payout) -> dict:
    if s["amount"] <= 10_000:
        return {"status": "approved"}
    answer = interrupt({"question": "Pay out?", "name": s["name"], "amount": s["amount"]})
    return {"status": "approved" if answer == "yes" else "rejected"}

def pay(s: Payout) -> dict:
    return {"status": "paid" if s["status"] == "approved" else s["status"]}

g = StateGraph(Payout)
g.add_node(ask_manager)
g.add_node(pay)
g.add_edge(START, "ask_manager")
g.add_edge("ask_manager", "pay")
g.add_edge("pay", END)
bank = g.compile(checkpointer=InMemorySaver())

slip = {"configurable": {"thread_id": "slip-881"}}
r = bank.invoke({"name": "Rao", "amount": 500_000, "status": ""}, slip, version="v2")
r.interrupts[0].value          # {'question': 'Pay out?', 'name': 'Rao', 'amount': 500000}
```

Now nothing's running any more. No thread, no process. The slip's in the database. Three days later, perhaps on another server:

```python
r = bank.invoke(Command(resume="yes"), slip, version="v2")
r.value["status"]              # 'paid'
```

:::slides
title: What really happens
nodes:
  n: worker 0,1.4 ask_manager
  db: db 5,1.4 Checkpoint
  p: user 10,0 Manager
  y: worker 10,2.8 pay
frames:
  - title: "interrupt()"
    text: "The node breaks off at this point. State saved, the call returns."
    links: ["n ~> db"]
    hot: [db]
  - title: "Waiting"
    text: "Your program shows the question: a web page, a Slack message, an email. **Costs nothing**, lasts any length of time."
    links: ["db ~> p: Rao, 5 lakh?"]
    hot: [p]
  - title: "Command(resume=\"yes\")"
    text: "The node **starts again from the first line**. This time `interrupt()` returns \"yes\" instead of breaking off."
    links: ["p ~> n: yes", "n -> db"]
    hot: [n]
  - title: "On it goes"
    text: "As if nothing had happened."
    links: ["n ~> y"]
    hot: [y]
:::

## The node starts from the top

This is the most important sentence of the lesson. See what goes wrong:

```python
log = []

def bad(s: Payout) -> dict:
    log.append("SMS sent")                       # before the interrupt!
    answer = interrupt("Pay out?")
    return {"status": answer}

b = StateGraph(Payout)
b.add_node(bad)
b.add_edge(START, "bad")
x = b.compile(checkpointer=InMemorySaver())
t = {"configurable": {"thread_id": "1"}}
_ = x.invoke({"name": "Rao", "amount": 1, "status": ""}, t)
_ = x.invoke(Command(resume="yes"), t)
log                                              # ['SMS sent', 'SMS sent']
```

Two text messages. Everything that has an effect belongs **after** the interrupt, or in a node of its own (as `pay` above).

:::quiz
questions:
  - q: "Before the interrupt, a node calls a model to write a draft that the manager is to approve. What happens on resuming?"
    options: ["The model's called again and possibly writes a DIFFERENT text from the one that was approved", "Nothing", "The draft is saved", "Error"]
    answer: 1
    why: "Dangerous: something's approved that isn't sent. The draft in one node, the question in the next. Then the draft is in the state."
  - q: "Why must there be no `try: … except Exception` around interrupt()?"
    options: ["It's slow", "Forbidden by Python", "It's allowed", "interrupt works through an exception. You'd catch it, and it never pauses"]
    answer: 4
    why: "The node would run on as though somebody had answered."
:::

## Not only yes or no

:::compare
title: What a person can answer
tabs:
  - label: Approve
    text: |
      Carry it out as it is.
  - label: Change
    text: |
      "Yes, but only 3 lakh." Return the changed arguments, not just a yes: `Command(resume={"amount": 300_000})`.
  - label: Reject, with a reason
    text: |
      "No, the account is blocked." The reason goes into the state, and the agent can say it to the customer or look for another way. A bare "no" often leads to it trying the same thing again.
:::

For agents it's ready-made: `HumanInTheLoopMiddleware(interrupt_on={"refund": True})` pauses before the tool, and is resumed with `Command(resume={"decisions": [{"type": "approve"}]})`.

:::note
kind: tip
title: The question is the interface
text: "Bad: \"The agent wants to call `send_email`. OK?\" Good: recipient, subject and full text, and why. Whoever approves must see **exactly what will happen**, and not the summary by the model that wants to do it."
:::

## What needs a signature?

:::sort
prompt: Approval?
buckets: [No approval, Approval]
items:
  - {text: "Read a customer's orders", into: No approval, why: "Changes nothing."}
  - {text: "Create a draft of an email", into: No approval, why: "The approval is the sending."}
  - {text: "Delete a production table", into: Approval, why: "Always. Or better: don't offer this tool at all."}
  - {text: "Refund ₹150", into: No approval, why: "Small and frequent: a limit in the code, and a daily total."}
  - {text: "Send 4,000 customers an email", into: Approval, why: "Can't be taken back."}
:::

If the agent asks about everything, after two days people click "yes" without looking. Then you have the costs of a control without the control. **Few questions, but important ones.**

:::order
prompt: "Introduce it"
items:
  - "List all tools with an effect"
  - "Can it be undone? How large is the damage?"
  - "Rules in the code for the small ones"
  - "Approval for the rest, with a complete display"
  - "Decide what happens if nobody answers"
  - "Count how often it's rejected or changed"
why: "The fifth step is missing nearly everywhere. After 24 hours: remind, somebody else, or reject? By then the price could be out of date, too."
:::

:::video
youtube_id: 6t7YJcEFUIY
title: "LangGraph interrupt: Making it easier to build human-in-the-loop agents"
channel: LangChain
minutes: 7
why: "Shows interrupt and Command(resume) in the smallest possible graph."
:::

:::think
prompt: |
  The approval arrives: the manager clicks "yes". The connection is slow, nothing seems to be happening, they click again. Two requests with `Command(resume="yes")` hit your server. What can happen, and what do you do about it?
answer: |
  The first one continues the graph: `pay` runs. The second may come while the first is still running, or right after it. Depending on the moment there's an error, nothing, or in the worst case both read the same checkpoint and **both pay**.

  Three safeguards, of which you want at least two:

  1. **Before resuming, check** whether the thread is still waiting: `bank.get_state(slip).next` is `()` when it's finished. Together with a lock per thread_id (for example a Postgres advisory lock), so that two don't check at the same time.
  2. **An idempotency key** on the payment: "slip-881". The payment service recognises the second one and does nothing. This is the safeguard that holds even if everything else fails.
  3. In the interface, disable the button after the click. Nice to have, no more. The browser isn't under your control.

  And **who** clicked? Check on the server whether this person may approve, and record who approved what, and when. The approval of 5 lakh is worth nothing if anyone with the link can give it.

  You see: the LangGraph part is three lines. The actual work is the same as with any payment button.
:::
