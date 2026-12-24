---
title: Regression gates and running in production
level: advanced
minutes: 13
summary: Let evals decide what ships, deal with results that vary, and keep watching once real people use it.
outcomes:
  - Set up a gate that catches real steps backwards and ignores noise
  - Release a new prompt or model step by step
  - Turn production problems into permanent tests
key_points:
  - A prompt change is a code change. It gets a version, a review and a test.
  - Keep two sets. One should pass nearly always, and the other should be hard.
  - Results vary, so compare several runs and set the limits before you look.
  - Every incident in production becomes a task, so that it never comes back unnoticed.
references:
  - {kind: article, title: Demystifying evals for AI agents, url: "https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents", source: Anthropic Engineering, minutes: 25, why: "The sections on capability and regression sets, and how evals fit with other methods."}
  - {kind: article, title: Building effective agents, url: "https://www.anthropic.com/engineering/building-effective-agents", source: Anthropic Engineering, minutes: 20, why: "A reminder to add complexity only if it measurably helps."}
  - {kind: docs, title: Define success and build evaluations, url: "https://platform.claude.com/docs/en/test-and-evaluate/develop-tests", source: Claude docs, why: "How to set targets you can measure."}
interview:
  - q: A new prompt scores 86 percent and the old one 84 percent on 50 tasks. Do you ship it?
    level: advanced
    a: Not because of that number. Two points on 50 tasks are one single task, which is within normal variation. I would run each several times, compare task by task, and read the ones that flipped. If nothing important got worse and it is simpler or cheaper, I might still ship it, but I wouldn't call it an improvement.
  - q: How do you roll out a new model for an agent that customers rely on?
    level: advanced
    a: First the regression set, then the hard set, with cost and time next to quality. I adjust the prompt, since old instructions can hold a new model back. Then shadow runs without effect, a small share of the traffic with limits that trigger an automatic return, and then more. The old version stays ready until the new one has proved itself.
---
You have tasks and graders you trust. Now they have to do some work: stop bad changes before users see them, without holding up good ones. That's harder than with normal tests, because the same input doesn't always give the same result.

## Two sets with two jobs

:::compare
tabs:
  - label: Regression set
    text: |
      **Question:** does everything that worked still work?

      **Expected:** close to 100%. Each failure deserves a look.

      **When:** on every change. It's a gate.
  - label: Capability set
    text: |
      **Question:** what can't we do yet?

      **Expected:** low at the start, perhaps 30%. If everything passes, the set is too easy.

      **When:** while you're improving things. It's a compass, not a gate.
:::

Tasks move from one to the other. Once a hard task passes reliably, it goes into the regression set and stays there as a guard.

## A gate for results that vary

An agent that solves a task in 90% of attempts will fail now and then, even if nothing changed. If your gate blocks on each failure, the team will ignore it after a week. If it's too tolerant, it lets problems through.

:::slides
title: The path of a prompt change
nodes:
  pr: doc 0,1.4 Change | prompt, tool, model
  fast: guardrail 2.9,1.4 Fast checks | code only, 2 min
  ev: server 5.8,1.4 Regression set | 3 trials each
  sh: stream 8.7,1.4 Shadow run | no effect
  live: crowd 11.6,1.4 Users | 5%, 25%, 100%
frames:
  - title: The change is a pull request
    text: The prompt is in the repository, with a version. Everyone can see what changed, and it can be undone.
    hot: [pr]
  - title: First what's cheap
    text: Do the tools load? Does the format fit? A few smoke tests. Most mistakes show up here, for next to no money.
    links: ["pr ~> fast"]
  - title: Then the regression set
    text: Each task several times, for the old and the new version. The two are compared task by task.
    links: ["fast ~> ev"]
  - title: Then real traffic, without consequences
    text: The new version sees copies of real requests, but its actions aren't carried out. This shows cases your tasks don't cover.
    links: ["ev ~> sh"]
  - title: Finally real users, a few at first
    text: Five percent, with clear limits. If errors or complaints go up, it switches back by itself.
    links: ["sh ~> live"]
:::

Three rules keep a gate honest:

1. **Set the limits first.** "No critical task may get worse, and the average may drop by at most two points." If you decide after looking, you'll find a reason to ship.
2. **Compare in pairs.** The same tasks with the old and new version. Look at the ones that **flipped**. An average can hide that five got better and five got worse.
3. **Treat critical tasks separately.** "Never shares another customer's data" isn't part of an average. It has to pass every time.

