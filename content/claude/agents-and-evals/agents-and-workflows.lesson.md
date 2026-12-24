---
title: Workflows or agents?
level: advanced
minutes: 14
summary: Most AI features need less agent than you'd think. Learn the five workflow patterns, and the four questions that justify a real agent.
outcomes:
  - Tell a workflow from an agent by asking who decides the next step
  - Recognise five workflow patterns and where each fits
  - Argue for or against an agent in a design review
key_points:
  - In a workflow your code decides the next step. In an agent the model does.
  - Start with the simplest thing that works, and add steps only when measurements show a gain.
  - An agent pays off when the path can't be known in advance and mistakes can be caught.
  - The strongest systems are often mixed, a fixed frame with one agent step inside.
references:
  - {kind: article, title: Building effective agents, url: "https://www.anthropic.com/engineering/building-effective-agents", source: Anthropic Engineering, minutes: 20, why: "The classic from December 2024 that named these patterns. The ideas hold, though the tools it mentions have moved on."}
  - {kind: video, title: "How We Build Effective Agents", url: "https://www.youtube.com/watch?v=D7_ipDqhtwk", source: "AI Engineer, Barry Zhang", minutes: 15, why: "One of its authors on when not to build an agent."}
  - {kind: video, title: Tips for building AI agents, url: "https://www.youtube.com/watch?v=LP5OCa20Zpg", source: Anthropic, minutes: 18, why: "A relaxed conversation about what works in practice."}
interview:
  - q: A product manager wants "an agent" that sorts support tickets. What do you propose?
    level: advanced
    a: One call that returns the category as structured output, and a routing step in code. The path is always the same, so there is nothing for an agent to decide. It is cheaper, faster and easy to test. I would look at an agent for the next part, researching the difficult tickets, since each of those takes a different path.
  - q: Why do errors weigh more in an agent than in a single call?
    level: advanced
    a: Each step builds on the last. If a step is right 95 percent of the time, twenty steps in a row all succeed only about 36 percent of the time, unless mistakes are noticed. So agents need feedback from the real world at every step, such as test results, and the chance to correct themselves.
---
"We need an agent" has become a common start to a project. Often the best answer is a single, well-written request. Sometimes it is a fixed series of steps. And sometimes it really is an agent. The difference comes down to one question.

## Who decides what happens next?

- In a **workflow**, your code sets the path. The model does the work at each station.
- In an **agent**, the model chooses the path. It picks a tool, looks at the result, and decides whether to go on.

A train and a taxi both take you somewhere. The train is cheap and punctual, as long as there are rails to your destination. You take the taxi when there aren't.

:::compare
title: One task, two designs
tabs:
  - label: As a workflow
    text: |
      **Task:** answer a customer's email.

      1. Classify the email.
      2. Load the order that goes with it.
      3. Write a draft using the right template.
      4. Check the draft against the rules.

      Always four steps. Predictable in cost and time, and each step can be tested alone. A strange email that fits no category gets a weak answer.
  - label: As an agent
    text: |
      **Task:** answer a customer's email.

      The model gets tools: search orders, read articles, look up a delivery, write a draft. It decides what it needs.

      A simple email takes two steps, a tricky one twelve. It copes with surprises. Cost and duration vary, and testing is harder.
:::

## Five workflow patterns

Most useful systems are built from these, alone or combined.

:::slides
title: The five patterns
nodes:
  i: doc 0,1.6 Input
  a: llm 3.2,0 Call A
  b: llm 3.2,1.6 Call B
  c: llm 3.2,3.2 Call C
  g: guardrail 6.4,1.6 Check | or merge
  o: note 9.4,1.6 Result
