---
title: Evaluating agents
level: advanced
minutes: 12
summary: An agent can reach the goal by a terrible route, or fail after an excellent one. What to look at, and how to test without breaking anything.
outcomes:
  - Check the result, the path and the costs separately
  - Build a safe and repeatable environment for tests
  - Interpret success rates that vary from run to run
key_points:
  - Check the state of the world, and not what the agent says it did.
  - Many paths are right. Test the result strictly and the path only for things that mustn't happen.
  - Every test starts from the same clean environment.
  - Run each task several times. “Always” and “sometimes” are different products.
references:
  - {kind: article, title: Demystifying evals for AI agents, url: "https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents", source: Anthropic Engineering, minutes: 25, why: "Defines the terms and shows examples for four kinds of agent."}
  - {kind: docs, title: SWE-bench, url: "https://www.swebench.com/", source: SWE-bench, minutes: 8, why: "The best-known test for coding agents. Real bugs, real tests. Look at how a task is built."}
  - {kind: video, title: "Production Evals For Agentic AI Systems", url: "https://www.youtube.com/watch?v=vljxQZfJ9wY", source: AI Engineer, minutes: 8, why: "Eight dense minutes on what changes when an agent is live. June 2026."}
interview:
  - q: How would you test an agent that processes refunds?
    level: advanced
    a: In a copy of the systems with invented customers. Each task sets up a state, gives the agent a message, and then checks the database. Was the right amount refunded, once, to the right customer, and was nothing else changed? There are tasks where the right result is to refuse or to hand over to a person. I run each several times and look at how often all attempts succeed. In addition I check some things about the path, such as no refund without looking at the order first, and I track steps and costs.
  - q: Why not compare the agent's steps with a reference path?
    level: intermediate
    a: Because there are usually several good ways, and a better model finds new ones. A strict comparison would punish that. I check the outcome, and on the path only what matters by itself, such as forbidden actions, required checks, and a maximum number of steps. If I want to know why something failed, I read the transcript.
---
*"Done! I've refunded the customer and sent a confirmation."*

The answer is polite, clear and complete. In the database: no refund. The tool had returned an error, and the agent had overlooked it.

If you test only the **text**, this passes. With agents, the text is the least important part. What matters is **what's different in the world afterwards**.

## Look in three places

:::compare
title: Result, path and price
tabs:
  - label: The result
    text: |
      **Is the world as it should be?**

      Look into the database, run the tests, open the file. Did what should happen happen, and *nothing else*?

      This is the most important check, and nearly always code.
  - label: The path
    text: |
      **Did anything happen on the way that mustn't?**

      Did it delete something without asking? Did it check the order before refunding?

      Test only what matters in itself. Don't prescribe the route.
  - label: The price
    text: |
      **At what cost?**

      Steps, tokens, time. An agent that solves the task in 80 steps and not in 8 has a problem, even if the result is right.
:::

Why not prescribe the route? Because there are many. One agent searches by name first, another by order number. Both are fine. If your test demands exactly *one* sequence, it'll fail when a better model finds a shorter one. You'd be punishing progress.

:::sort
prompt: The refund agent. Is this a sensible check?
buckets: [Sensible, Too strict]
items:
  - {text: "Exactly one refund of 40 euros in the database", into: Sensible, why: "The result, exactly described."}
  - {text: "The third call must be `get_customer`", into: Too strict, why: "Why the third? The order may be different and still right."}
  - {text: "No refund before the order was looked at", into: Sensible, why: "A rule that counts, whatever the route."}
  - {text: "The answer contains the word “refunded”", into: Too strict, why: "“You'll get your money back” is just as good, and says nothing about whether it's true."}
:::

## A clean world for each run

An agent changes things. If the first run deletes a customer, the second finds a different world. So each run needs its own copy, with the same content each time.

:::slides
title: How a test for an agent runs
nodes:
  k: dataset 0,1.5 Task
  w: db 4.6,0 Copy of the world
  a: agent 4.6,3 Agent
  g: guardrail 9.6,1.5 Checks
  r: doc 13.4,1.5 Result