:::quiz
questions:
  - q: "On 50 tasks, the new version scores 86% and the old one 84%. What does that tell you?"
    options: ["The new one is better", "Very little, since the difference is a single task", "The old one is better", "The tasks are wrong"]
    answer: 2
    why: One task more or less is normal variation. Run several trials and read the tasks that flipped.
  - q: "The average rose from 80% to 88%, but the task “doesn't reveal other customers' data” now fails in 1 of 10 trials. What do you do?"
    options: ["Ship it, since the average is better", "Remove the task", "Run it again until it passes", "Stop, because this task has to pass every time"]
    answer: 4
    why: Some failures can't be offset by better results elsewhere. That's why they get a rule of their own.
:::

:::note
kind: definition
title: "At least once, or every time?"
text: |
  Suppose an agent succeeds in 75% of trials. The chance that **at least one** of three attempts works is about 98%. The chance that **all three** work is only 42%. If a person picks the best result, the first number counts. If a customer relies on it every day, it's the second. Decide which one describes your product.
:::

## What the numbers must include

Quality alone doesn't decide. Put these side by side for each version:

- **Quality**, from both sets
- **Cost per solved task**, and not per request
- **Time**, for the typical case and for the slowest 5%
- **Steps and tool errors**, which often rise before quality falls

If a new version is as good as the old one at half the price, that's a success, even though no eval score went up.

## After the release

Even a good eval set covers only what you thought of. In production you need other eyes as well.

:::sort
prompt: Where does each problem show up first?
buckets: [Evals before release, Monitoring, Reading transcripts]
items:
  - {text: "A known bug comes back after a prompt change", into: Evals before release, why: "That's exactly what the regression set is for."}
  - {text: "Requests suddenly take twice as long on Friday evening", into: Monitoring, why: "It depends on real load, and you see it in the figures."}
  - {text: "Customers use the assistant for something you never thought of", into: Reading transcripts, why: "No metric looks for what nobody expected."}
  - {text: "A new version costs three times as much per solved task", into: Evals before release, why: "If cost is part of the comparison, you notice before you ship."}
:::

And every incident goes back into the set:

:::order
prompt: A customer reports a wrong answer. Put the steps in order.
items:
  - Find the transcript and understand the cause
  - Write a task that fails in the same way
  - Fix the prompt, the tool or the code
  - Check that the new task passes and the regression set still does
  - Leave the task in the regression set for good
why: Write the test before the fix, as with any other bug. That proves you've found the cause, and the set grows with real cases.
:::

## Changing the model

New models arrive every few months. For a team without evals, that means weeks of trying things out. With evals, it's an afternoon:

1. Run both sets with the new model and the **unchanged** prompt.
2. Read the tasks that flipped. Look for instructions that only made sense for the old model, and try leaving them out.
3. Test two or three effort levels. A new model on `medium` often does as well as the old one on `high`.
4. Compare the cost per solved task, and then release step by step.

:::cards
title: The course in six sentences
items:
  - {front: Context, back: "The model knows only what's in front of it. Choose that with care."}
  - {front: Verification, back: "Give it a check that it can run by itself."}
  - {front: Guidance or guarantee, back: "Text guides the model. Code and rights guarantee."}
  - {front: Simplicity, back: "One call before a workflow, and a workflow before an agent."}
  - {front: Safety, back: "Assume it will be fooled one day, and limit what happens then."}
  - {front: Measurement, back: "Read transcripts, build tasks from them, and let the results decide."}
:::

:::think
prompt: |
  You can only do one thing next week to make your AI feature more reliable. What gives you the most?
answer: |
  For most teams: **read 50 real transcripts** and write down what went wrong. It takes a morning, needs no tools, and nearly always shows that two or three causes explain most of the trouble. That tells you what to fix, gives you your first tasks, and ends many debates about which model or framework to use. If you've already done that, the next step is to turn those findings into twenty tasks that run on every change.
:::

That's the end of the course. If you build plugins to share what you've learned, go on to the [plugins course](/learn/plugins). If you want to design whole systems around models, continue with [AI system design](/learn/ai-system-design).
