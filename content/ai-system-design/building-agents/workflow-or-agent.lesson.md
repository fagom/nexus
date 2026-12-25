---
title: Workflow or agent
level: intermediate
minutes: 12
summary: Who decides what happens next, your code or the model? The most important choice in any agent project.
outcomes:
  - Explain the difference with an example
  - Recognise the five common workflow patterns
  - Say when an agent is worth its price
key_points:
  - In a workflow your code sets the path. In an agent the model does.
  - If you can draw the steps, build a workflow. It's cheaper and easier to test.
  - Agents are for tasks where nobody knows the steps in advance, and where success can be checked.
  - Every agent needs a goal, a limit and a way to stop.
references:
  - {kind: article, title: Building effective agents, url: "https://www.anthropic.com/engineering/building-effective-agents", source: Anthropic Engineering, minutes: 20, why: "The article that gave these patterns their names. Still the best start."}
  - {kind: video, title: How We Build Effective Agents, url: "https://www.youtube.com/watch?v=D7_ipDqhtwk", source: AI Engineer, minutes: 15, why: "One of the authors explains it in a quarter of an hour, with a checklist."}
  - {kind: article, title: Agents, url: "https://huyenchip.com/2025/01/07/agents.html", source: Chip Huyen, minutes: 45, why: "A thorough look at tools, planning and how agents fail."}
interview:
  - q: Your team wants to build an agent that processes expense reports. What do you ask first?
    level: intermediate
    a: Whether the steps are known. Read the receipt, check it against the rules, book it or send it back. If that covers nearly all cases, it is a workflow with one or two model calls, and code controls the path. I'd send the odd cases to a person. An agent would be slower, cost more and take a different path now and then, which nobody wants in accounting.
  - q: What makes a task suitable for an agent?
    level: intermediate
    a: The steps depend on what is found on the way, the result can be checked, mistakes can be undone or caught, and the outcome is worth the cost. Fixing a bug is the standard example. You can't list the steps, but the tests tell you if it worked, and version control undoes it. If one of the four is missing, I look for a way to add it, or I choose a workflow.
deeper: [agents/agent-loops]
---
Two ways to get across a city. A **tram** runs on rails. It always takes the same route, you know when it arrives, and it can't get lost. A **taxi** goes wherever the driver thinks best. It handles roadworks and strange addresses, and it costs more.

Nobody would take a taxi because it's the more modern vehicle. In AI projects, people do that all the time.

## Who decides?

In a **workflow**, your code determines the steps. A model does the work in some of them, but it doesn't choose what comes next.

In an **agent**, the model decides. It gets a goal and some tools, tries something, looks at the result, and decides on the next step, until it thinks it's done.

:::slides
title: The same request on rails and off
nodes:
  q: user 0,1.5 Request
  a: service 4,0 Step 1 | read the receipt
  b: service 8,0 Step 2 | check the rules
  c: service 12,0 Step 3 | book it
  g: agent 4,3.4 Agent
  t: tool 9,3.4 Tools
frames:
  - title: "Workflow: the path is in the code"
    text: Read, check, book. Each time in the same order. If step 2 fails, you know exactly where to look.
    links: ["q ~> a: receipt", "a ~> b: amount, date", "b ~> c: fine"]
  - title: "Agent: the path emerges"
    text: "“Find out why this customer was charged twice.” The agent looks at the orders first."
    links: ["q ~> g: charged twice?", "g ~> t: orders of 4711"]
  - title: What it finds decides the next step
    text: Only one order. So it looks at the payments, finds two, and checks the log from that minute. Nobody could have written this path in advance.
    links: ["t ~> g: only one order", "g ~> t: payments, then the log"]
  - title: It decides when to stop
    text: The cause is found, and the agent reports. Your code sets the outer limits, such as at most 30 steps.
    links: ["g ~> q: retry after a timeout"]
:::

The simple test: **can you draw the steps on a sheet of paper?** Then build them. If you find yourself writing "it depends" at every second step, an agent may be right.

## Five workflows worth knowing

Most products that call themselves "agents" would be better off as one of these:

