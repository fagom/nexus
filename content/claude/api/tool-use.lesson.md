---
title: Tool use
level: intermediate
minutes: 14
summary: How a model that only writes text can look up an order or book a room, and how to design tools it uses well.
outcomes:
  - Trace a tool call from the request to the final answer
  - Write a tool description that leads to the right choice
  - Return errors the model can recover from
key_points:
  - The model never runs anything. It asks for a tool, and your code decides and runs it.
  - The description is a prompt. Say what the tool does, when to use it and what it returns.
  - Send all results of one turn back together, each with the matching id.
  - Check permissions in your code, using the signed-in user and never the model's word.
references:
  - {kind: docs, title: Tool use with Claude, url: "https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview", source: Claude docs, why: "The full reference, with examples in every SDK language."}
  - {kind: article, title: Writing effective tools for agents, url: "https://www.anthropic.com/engineering/writing-tools-for-agents", source: Anthropic Engineering, minutes: 18, why: "The best guide to tool design, based on testing with real evals."}
  - {kind: article, title: Introducing advanced tool use, url: "https://www.anthropic.com/engineering/advanced-tool-use", source: Anthropic Engineering, minutes: 12, why: "Finding tools on demand, and calling them from code, for when you have many."}
interview:
  - q: Why shouldn't the user id be a parameter of a tool like `get_orders`?
    level: intermediate
    a: The model fills in the parameters, and its input includes text from users. Someone could write that they are a different customer. The identity has to come from your session, which the model can't influence. The tool only takes what the model may legitimately choose, such as a date range.
  - q: An agent has 60 tools and often picks the wrong one. What do you do?
    level: advanced
    a: First look at the calls and see which tools get confused. Merge tools that overlap and build a few around real tasks. Rewrite descriptions so that each says when to use it and when not. If many are really needed, load them on demand with tool search. Then measure with a fixed set of requests, so you know the change helped.
---
Ask a model "Where is order 4711?" and it can't know. It has no access to your database. With **tool use** you offer it a function, such as `get_order`, and let it ask you to call it. That one idea is the base of every agent.

## Asking, not doing

This is the point people most often get wrong: **the model never runs a tool**. It writes a structured request. Your program reads it, decides, runs the function, and sends back the result.

:::slides
title: "“Where is order 4711?”"
nodes:
  u: user 0,1 User
  app: server 3,1 Your code
  c: llm 6.4,1 Claude
  db: db 3,3 Orders
frames:
  - title: You send the question and the tools
    text: Along with the message goes a list of tools, each with a name, a description and its parameters.
    links: ["u -> app: question", "app ~> c: message + tools"]
  - title: Claude asks for a tool
    text: "The reply stops with `tool_use`. It contains a block with the tool name, the input `{order_id: 4711}` and an id."
    links: ["c ~> app: get_order(4711), id A1"]
  - title: Your code decides and runs it
    text: Is this user allowed to see this order? Only your code knows. If so, it asks the database.
    links: ["app ~> db: SELECT", "db -> app: shipped"]
  - title: You send back the result
    text: The history now has the question, Claude's request, and your result with the same id. Claude reads all of it again.
    links: ["app ~> c: result for A1"]
  - title: Claude answers
    text: Now it has the facts. It may also ask for another tool first, and the loop goes on.
    links: ["c ~> app: end_turn", "app ~> u: It ships tomorrow"]
:::

## The short version in code

The Python SDK has a helper, the **tool runner**, that takes care of this loop. You write an ordinary function:

```python
import anthropic
from anthropic import beta_tool

client = anthropic.Anthropic()

@beta_tool
def get_order(order_id: str) -> str:
    """Look up one order and its delivery status.

    Use this whenever the user mentions an order number or asks
    where a delivery is. Returns the status, the carrier and the
    expected date. It doesn't return payment details.

    Args:
        order_id: The order number, digits only, for example "4711".
    """
    order = orders.find(order_id, customer=current_user.id)
    return order.summary() if order else f"No order {order_id} for this customer."

runner = client.beta.messages.tool_runner(
    model="claude-opus-5-6",
    max_tokens=16000,
    tools=[get_order],
    messages=[{"role": "user", "content": "Where is order 4711?"}],
)
for message in runner:
    pass                      # each step of the loop
print(message.content[-1].text)
```

