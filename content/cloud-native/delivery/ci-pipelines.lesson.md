---
title: From commit to image
level: advanced
minutes: 12
summary: A pipeline is a promise that everything on main could go live. It only keeps that promise if it's fast, honest, and builds each thing exactly once.
outcomes:
  - Build a pipeline whose steps are in a sensible order
  - Say which measures make a slow pipeline fast
  - Explain why the same artefact goes through all the environments
key_points:
  - Continuous integration means merging into main every day, and not owning a CI server.
  - Quick checks first. Whatever finds most, soonest, belongs at the front.
  - Build once, deploy many times. Never build again for production.
  - A flaky test is worse than none, since it teaches people to ignore red.
references:
  - {kind: article, title: Continuous Integration, url: "https://martinfowler.com/articles/continuousIntegration.html", source: Martin Fowler, minutes: 63, why: "The classic, thoroughly revised in 2024. Read the section on the ten-minute build."}
  - {kind: docs, title: Understanding GitHub Actions, url: "https://docs.github.com/en/actions/get-started/understand-github-actions", source: GitHub Docs, minutes: 22, why: "Workflow, job, step and runner in one place."}
  - {kind: article, title: DORA's software delivery performance metrics, url: "https://dora.dev/guides/dora-metrics/", source: DORA, minutes: 6, why: "How to measure whether delivery is getting better."}
  - {kind: video, title: Continuous Integration vs Feature Branch Workflow, url: "https://www.youtube.com/watch?v=v4Ijkq6Myfc", source: Modern Software Engineering, minutes: 18, why: "Dave Farley makes the case against long branches. Good to argue with."}
interview:
  - q: Your pipeline takes 40 minutes. How do you get it below ten?
    level: advanced
    a: I measure first, step by step. The usual suspects are missing caches for dependencies and image layers, tests that run one after another, and slow end-to-end tests that check what a unit test could. I run independent jobs in parallel, split up the test suite, only build what's affected, and move the rare and slow part to after the merge.
  - q: What's the difference between continuous delivery and continuous deployment?
    level: beginner
    a: With delivery, every state of main can go live at the press of a button. With deployment, it goes live by itself when the checks are green. The technical effort is nearly the same. The difference is whether a person decides on the time.
---
In a restaurant kitchen, nobody waits until the end of the evening to taste whether the soup's too salty. They taste all the time. If something's wrong, it's one pot and not forty plates.

That's **continuous integration**: put the pieces together often, and taste straight away.

## What it is, and what it isn't

It isn't the server with the green ticks. It's the habit that everybody brings their work into `main` **at least once a day**, and that `main` always works. The pipeline is the tongue.

If a branch lives for three weeks, it's been separate for three weeks, however green its ticks are. The bill comes with the merge.

:::sort
prompt: Does it help, or hinder?
buckets: [Helps, Hinders]
items:
  - {text: "Small pull requests, merged on the same day", into: Helps, why: "Little to read, little that can collide."}
  - {text: "Unfinished features behind a switch in main", into: Helps, why: "Integrated, but not yet visible."}
  - {text: "\"Just click again, it's sometimes red\"", into: Hinders, why: "The next real error will be clicked away too."}
  - {text: "A release branch that three teams collect into for a month", into: Hinders, why: "All the risk on one evening."}
:::

## The order

:::slides
title: A pipeline
nodes:
  g: doc 0,1.6 Commit
  l: worker 3,0 Lint, types | 30 s
  t: worker 3,3.2 Unit tests | 2 min
  b: blob 6.4,1.6 Build image | 1 min
  i: worker 9.6,1.6 Tests with DB | 3 min
  r: db 12.8,1.6 Registry
frames:
  - title: Quick ones first, side by side
    text: "Whatever's independent runs at the same time. A forgotten bracket is reported after 30 seconds and not after ten minutes."
    links: ["g ~> l", "g ~> t"]
  - title: Build once
    text: "If they're green, the image is built, with the commit as its name. From now on it's this image that's checked, and not the source code."
    links: ["l -> b", "t -> b"]
    hot: [b]
  - title: Test the real thing
    text: "The image runs against a real database. The same image that goes live later on."
    links: ["b ~> i"]
  - title: Put it away
    text: "Green: into the registry with it. The same image now goes to test, to staging and to production. Only the configuration changes."
    links: ["i ~> r"]
    hot: [r]
:::

**Build once** sounds trivial, and is broken all the time. If you build again for production, you get different libraries, a different base, a different result. Then you've tested one thing, and delivered another.

## A workflow

```yaml
name: ci
on:
  pull_request:
  push: { branches: [main] }
permissions:
  contents: read                    # nothing more
concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: true          # a new push replaces the old run
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@<full commit SHA>
      - uses: actions/setup-node@<full commit SHA>
        with: { node-version: 24, cache: npm }
      - run: npm ci
      - run: npm run lint && npm test
```

Three lines that are often missing: `permissions` (otherwise the token may be able to do more than needed), `timeout-minutes` (the default is six hours), and `concurrency`. Why it says a commit SHA and not `@v5` is told in the lesson on the supply chain.

## Ten minutes

If it takes longer, people start something else, push several times at once, and stop looking. Where does the time go?

:::bars
title: "A pipeline before and after"
unit: " min"
caption: "An example with typical numbers. The largest gain usually comes from caches and from running things side by side, not from a bigger computer."
items:
  - {label: Everything in a row, value: 38}
  - {label: With caches, value: 24}
  - {label: Tests split over 4, value: 12}
  - {label: Slow browser tests after the merge, value: 8}
:::

:::note
kind: warning
title: Tests that are sometimes red
text: |
  A **flaky** test costs more than the few minutes for repeating it. It teaches everyone that red doesn't mean anything. Take it out of the required ones the same day, write down who repairs it and by when, and bring it back afterwards. Common causes: fixed waiting times, tests that share data, and time zones.
:::

## After the image

:::compare
tabs:
  - label: Rolling
    text: |
      Replace a few at a time. The default in Kubernetes. Simple. If something's wrong, everyone gets it bit by bit.
  - label: Blue-green
    text: |
      Two complete environments. Switch over all at once, and back just as quickly. Needs double the resources for a while.
  - label: Canary
    text: |
      One percent of users first. Compare the error rate and latency with the old version. Then five, twenty, everyone. The safest, if you have enough traffic for the comparison to say anything.
  - label: Feature flag
    text: |
      The code is live but switched off. Delivering and releasing become two separate decisions. Remember to clean up old switches.
:::

## How good are you?

DORA has been researching delivery for over ten years, and measures it by a handful of figures, among them: how long does it take from commit to production, how often do you deliver, how many of the changes cause trouble, and how quickly is that repaired? The remarkable finding: **fast and stable go together.** Teams that deliver often have smaller changes, and small changes are easier to understand and to undo.

:::quiz
questions:
  - q: "Why do you build the image only once, and then send it through every environment?"
    options: ["To save storage", "Because registries only accept one version", "So that exactly what's been tested goes live", "Because building is only possible on main"]
    answer: 3
    why: A second build can give a different result, even from the same commit.
  - q: "A test fails in about one run out of twenty. What do you do?"
    options: ["Have it repeated automatically three times, and forget it", "Take it out of the required ones today, and repair it with a deadline", "Delete it", "Ignore it, 95 percent is good"]
    answer: 2
    why: It mustn't undermine trust in all the others. But behind the flakiness there's sometimes a real race in the code.
:::

:::video
youtube_id: v4Ijkq6Myfc
title: Continuous Integration vs Feature Branch Workflow
channel: Modern Software Engineering
minutes: 18
why: "A clear opinion. You don't have to share it, but you should have an answer to it."
:::

:::think
prompt: |
  A pull request is green, and so is a second one. Both are merged, and `main` is red. How can that happen, and what helps?
answer: |
  Each was tested against the old `main`, not against the other one. One renames a function, and the other calls it under its old name in a new place. Git sees no conflict, since they're different files. A **merge queue** helps: it puts the changes one behind the other, tests each one together with those before it, and merges only what's green in that combination. With few merges a day, "the branch must be up to date" is enough. And as always: the smaller and shorter the branches, the rarer it gets.
:::
