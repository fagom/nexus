## What the model sees

A tool is a function with a name, a description and an argument schema. `@tool` builds these from the signature and docstring. The model never runs anything: it returns a request to call a tool, your code executes it and sends the result back.

## Designing tools

Write the description for someone who has only that text: what it does, when to use it, what it returns and its limits. A few tools with clear, distinct purposes are chosen more reliably than many overlapping ones. Prefer `search_orders(customer_id, status)` to `run_sql(query)`.

## Results

Return short, relevant text or data. A tool that returns ten thousand rows floods the context. Return errors as messages that say how to fix the call, so the model can correct itself.

## Worked example: a tool that defends itself

```python
from typing import Literal
from langchain_core.tools import tool

def build_refund_tool(orders, user_id: str, limit_cents: int = 5000):
    @tool
    def refund(order_id: str, reason: Literal["damaged", "late", "other"]) -> str:
        """Refund one of the current user's delivered orders in full."""
        order = orders.get(order_id)
        if order is None or order["user_id"] != user_id:
            return "No such order for this customer."
        if order["status"] != "delivered":
            return f"Order is {order['status']}; only delivered orders can be refunded."
        if order["total_cents"] > limit_cents:
            return "Above the automatic limit. Tell the user a person will review it."
        orders.refund(order_id, idempotency_key=f"refund:{order_id}")
        return f"Refunded {order['total_cents']} cents."
    return refund
```

The user's identity comes from the server, not from an argument the model could be talked into changing. Ownership, state and a money limit are checked in code. The idempotency key stops a repeated call from paying twice.

## Decisions and trade-offs

- **Narrow or general tools?** Narrow is safer and needs more of them.
- **Read and write** deserve different treatment; writes may need approval.
- **Where to enforce rules:** always in the tool, never only in the prompt.

## How it fails

- Arguments invented or mistyped, such as an identifier that does not exist.
- A call repeated after a timeout, duplicating an effect.
- Tool output containing instructions that the model then follows.
- Secrets or other users' data returned into the conversation.

## In production

Authorise every call as the end user, with least privilege. Set timeouts and rate limits per tool. Keep an audit log of calls, arguments and results, with sensitive values removed. Test tools directly as ordinary functions, including hostile arguments, before letting any model use them.

## Debugging it

When the model picks the wrong tool, read what it was shown: the names, descriptions and argument schemas, all at once, as a stranger would. Two tools whose descriptions overlap will be confused. A description that says what the function does but not when to use it leaves the model to guess. When it passes wrong arguments, the fix is usually a clearer parameter name, a description with an example value, or an enum in place of a free string.

When a loop repeats the same call, look at what the tool returned. An empty result or a vague error gives the model nothing to change. A message such as "no order with that id; ids look like A-1234" lets it correct itself.

## Testing it

A tool is an ordinary function, so test it directly: valid input, missing fields, wrong types, another user's identifier, a repeat of the same call, and a dependency that times out. The permission check belongs inside the tool and needs its own test, because the model cannot be relied on to respect a rule written in a prompt.

Separately, test tool selection with a set of user requests and the tool each should lead to, including requests where no tool should be called. That second group is often forgotten, and it is where an eager agent does damage.

## Interview follow-ups

**How many tools can one agent have?** There is no fixed number, but choice gets worse and prompts get longer as the list grows. Group related operations, or route to a smaller set first.

**Which failures should the model see?** Ones it can act on. Internal stack traces and secrets should be logged, not returned.

**How do you make a side effect safe to retry?** Accept an idempotency key derived from the task, and record the outcome so a repeat returns it without doing the work again.

## Under load

Tools are where an agent meets your other systems, so protect those systems. Give each tool a timeout, a result size limit and a rate limit. Return a page of results with a way to ask for more, never ten thousand rows, since every byte returned is paid for again on each later step. Run independent read-only calls in parallel and keep writes one at a time. Log who asked, with which arguments and what happened, so an action can be traced to a person and a conversation.

## Check yourself

Take one tool you might write, such as cancelling an order, and list its checks: who is asking, whether it is theirs, whether the state allows it, whether it has been done already, and what the model is told in each case.