frames:
  - title: Chain
    text: One step after another, with a check between them. First an outline, then a check, then the full text. Use it when a task splits neatly into fixed parts.
    links: ["i ~> b: outline", "b ~> g: check", "g ~> o: write"]
  - title: Route
    text: A first call decides which specialist gets the job. Easy questions go to a small model, refunds to a prompt written for refunds.
    links: ["i ~> b: billing"]
    hot: [b]
  - title: Parallel
    text: Several calls at the same time. Either each one does a part, or all do the same and you compare. Three reviewers find more than one.
    links: ["i ~> a", "i ~> b", "i ~> c", "a -> g", "b -> g", "c -> g", "g ~> o: merge"]
  - title: Orchestrator and workers
    text: One model splits up the job while it runs, hands out the parts, and puts the results together. Use it when you can't know the parts beforehand.
    links: ["i ~> b: plan", "b ~> a: part 1", "b ~> c: part 2", "a -> g", "c -> g", "g ~> o: combine"]
  - title: Write and judge
    text: One call writes and another judges it against clear criteria, until it's good enough. It works if you can put into words what “good” means.
    links: ["i ~> a: write", "a ~> g: draft", "g ~> a: fix this", "g ~> o: accepted"]
:::

:::sort
prompt: Which pattern fits?
buckets: [Chain, Route, Parallel, Orchestrator, Write and judge]
items:
  - {text: "Translate marketing copy until it sounds natural to a strict editor", into: Write and judge, why: "Clear criteria and a gain with each round."}
  - {text: "Check a contract for legal, financial and privacy risks", into: Parallel, why: "Three independent views of the same text."}
  - {text: "Send technical questions and billing questions to different prompts", into: Route, why: "Clear categories that are handled differently."}
  - {text: "Extract data, validate it, then write a report", into: Chain, why: "Fixed steps in a fixed order."}
  - {text: "Change a feature across an unknown number of files", into: Orchestrator, why: "Only a look at the code shows which parts there are."}
:::

## Four questions before you build an agent

An agent costs more, takes longer and is harder to test. It should earn that. Ask:

1. **Is it complex?** If you can draw the steps on a whiteboard, build the workflow.
2. **Is it valuable?** An agent may use a hundred times the tokens of a single call. The result has to be worth it.
3. **Can the model do it?** Try the hardest part by hand first. If Claude can't manage it with your help, it won't manage it alone.
4. **Can mistakes be caught?** Tests, a review, or an undo. Without one of them, keep a person in the loop.

Programming passes all four, which is why agents took hold there first. The path is open, the value is high, the models are good at it, and tests show what's wrong.

:::note
kind: insight
title: Why small errors add up
text: |
  Suppose each step succeeds 95% of the time. Then five steps in a row succeed 77% of the time, and twenty only 36%. An agent gets past that by **noticing** its mistakes. So the most important part of an agent isn't the prompt. It's the feedback it gets after each step.
:::

:::quiz
questions:
  - q: "Every night, a system reads 500 invoices, extracts five fields, and stores them. What do you build?"
    options: ["A team of agents", "A workflow with structured output and checks in code", "One agent with a database tool", "An agent for each invoice"]
    answer: 2
    why: The path is the same each time. Fixed steps are cheaper, easier to test, and won't surprise you at 3 am.
  - q: "Which of these has the best case for an agent?"
    options: ["Turning dates into a standard format", "Tagging photos", "Sending a weekly newsletter", "Finding out why a customer's nightly import fails"]
    answer: 4
    why: Each case takes a different path, depending on what the last look at the logs revealed.
:::

## Mix them

The choice isn't all or nothing. A common and sturdy design has a **fixed frame with an agent inside**:

- Code receives the request, checks permissions, and gathers the obvious facts.
- An agent investigates the open part, with a budget and read-only tools.
- Code checks the result, asks a person if needed, and carries out the action.

That way the model has freedom where it helps, and none where it would hurt.

:::video
youtube_id: D7_ipDqhtwk
title: "How We Build Effective Agents"
channel: AI Engineer
minutes: 15
why: "Fifteen minutes with three ideas: don't build agents for everything, keep them simple, and look at the world through the agent's eyes."
:::

:::think
prompt: |
  Your team has built an agent that plans business trips. It works in 7 out of 10 cases and takes 3 minutes. Where would you look for improvement first?
answer: |
  Read the three failures, step by step. You will often find that most of the work is always the same: get the dates, read the travel policy, search for flights. **Move those into code**, and the agent starts with the facts and has fewer chances to go wrong. It's also faster. Leave to the model what truly needs judgement, such as weighing a cheap flight against a sensible arrival time. And add a check in code at the end: do the dates match, and is it within the budget?
:::