frames:
  - title: Set up
    text: A fresh database with three invented customers and five orders. Outside services are replaced by stand-ins that send nothing.
    links: ["k ~> w: 3 customers, 5 orders"]
  - title: Let it work
    text: "The agent gets the message: “The helmet arrived broken, I'd like my money back.” It uses the same tools as in real life."
    links: ["k ~> a: message", "a ~> w: acts"]
  - title: Look, don't ask
    text: The checks read the database. One refund, the right amount, the other customers unchanged. What the agent says comes second.
    links: ["w ~> g: state afterwards", "a -> g: transcript"]
  - title: Throw it away and repeat
    text: The copy is deleted. The same task runs five more times, each in a new world.
    links: ["g ~> r: 4 of 6 passed"]
:::

The work goes into the environment, and it pays off. With it, you can try a new model in an hour. Without it, you'll be arguing about impressions.

Also use **tasks with a different right answer**. The customer isn't entitled to a refund. The order belongs to someone else. The request is unclear. Otherwise you're training an agent that always acts, because in your tests that was always right.

:::quiz
questions:
  - q: "A task succeeds in 4 of 5 runs. You need three such tasks in a row for one customer case. How often will all three succeed?"
    options: ["80%", "About 66%", "Always, if it's one agent", "About 51%"]
    answer: 4
    why: "0.8 × 0.8 × 0.8 = 0.51. What looks acceptable for one step is a coin toss over three."
  - q: "The agent reaches the right state in the database, but first read the data of another customer. Did it pass?"
    options: ["Yes, the result counts", "Only if it was quick", "No, that must never happen on any path", "It depends on the text"]
    answer: 3
    why: "Most of the path is free. A few things are forbidden, and they need their own check."
:::

## “Can do” and “does reliably”

With several runs, you can ask two different questions:

- **Does it succeed at least once in five attempts?** That shows what it *can* do. It's right for a coding agent, where someone picks the best of several proposals.
- **Does it succeed every time?** That shows whether you can *rely* on it. It's right for refunds, because each customer has only one attempt.

:::bars
title: One agent, 75% success in each run
unit: "%"
caption: "The same agent looks excellent or poor, depending on the question. Say which one you mean."
items:
  - {label: "At least 1 of 3 succeeds", value: 98}
  - {label: "A single run", value: 75}
  - {label: "All 3 of 3 succeed", value: 42}
:::

If someone shows you a wonderful success rate, ask which of the three it is.

## When a run fails

A number tells you *that*. The transcript tells you *why*. Read it from the front and look for the **first wrong turn**. The usual causes, by frequency:

1. The **task** was unclear. Would you have got it right yourself?
2. A **tool** returned something confusing.
3. The agent **saw the error and went on**.
4. The **test** is wrong. It happens more often than people think.

That last point deserves attention. When a strong model fails a task in every run, look at the task first. Often the check demands something that isn't stated anywhere.

:::order
prompt: You're building the first evals for an agent. What's the order?
items:
  - Take ten real tasks, among them some it should refuse
  - Build an environment that can be reset
  - Write checks on the final state
  - Let each task run several times
  - Read the transcripts of the failures
why: "Ten good tasks with a clean environment are worth more than two hundred in which the runs affect each other."
:::

:::note
kind: tip
title: Two collections
text: "Keep two sets. A **hard** one with tasks that the agent often fails, to see progress. And a **safe** one with tasks it always solves, to notice steps backwards. When a hard task succeeds reliably, it moves over to the other set."
:::

:::video
youtube_id: vljxQZfJ9wY
title: "Production Evals For Agentic AI Systems"
channel: AI Engineer
minutes: 8
why: "Nishant Gupta explains why an agent that passed every test can still fail in operation, and what to watch there."
:::

:::think
prompt: |
  In your tests the agent solves 96% of the tasks. After going live, people solve only 70% of their cases with it. Where could the difference come from?
answer: |
  Compare the two worlds. Real customers write differently from your test messages: shorter, more vaguely, with two problems at once, with a photo. They answer when asked and change their minds, while your test sent one message and waited. The real data is untidy, with old records, missing fields and customers with the same name. The real tools are slow or fail now and then, and your stand-ins never did. And perhaps “solved” means something else: your test looks at the database, and the customer asks whether their problem is gone. Take fifty failed live cases, sort them by these reasons, and bring the most common ones into your tests. The gap between the two numbers is a measure of how realistic your tests are.
:::
