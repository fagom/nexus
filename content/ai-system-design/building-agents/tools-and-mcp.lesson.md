---
title: Tools and MCP
level: intermediate
minutes: 13
summary: How a model acts on the world, how to design tools it can use well, and what a common standard gives you.
outcomes:
  - Describe a tool call from request to result
  - Design tools for a model and not for a programmer
  - Explain when MCP helps and when it doesn't
key_points:
  - The model never runs anything. It asks, and your code decides.
  - Few tools with a clear purpose beat a copy of your entire API.
  - The answers of a tool are part of the prompt. Keep them short and helpful.
  - MCP is a common plug. You build a connection once, and many assistants can use it.
references:
  - {kind: article, title: Writing effective tools for agents, url: "https://www.anthropic.com/engineering/writing-tools-for-agents", source: Anthropic Engineering, minutes: 18, why: "The most useful article on tool design, with before-and-after examples."}
  - {kind: docs, title: "What is the Model Context Protocol?", url: "https://modelcontextprotocol.io/docs/getting-started/intro", source: modelcontextprotocol.io, minutes: 8, why: "The official introduction to the standard."}
  - {kind: article, title: Code execution with MCP, url: "https://www.anthropic.com/engineering/code-execution-with-mcp", source: Anthropic Engineering, minutes: 14, why: "What to do when there are hundreds of tools. Let the model write code that calls them."}
interview:
  - q: You're connecting an agent to an internal system with 80 REST endpoints. How do you turn them into tools?
    level: intermediate
    a: Not one to one. I look at the tasks people actually do and build perhaps six tools around them, for example find_customer, get_order_history and open_ticket. One tool may call four endpoints. It returns only the fields that matter, with names in place of internal IDs. I watch real transcripts to see where the agent goes wrong, and then change names, descriptions or results. For rare needs I keep a general read-only query tool.
  - q: What does MCP give you, and what doesn't it?
    level: intermediate
    a: It standardises how an application finds and calls tools and data, so one server works with many clients and I don't write a new adapter for each. It doesn't make tools good, safe or fast. A badly designed tool stays bad, permissions are still my job, and a server from a stranger is code and text that I have to trust. If only one application uses the function, an ordinary function call is simpler.
deeper: [agents/tool-calling, agents/mcp]
---
A model can only write text. It can't read a database, send an email or look at the clock. And yet assistants do all of that. How?

By an agreement. The model writes, in a fixed form, **what it would like to do**. Your program reads this, does it, and writes the result back into the conversation. That's called a **tool call**.

## One call, step by step

:::slides
title: “Where is my order?”
nodes:
  u: user 0,1.5 Customer
  p: service 4.4,1.5 Your program
  m: llm 9,0 Model
  d: db 9,3.4 Order system
frames:
  - title: You offer tools
    text: "With the question, the model gets a list: `get_order(number)`, “Status and delivery date of an order. Use it when someone asks about a parcel.”"
    links: ["u ~> p: where is 5512?", "p ~> m: question, list of tools"]
  - title: The model asks
    text: It doesn't answer yet, but returns a request in a fixed form. Nothing has happened so far.
    links: ["m ~> p: get_order(5512)"]
  - title: Your program decides
    text: Does order 5512 belong to this customer? Are the values valid? Only then does it call the system. This is the place for all security checks.
    links: ["p ~> d: does it belong to them?", "d ~> p: in Lyon, tomorrow"]
  - title: The result goes back
    text: The model reads it like any other text, and now writes the answer.
    links: ["p ~> m: in Lyon, tomorrow", "m ~> p: it arrives tomorrow", "p ~> u: it arrives tomorrow"]
:::

The third picture is the important one. **The model proposes, your code decides.** A request from the model deserves as much trust as a form submitted by a stranger on the internet. It could be wrong, or somebody could have talked the model into it.

## Design for a reader without experience

Your colleague knows that `status: 7` means "delayed". The model doesn't. It sees only the name, the description and the result. Good tools are therefore different from good programming interfaces.

:::compare
title: The same function, two designs
tabs:
  - label: Copied from the API
    text: |
      `GET_ORD_V2(id, flags, inc)`, "Gets order."

      It returns 200 fields, among them `cust_ref: 88213` and `st: 7`.

      The model has to guess what `flags` is. It needs three more calls to turn numbers into names. The 200 fields fill the context.
  - label: Made for a model
    text: |
      `get_order(order_number)`, "Status and expected delivery of one order. The number has four or five digits and is in the confirmation email."

      It returns: *Order 5512, helmet Trail 300, size M. Delayed. Now in Lyon, expected 14 March.*

      One call and everything is clear.
:::

