---
title: Eval gates in CI
level: advanced
minutes: 12
summary: Let every pull request prove that it didn't make the plugin worse, without a big bill or a flaky red cross.
outcomes:
  - Run a plugin's evals in a pipeline and read the exit code
  - Keep the cost and the noise under control
  - Decide what blocks a merge and what only informs
key_points:
  - Validate on every change. Run a small, cheap suite on pull requests and the full one at night.
  - Fix the models, or a new release will look like your mistake.
  - Set a cost limit, and treat a partial run as no result.
  - A gate that fails at random gets ignored. Make it steady first and strict later.
references:
  - {kind: docs, title: "Plugin evals: run evals in CI", url: "https://code.claude.com/docs/en/plugin-evals", source: Claude Code docs, minutes: 10, why: "The exact command, the exit codes and the fields of the result file."}
  - {kind: docs, title: Claude Code GitHub Actions, url: "https://code.claude.com/docs/en/github-actions", source: Claude Code docs, minutes: 15, why: "How to install Claude Code and give it credentials in a workflow."}
  - {kind: article, title: Demystifying evals for AI agents, url: "https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents", source: Anthropic Engineering, minutes: 25, why: "Separates evals that find new abilities from evals that protect old ones. The second kind belongs in CI."}
interview:
  - q: Your eval gate fails about one time in five without any change to the plugin. What do you do?
    level: advanced
    a: First find out which cases flicker and read those runs. Often a vague rubric is the cause, and I make it concrete or replace it with an exact check. If the behaviour itself is unsteady, that is a real finding about the plugin. For the gate I keep only the steady cases and set the threshold below their normal range. The others move to a nightly run that informs and doesn't block. I wouldn't simply repeat until it's green.
  - q: Why do you fix the model version in CI when users will run whatever is current?
    level: advanced
    a: In a pull request I want to know the effect of this change, so everything else has to stay still. A second, scheduled run uses the current default model and answers the other question, whether the plugin still works for users today. If both run on the same cases, I can tell my mistakes from a model change.
---
The suite is only useful if it runs when somebody is in a hurry. Those are the moments when nobody runs it by hand. So it belongs in the pipeline, beside your other tests.

But evals aren't like other tests. They cost money, they take minutes, and they can give two answers to the same question. A careless setup gives you a bill and a red cross that everybody learns to ignore.

## Three speeds

:::compare
title: What runs when?
tabs:
  - label: Every push
    text: |
      `claude plugin validate --strict ./release-kit`

      Seconds, free, always the same answer. It catches broken JSON, wrong paths and forgotten fields. **It always blocks.**
  - label: Pull requests
    text: |
      A **small suite** of the most important cases, tagged `smoke`, mostly with exact graders.

      A few minutes and a small cost. It blocks, once it's steady.
  - label: Every night
    text: |
      The **full suite** with the baseline, on the model that your users have today.

      It informs and doesn't block. A person looks at it in the morning.
:::

## The command

```bash
claude plugin eval ./release-kit \
  --tag smoke \
  --trust-plugin \
  --model claude-sonnet-5-6 \
  --judge-model claude-haiku-5-5 \
  --ablation none \
  --threshold 0.8 \
  --max-cost-usd 5 \
  --no-publish \
  --json results.json
```

Every line has a reason:

- **`--tag smoke`** picks the small set.
- **`--trust-plugin`** answers a question that would otherwise wait for a person. It says "I'd run this code on my own machine", so use it for your own plugins only.
- **`--model`** and **`--judge-model`** are fixed. If they moved, a new model would look like a mistake in your pull request.
- **`--ablation none`** skips the runs without the plugin. That halves the cost, and here you're asking "did we break something?", not "are we useful?".
- **`--max-cost-usd`** is a brake for bad days.
- **`--json`** saves the details, so that you can look at them later.

:::slides
title: What the pipeline does with the answer
nodes:
  p: user 0,1.5 Pull request
  v: guardrail 3.6,1.5 validate
  e: llm 7.2,1.5 eval | smoke cases
  m: blob 11,0 Merge
  h: user 11,3 A person looks
