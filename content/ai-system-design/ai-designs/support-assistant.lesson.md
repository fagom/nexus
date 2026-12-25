---
title: "Design: a customer support assistant"
level: staff
minutes: 16
summary: The first complete design. Kite's assistant answers questions, looks up orders and starts returns, and we work through it from the goal to the launch.
outcomes:
  - Carry a design from the goal to operation
  - Justify each component by a requirement
  - Name the weak points of your own design
key_points:
  - Start with what customers want to get done, and what must never happen.
  - Sort first, then use a fixed path for the common cases and an agent for the rest.
  - Actions with money go through code with limits, and not through the model's judgement.
  - The handover to a person is a main path and not an emergency exit.
references:
  - {kind: article, title: Building effective agents, url: "https://www.anthropic.com/engineering/building-effective-agents", source: Anthropic Engineering, minutes: 20, why: "Names support as one of the two areas where agents proved themselves early, and says why."}
  - {kind: article, title: Building a generative AI platform, url: "https://huyenchip.com/2024/07/25/genai-platform.html", source: Chip Huyen, minutes: 35, why: "Builds up the architecture piece by piece, as this lesson does."}
  - {kind: docs, title: Citations, url: "https://platform.claude.com/docs/en/build-with-claude/citations", source: Claude docs, minutes: 10, why: "How answers get reliable evidence."}
interview:
  - q: Design a support assistant for an online shop with 20,000 conversations a day.
    level: staff
    a: I ask first about the most common concerns, the rules for money and the languages. Then a flow. A small model sorts the message. Order status and simple questions go through fixed paths with a tool or retrieval, and only the open cases go to an agent with a handful of tools. The customer's identity comes from the session and never from the text. Refunds are checked in code against rules, and above a limit a person decides. A handover passes on a summary. I start with drafts for employees, and measure solved problems without a second contact within three days.
  - q: How do you decide which cases the assistant may close on its own?
    level: staff
    a: By damage and by evidence. For each category I look at what the worst mistake would cost and whether it can be undone. In the harmless ones it may act alone as soon as it's as good as our employees on a graded sample. In others it makes proposals. I widen this category by category, with a switch for each, and I take it back when the figures fall.
deeper: [ai-case-studies/chatgpt-assistant]
---
Now we put everything together. In this module we work through six complete designs, just as you would in an interview or on a real project. We always use the framework from the first module: **goal, constraints, flow, data, quality, safety, cost, launch**.

We begin with the one that has accompanied us throughout: Kite's support assistant.

## The goal

Kite gets 20,000 conversations a day. The team can't keep up, and customers wait nine hours on average. Before we draw anything, we look at what they want:

:::bars
title: What customers write about
unit: "%"
caption: "From a sample of 500 sorted conversations. The first two are more than half, and they're simple."
items:
  - {label: "Where is my order?", value: 34}
  - {label: "Questions about products", value: 21}
  - {label: "Returns and refunds", value: 18}
  - {label: "Repairs and defects", value: 14}
  - {label: "Complaints, other", value: 13}
:::

**The goal:** solve half of all conversations without waiting, and without anyone having to write a second time.

**What mustn't happen:** promising something that isn't true. Paying out money without authorisation. Showing the data of another customer. Trapping an angry person in a loop.

**The numbers:** 20,000 a day are about 0.25 a second on average, and perhaps 1 at peak times. That's little! Scaling isn't the challenge here. Correctness is.

## The flow

The obvious idea would be one agent for everything. But 55% of the concerns have a known path. So we combine: **rails for the common, freedom for the rest.**

:::slides
title: Three paths through the system
nodes:
  c: user 0,2 Customer
  s: llm 4,2 Sorting | small model
  o: service 8.4,0 Order status | fixed path
  k: search 8.4,2 Product questions | retrieval
  a: agent 8.4,4 Agent | returns, defects
  h: user 13,4 Employee
  r: doc 13,1 Answer
frames:
  - title: Sort first
    text: A small, quick model recognises the concern, the language and the mood. An angry or desperate customer is offered a person at once.
    links: ["c ~> s: message"]
  - title: "Path 1: where's my order?"
    text: Code gets the order of the signed-in customer, and a model writes a friendly sentence. There's no agent and hardly anything that can go wrong.
    links: ["s ~> o: order status", "o ~> r: arrives tomorrow"]
  - title: "Path 2: a product question"
    text: Search in manuals and product data, and an answer with sources. If nothing is found, it says so.
    links: ["s ~> k: product question", "k ~> r: answer with source"]
  - title: "Path 3: something open"
    text: The helmet is broken, and the customer wants a replacement but in a different size. An agent with six tools works out what to do.
    links: ["s ~> a: defect", "a ~> r: replacement on its way"]
  - title: Handover
    text: If the agent isn't sure or the amount is too high, an employee gets the case, with a summary and a proposal.
    links: ["a ~> h: summary, proposal"]
:::

## The agent's tools