:::compare
title: The common patterns
tabs:
  - label: Chain
    text: |
      One step after another, with a check in between.

      *Write an outline → check it → write the text.*
  - label: Routing
    text: |
      First sort the request, then handle it with a specialised prompt.

      *Refund, technical question or complaint?*
  - label: In parallel
    text: |
      Several calls at once, then combine them.

      *Three reviewers look for different kinds of error. Or the same question five times, and the majority wins.*
  - label: Orchestrator
    text: |
      A model splits the task into parts, others do them, and it puts the results together.

      *A change that touches many files. How many isn't known beforehand.*
  - label: Write and judge
    text: |
      One writes, another criticises, and the first improves it. Twice at most.

      *A translation with a second pair of eyes.*
:::

The patterns can be combined, and they have one thing in common: **you know what will happen**. You can test each step, estimate the price and explain the outcome to someone.

:::sort
prompt: Workflow or agent?
buckets: [Workflow, Agent]
items:
  - {text: "Sort incoming emails and draft a reply", into: Workflow, why: "Two known steps."}
  - {text: "Find out why the tests have been failing since yesterday", into: Agent, why: "Each finding decides where to look next."}
  - {text: "Translate 40 product pages and check the terminology", into: Workflow, why: "The same steps for each page, all at the same time."}
  - {text: "Upgrade a library in a large project until everything runs again", into: Agent, why: "Nobody knows what will break. The tests tell you when it's done."}
:::

## When an agent is worth it

Ask four questions. If all the answers are yes, go ahead.

1. **Is the path open?** If you know the steps, you don't need one.
2. **Is it valuable enough?** An agent may use dozens of model calls. For a two-cent task that makes no sense.
3. **Can success be checked?** Tests, a sum, a comparison. Without that, the agent doesn't know when it's done, and neither do you.
4. **Is a mistake bearable?** Because it can be undone, or because someone looks before it counts.

Programming fits all four, which is why agents took off there first. "Answer our customers' emails by yourself" often fails at the third and fourth.

:::quiz
questions:
  - q: "Each step of an agent succeeds with 95% certainty. How likely is it that 20 steps in a row all succeed?"
    options: ["95%", "About 36%", "About 75%", "About 5%"]
    answer: 2
    why: "0.95 to the power of 20 is about 0.36. That's why an agent has to notice and repair its mistakes, and why fewer steps are better."
  - q: "What's the best reason to choose a workflow although an agent would work too?"
    options: ["You can predict the path, the cost and the time", "Workflows are more modern", "Agents can't use tools", "Models refuse long tasks"]
    answer: 1
    why: "Predictability is worth a lot, in operation and when something goes wrong."
:::

## If it's an agent, then with edges

An agent is, at heart, a small loop:

```python
while not done and steps < 30:
    reply = model(goal, history, tools)
    if reply.wants_tool:
        history += run(reply.tool)      # your code checks and carries out
    else:
        done = True
```

The model is only one line of it. The rest is yours, and there you decide how safe it is. Every agent needs:

- **a goal** with a sign by which it recognises success
- **limits** for steps, time and money
- **only the tools it needs**, and approval for the dangerous ones
- **a way to give up.** "I can't get any further, and here's what I know" is a good result. Without permission to say so, it will go in circles or claim success.

:::video
youtube_id: D7_ipDqhtwk
title: "How We Build Effective Agents"
channel: AI Engineer
minutes: 15
why: "Barry Zhang's three rules are easy to remember: don't build agents for everything, keep it simple, think like your agent."
:::

:::note
kind: insight
title: The best of both
text: "Rails outside and freedom inside. A workflow controls the main steps, and in *one* of them an agent works with narrow limits. For example: accept the ticket (code), investigate the cause (agent, read-only), propose a solution (one call), approve (a person), carry out (code). Many good systems look like this."
:::

:::order
prompt: In which order would you try things for a new AI feature?
items:
  - One call with a good prompt
  - The same call with looked-up facts
  - A fixed chain of two or three calls
  - A single agent with a few tools
  - Several agents
why: "Each step up costs more and is harder to test. Climb only when real examples show that the step below isn't enough."
:::

:::think
prompt: |
  A travel company wants an agent that plans trips *and* books them. What part of that would you make a workflow, and what part an agent?
answer: |
  Planning is a good job for an agent. The wishes are vague, one thing depends on another (flight, hotel, connection), and it's an open search. Nothing bad happens either, since looking around has no consequences. Booking is the opposite: fixed steps, real money, hard to undo. So the border runs right between the two. The agent produces a proposal in a fixed form, with prices and conditions. The customer sees it and presses a button. Then ordinary code books, checks whether the price is still valid, takes care of errors halfway through (the flight is booked and the hotel is gone), and sends the confirmation. The agent doesn't even have a booking tool.
:::