frames:
  - title: The cheap check first
    text: If a file is broken, you know within seconds and haven't spent anything.
    links: ["p ~> v: push"]
  - title: Then the small suite
    text: "Each case runs with the plugin from this branch."
    links: ["v ~> e: valid"]
  - title: "Exit code 0: go on"
    text: Every case reached the threshold.
    links: ["e ~> m: 0"]
  - title: "Exit code 1: stop"
    text: A case fell below it, or something couldn't run. Someone reads the runs, starting with the reasons.
    links: ["e ~> h: 1"]
  - title: "Exit code 2: no result"
    text: The cost limit was reached, or the credentials were refused. It isn't a pass and it isn't a fail. Don't merge on it, and leave it out of your charts.
    links: ["e ~> h: 2"]
:::

:::quiz
questions:
  - q: "The job ends with exit code 2 after `--max-cost-usd` was reached. All the cases that ran had passed. May you merge?"
    options: ["Yes, everything passed", "No, you don't know about the cases that didn't run", "Only on Fridays", "Yes, if the score is above 0.8"]
    answer: 2
    why: "It's a partial result. Perhaps the case that would have failed never started. Raise the limit or make the suite smaller."
  - q: "Yesterday a new model became the default, and today three pull requests fail. The `--model` flag isn't set. What's the problem?"
    options: ["You can't tell the model's effect from the changes' effect", "All three changes are bad", "The threshold is too low", "The judge is broken"]
    answer: 1
    why: "Two things moved at once. Fix the model for pull requests, and test new models in a run of their own."
:::

## Make it steady before you make it strict

A gate that fails at random does harm. After the third false alarm people press "run again" until it's green, and then a real failure passes the same way.

So introduce it in stages:

:::order
prompt: How would you bring in a gate that people will respect?
items:
  - Run the suite every night, without blocking anything
  - Find the cases that change their result without a reason
  - Fix their graders, or leave them out of the smoke set
  - Block pull requests on the steady cases only
  - Add new cases as real bugs are found
why: "Trust comes before strictness. Six cases that everybody believes are worth more than sixty that people click away."
:::

Choose the **threshold** from data as well. If your steady cases normally score between 0.9 and 1.0, then 0.8 catches real drops and forgives one unlucky grader. A threshold of 1.0 with a model as the judge will turn red by chance alone.

:::note
kind: warning
title: Pull requests from strangers
text: "An eval runs the plugin's hooks and servers on your build machine, with your API key within reach. For a public repository, don't start it automatically for outside contributions. Let a maintainer read the change first and start the run by hand."
:::

## What it costs

You can work it out before you start. With the plugin only, the number of sessions is **cases × runs**. With the baseline, double it.

:::bars
title: Sessions for each run of the suite
unit: sessions
caption: "Cases × 3 runs, and twice that when the baseline is included."
items:
  - {label: "Pull request", value: 18, note: "6 smoke cases, plugin only"}
  - {label: "Every night", value: 180, note: "30 cases, with the baseline"}
:::

The table in your terminal shows an estimate in dollars for each case. Multiply the figure for pull requests by the number of pushes in a busy week, and you'll know whether you need a smaller set. Usually the best saving is an exact check in place of a judge, since those cost nothing and flicker less.

## The loop, closed

Look at how the pieces of this course fit together now:

1. Someone reports a bad result.
2. You turn it into a **case**, and it fails, as it should.
3. You change the **skill** until it passes.
4. The **gate** shows that nothing else got worse.
5. You raise the **version** and tag it.
6. The **marketplace** brings it to everyone.

:::cards
title: The course in six sentences
items:
  - {front: "When", back: "Package it when a second person or project needs it."}
  - {front: "Descriptions", back: "They decide whether your work is used at all, and everyone pays for them."}
  - {front: "Hooks", back: "A convenience fails quietly, and a guard fails loudly."}
  - {front: "Trust", back: "A plugin runs as you. Read what starts by itself before you install."}
  - {front: "Versions", back: "No new version, no new files."}
  - {front: "Evals", back: "Measure what the plugin adds, and not only how good the result is."}
:::

:::think
prompt: |
  Your manager asks for one number that shows whether the company's plugins are any good. What would you offer, and with what warning?
answer: |
  The average difference to the baseline is the most honest single number: how much better are results with the plugin than without? But an average hides things. One excellent plugin can cover for three that get in the way, and the number depends on which cases were written. So offer it for each plugin, with the number of cases, and next to it how many people use the plugin and what it costs in every session. A plugin with a small difference, few users and a high cost is one to retire. And warn against turning the score into a target. As soon as people are measured by it, the cases tend to get easier.
:::