What has proved itself:

- **Few tools, each with one job.** If a person can't say which of two tools fits, the model can't either.
- **Build around tasks.** "Reschedule a delivery" and not "read, change and write a record".
- **Return little**, and with names. If there's more: "Showing 10 of 230, narrow it down by date".
- **Write helpful errors.** "Order 551 not found. Numbers have at least four digits. Please ask the customer" leads to a good next step. "Error 404" leads to a guess.

:::note
kind: tip
title: Read the logs
text: "You'll only find out how good your tools are by watching. Read twenty real runs. If the agent calls something twice, puts in wrong values or ignores a tool, that's hardly ever “stupidity”. Usually a name or a description is unclear."
:::

:::quiz
questions:
  - q: "Where do you check whether this customer may see the order?"
    options: ["In the description of the tool", "In the instructions for the model", "In the model's answer", "In your program, before the tool runs"]
    answer: 4
    why: "Only there is it certain. All other places are requests to the model."
  - q: "The agent keeps asking for `search_orders` with an empty search text and gets 5,000 results. What's the best remedy?"
    options: ["Return the first 10, the total number, and a hint on how to narrow it down", "A stronger model", "A ban in capital letters", "More memory"]
    answer: 1
    why: "The tool can guide its user. The next call will be better, and the context stays small."
:::

## MCP: one plug for all

Suppose you've built good tools for your ticket system. Now they should work in the chat app, in the code editor and in your own agent. Without a standard, you'd write the connection three times. And everyone else with a ticket system does the same.

The **Model Context Protocol**, MCP for short, is the common plug. You build **one** server that offers your tools. Every application that speaks MCP can find and use them.

:::diagram
title: Without a standard, everything times everything. With one, only once each.
caption: Three applications and three systems. Nine connections become six, and with every new application you save more.
nodes:
  a: client 0,0 Chat app
  b: client 0,2 Editor
  c: agent 0,4 Your agent
  p: gateway 5,2 MCP | common language
  x: server 10,0 Tickets
  y: server 10,2 Documents
  z: server 10,4 Calendar
links: ["a -> p", "b -> p", "c -> p", "p -> x", "p -> y", "p -> z"]
:::

Besides tools, a server can offer data for reading and prepared prompts. The major providers support the standard, and there are ready servers for hundreds of services.

What MCP **doesn't** solve: it makes no bad tool good. It doesn't check who may do what. And a server from a stranger can contain anything, including descriptions that try to steer your agent.

:::sort
prompt: Is MCP worth it here?
buckets: ["Yes", A plain function is enough]
items:
  - {text: "Our knowledge base should be usable in five different assistants", into: "Yes", why: "Build once, use five times."}
  - {text: "A helper that only our one agent uses, in the same program", into: A plain function is enough, why: "No need for a server and a protocol in between."}
  - {text: "Our customers want to connect our product to their own AI", into: "Yes", why: "You don't know their applications. That's exactly what standards are for."}
  - {text: "Calculating a date inside our service", into: A plain function is enough, why: "Three lines of code."}
:::

## When there are too many

Each tool takes up space in the prompt with its name and description. With 50 it gets crowded, and with 500 it doesn't work any more: too expensive, and the model picks the wrong one.

There are two ways out:

- **Look up tools.** The model first sees only a search. "What can I do with invoices?" brings the three that fit.
- **Let it write code.** Rather than making twenty single calls and reading each result, the model writes a small program that calls the tools, filters the data and returns only the result. The 10,000 rows in between never enter the context.

Both have become common in 2026. But first check whether you really need that many. Most agents that work well have **fewer than fifteen**.

:::order
prompt: How do you develop a good set of tools?
items:
  - Write down ten tasks that the agent should solve
  - Build the few tools that these tasks need
  - Let the agent work and read the transcripts
  - Improve names, descriptions and results
  - Only then add more tools
why: "The tasks come first. If you start with the interface of your system, you'll get tools that nobody needs."
:::

:::think
prompt: |
  Your agent has a tool `send_email(to, subject, body)`. The security team is nervous. What would you change, without taking the ability away?
answer: |
  Make the tool narrower, so that misuse isn't possible. Does it need to write to *any* address? If it only answers customers, call it `reply_to_ticket(ticket_id, body)`. The address then comes from the ticket and not from the model, so nobody can persuade the agent to send data elsewhere. Then ask how independent it has to be. In the beginning, create drafts that a person sends. Later allow certain harmless types to go out directly, with a daily limit. Log everything. And check in code before sending: no attachments, no links to foreign addresses, no more than one recipient. The model notices hardly any of this. It simply has a tool that can do exactly what's needed.
:::
