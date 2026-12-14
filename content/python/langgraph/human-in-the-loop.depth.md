## Interrupt and resume

`interrupt(value)` pauses the graph, saves its state and returns the value to the caller. Later, `graph.invoke(Command(resume=answer), config)` continues. It requires a checkpointer and the same `thread_id`.

On resume the node runs again **from its beginning**, and `interrupt` then returns the answer. Anything before the call happens twice. Put side effects after the interrupt, or in a separate node.

## Where to pause

Before actions that are costly, irreversible or legally significant: payments, deletion, messages to customers, production changes. Too many prompts train people to approve without reading.

## Worked example

```python
from typing import TypedDict
from langgraph.types import interrupt, Command

class State(TypedDict):
    amount: int
    to: str
    result: str

def approve(state: State):
    decision = interrupt({"action": "transfer", "amount": state["amount"], "to": state["to"]})
    if decision.get("approve") is not True:
        return Command(goto="__end__", update={"result": "rejected"})
    return Command(goto="pay", update={"amount": decision.get("amount", state["amount"])})
```

The approver is shown the exact values that will be used. Only an explicit `True` approves; a missing or odd reply rejects. An edited amount is taken from the decision, and the payment node should check it against limits again, since a person can also make a mistake.

## Decisions and trade-offs

- **Approve, edit or reject** options add flexibility and code paths.
- **Who may approve?** Often not the person who asked.
- **Waiting time:** a pause may last days; decide when it expires.

## How it fails

- A side effect before the interrupt, performed again on resume.
- Approval of a summary that differs from the real action.
- Stale approval: the price or balance changed while waiting.
- Anyone who knows the thread id being able to resume it.

## In production

Authenticate the approver and record who decided what and when. Check preconditions again at execution. Make the action idempotent, so a double click does nothing extra. Monitor the age of pending approvals and escalate or cancel old ones.

## Debugging it

The classic surprise is that code before an interrupt runs twice. On resume, the node starts again from its first line, and the interrupt call then returns the human's answer. Anything with an effect placed above it, such as sending a message or writing a row, happens on both passes. Move effects after the interrupt, or into a later node, or make them idempotent.

If resuming does nothing useful, check that the same thread id is used, that a checkpointer is configured, and that the resume value has the shape the node expects. A node that accepts any truthy value will treat the string "no" as approval, so compare against explicit values.

## Testing it

Run to the interrupt and assert that nothing irreversible has happened yet. Resume with approval and check the action ran once. Resume with rejection, with an edited value, and with nonsense. Resume the same thread a second time and assert the action does not repeat.

## Designing the approval

Show the person what will actually happen: the recipient, the amount, the exact text or diff, not the model's summary of its own intention. Record who approved what and when. Bind the approval to the exact arguments, so that a change after review needs a new one. Give pending requests an expiry and a defined result when nobody answers.

Ask only where it matters. If people are asked to approve dozens of harmless steps, they approve by reflex and the control stops working. Gate irreversible, expensive or externally visible actions, and let reads run freely.

## Interview follow-ups

**Why not block a thread and wait?** Approval can take days. Persisting the state frees the process and survives deployments.

**Is this a security control?** Only if the tool itself refuses to act without a recorded approval. A pause the model can route around is a convenience.

## Under load

A paused run costs only storage, but thousands of them need managing: a queue reviewers can filter, an owner for each item, a count of how old the oldest is and an alert when it passes your promise. Deployments happen while runs wait, so new code must still resume old states: keep node names and state keys stable, or finish old runs on the old version. Handle two reviewers acting at once by accepting the first decision and rejecting the second. Sample approved actions afterwards, which tells you whether review is catching anything.

## When approval is refused

Define what happens next: the agent may try another way, explain to the user, or stop. It should not simply ask again with slightly different words.

## Check yourself

For a refund agent, decide which amounts need approval, who may give it, what they are shown, how long the request lives and what happens on silence. Then say what stops the same approval being used twice, and how you would prove afterwards who approved a particular refund and what exactly they saw.

Finally, try the unhappy path on paper: the approver clicks twice, the server restarts in between and the order is cancelled meanwhile.