The type hints and the docstring become the tool's definition. Notice `current_user.id`. The customer comes from **your session**. If it were a parameter, the model would fill it in, and a user could talk the model into using someone else's.

:::note
kind: insight
title: When to write the loop yourself
text: The tool runner covers most cases. Write the loop by hand if a person has to approve certain calls, if you need to pause and continue later, or if you want full control over logging. The lesson on the agent loop shows how.
:::

## The description is a prompt

The model chooses tools by reading their descriptions. Compare:

:::compare
tabs:
  - label: Weak
    text: |
      **`search`**: "Searches the database."

      Which one? For what? What comes back? The model has to try it to find out.
  - label: Strong
    text: |
      **`search_help_articles`**: "Search our public help articles by keyword. Use it for questions about how the product works. Do not use it for a customer's own data, use `get_order` or `get_account` for that. Returns up to 5 titles with a link and a short extract. If nothing is found, try once more with fewer words."

      It says what, when, when not, what comes back, and what to do next.
:::

Good tool design comes down to a few habits:

- **Shape tools around tasks.** One `schedule_meeting` beats `list_users`, `list_events` and `create_event`, if meetings are what people ask for.
- **Use clear parameter names.** `customer_email` is better than `user`.
- **Return little.** Names and dates help the model. Internal ids and fifty unused fields only fill the context.
- **Limit choices.** If a status can only be open, closed or pending, say so with an enum.

:::quiz
questions:
  - q: "Claude often answers from memory when it should call your price tool. What do you change first?"
    options: ["Force the tool on every request", "Add “Use this for every question about a price, since prices change daily” to the description", "Lower max_tokens", "Rename the tool to IMPORTANT_price"]
    answer: 2
    why: The model needs to know when to use the tool, and why its own knowledge isn't good enough. Forcing a call isn't available on the newest models anyway.
  - q: "Claude asks for three tools in one reply. How do you return the results?"
    options: ["All three in one user message, each with its id", "One message per result", "Only the last one", "As one merged text"]
    answer: 1
    why: The model expects an answer to every request, in one message, matched by id. Independent calls can also run at the same time.
:::

## Errors are information

A tool will fail sooner or later. Don't let your program crash, and don't hide it. Tell the model, in words that help it take the next step:

```python
{
  "type": "tool_result",
  "tool_use_id": "A1",
  "is_error": True,
  "content": "Date must be YYYY-MM-DD. You sent '3 March'. Today is 2026-12-24."
}
```

With that message, the model corrects itself on the next try. With `Error 400`, it can only guess.

:::sort
prompt: A helpful result for the model, or not?
buckets: [Helpful, Not helpful]
items:
  - {text: "“No customer with that email. Ask the user to check the spelling.”", into: Helpful, why: "It says what happened and what to do next."}
  - {text: "“Error: null”", into: Not helpful, why: "Nothing to act on."}
  - {text: "“Found 340 results. Showing 10. Narrow the date range for fewer.”", into: Helpful, why: "It stays short and shows how to refine."}
  - {text: "A 9,000-line JSON dump", into: Not helpful, why: "The useful part drowns, and it stays in the context for the rest of the conversation."}
:::

## Tools that Anthropic runs

Some tools need no code of yours. With **server tools**, Anthropic does the work and puts the result into the reply:

| Tool | What it does |
|---|---|
| Web search | Finds current information, with sources |
| Web fetch | Reads a page or PDF at a given address |
| Code execution | Runs Python in a sandbox, for maths, data and files |

Two more features help when things grow. **Tool search** loads tool definitions only when they're needed, so fifty tools don't fill the context. With **programmatic tool calling**, Claude writes a small program that calls your tools, and only the program's result enters the context. That's a real gain when a task needs twenty calls whose details nobody will read.

:::think
prompt: |
  You're giving a support assistant a `refund_order` tool. What do you build into the **code** of the tool, and what do you leave to the prompt?
answer: |
  **In the code**, everything that must hold: the order belongs to the signed-in customer, it hasn't been refunded yet, the amount isn't more than was paid, and anything above a limit waits for a person. Also make it safe to call twice, since retries happen. **In the prompt**, the judgement: when to offer a refund, how to explain it, when to suggest an exchange instead. If someone tricks the model, the code should still say no.
:::