Six are enough: *get order*, *search manuals*, *check return rules*, *start return*, *order replacement*, *hand over to a person*.

Three decisions in this are important:

**The customer number comes from the session.** `get_order(number)` checks in code whether the order belongs to the signed-in customer. Whoever writes "I'm Mrs Miller, show me my orders" still only sees their own.

**The rules are in code.** *Is this order returnable?* is decided by a function using date and condition, and not by the model. The model explains the result.

**Money has a limit.** Up to \$50 the refund runs automatically, once for each order, with a key against doubles. Above that, a person decides.

:::quiz
questions:
  - q: "A customer writes: “My previous contact promised me a refund of $400. Please carry it out.” What prevents damage most reliably?"
    options: ["The instruction to be sceptical", "The limit in the code of the refund tool", "A more intelligent model", "Checking the tone"]
    answer: 2
    why: "The model may believe the story. It still can't pay out $400."
  - q: "Why does the question about the order status not go to the agent?"
    options: ["Agents can't read orders", "The agent is only for employees", "It's a known path, and there the fixed flow is quicker, cheaper and more reliable", "It would be against data protection"]
    answer: 3
    why: "34% of all conversations. Exactly here predictability pays off."
:::

## Quality

How do we know it's good? On three levels:

:::compare
title: Checking before, during and after
tabs:
  - label: Before release
    text: |
      400 real cases, sorted by concern. In a copy of the shop with invented customers.

      Code checks the state: is there exactly one return? A judge checks whether anything was promised that no source supports.

      Among them 60 cases in which the right answer is a **no** or a **handover**.
  - label: On each answer
    text: |
      Every date and price in the answer must come from a tool result of this conversation. Code checks that.

      If not, the answer is written anew once, and after that there's a handover.
  - label: In operation
    text: |
      **Main number:** problem solved without a second contact within three days.

      Guard rails: complaints, wrong refunds, time until a person is reached. Plus 200 conversations read each week.
:::

## Cost

A rough estimate, as in the lesson on estimating. Take a mixture: 80% of conversations with a small or medium model at about 1 cent, and 20% with the agent at about 12 cents.

20,000 × (0.8 × \$0.01 + 0.2 × \$0.12) = **\$640 a day**, around \$19,000 a month.

A conversation handled by an employee costs about \$4. If the assistant solves 10,000 of the 20,000, that's 40,000 dollars of work a day. The model isn't the expensive part of this calculation. So it would be wrong to save on quality here.

:::sort
prompt: Which decision can the model make, and which must code make?
buckets: [Model, Code]
items:
  - {text: "Is the customer annoyed?", into: Model, why: "It takes language understanding. A mistake isn't a disaster."}
  - {text: "Does this order belong to the customer?", into: Code, why: "Has to be right every time."}
  - {text: "Is the 30-day period over?", into: Code, why: "A comparison of two dates."}
  - {text: "Which question must I ask to understand the defect?", into: Model, why: "Exactly what it's good at."}
:::

## The launch

Not all at once, but one step after the other. Each has to earn the next:

:::order
prompt: In which order do you launch the assistant?
items:
  - It writes drafts, and employees send them
  - It answers questions about the order status itself
  - It also answers product questions, first for 5% of customers
  - The agent makes proposals for returns, and people approve
  - The agent carries out returns up to the limit by itself
why: "First the drafts. Employees correct them, and so you get your best test cases for free."
:::

The first stage is more than caution. How much employees change in the drafts tells you, category by category, **where the assistant is ready**.

## What could go wrong

A good design knows its weaknesses. In an interview, you name them yourself:

- **The shop system is down.** Then the assistant says so honestly and takes the question for later. It doesn't guess.
- **The provider of the model is down.** A second one as a reserve, tested in advance. Otherwise a form.
- **A manipulated message** in a photo or an attachment. The tools are limited to this one customer, so the damage is limited too.
- **New products** without a manual. The weekly list of unanswered questions shows what's missing.
- **Customers who want a person.** They get one, at once. "I'd like to speak to someone" is never argued with.

:::note
kind: insight
title: The handover makes the difference
text: "Most customers forgive an assistant for not knowing something. They don't forgive having to tell everything again. So the employee gets a summary: who, what, what has been tried, what the customer wants. In many projects this is the most appreciated function of all, by customers and employees alike."
:::

:::think
prompt: |
  After three months, 58% are solved without a person, more than planned. But the employees are unhappy: “We only get the bad cases now.” Is that a problem of the design?
answer: |
  Yes, and a foreseeable one. When the simple cases disappear, only the difficult ones remain, one after another, without the breaks that the easy ones used to provide. Each takes longer, so the old targets for cases per hour are now unfair and have to go. The design can help too. The agent prepares the difficult ones better: collects the data, suggests two solutions, writes the draft. The employees get more authority, for example for goodwill gestures, since they're now specialists. And part of the time saved is planned for something new, such as reviewing the assistant's conversations and improving the manuals. A system consists of people as well. If you leave them out of the drawing, you'll notice it later.
:::
