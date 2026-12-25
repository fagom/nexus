---
title: What it all costs
level: advanced
minutes: 11
summary: The cloud bill is a report on your architecture. Reading it usually brings more than haggling over it, and the greatest savings lie in what nobody uses.
outcomes:
  - Find the largest items on a bill and assign them to someone
  - Name the usual ways of saving in a sensible order
  - Work out cost per order instead of cost in total
key_points:
  - Switch off first, then make smaller, and only then commit yourself with discounts.
  - Without tags nobody's responsible, and then nobody saves.
  - Traffic, forgotten disks and logs are the hidden items.
  - The right figure is the cost per customer or per order.
references:
  - {kind: docs, title: Cost optimization pillar, url: "https://docs.aws.amazon.com/wellarchitected/latest/framework/cost-optimization.html", source: AWS Well-Architected, minutes: 3, why: "The principles as questions you can go through with your team."}
  - {kind: docs, title: Resource management for pods and containers, url: "https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/", source: Kubernetes docs, minutes: 37, why: "In a cluster, the requests decide on the bill."}
  - {kind: video, title: A Look at Intuit's Cloud Cost Optimization and FinOps Best Practices, url: "https://www.youtube.com/watch?v=Oyd65CVm16w", source: FinOps Foundation, minutes: 57, why: "How a large company organises it, and not only the technical side."}
  - {kind: docs, title: Amazon VPC pricing, url: "https://aws.amazon.com/vpc/pricing/", source: AWS, why: "The price list behind many a surprising item."}
interview:
  - q: The cloud bill has gone up by 40 percent this month. How do you proceed?
    level: advanced
    a: I split it by service, account and day, to see when it began, and whether it was a jump or a slope. A jump usually fits a deployment or a forgotten experiment, and a slope fits growth or missing clean-up. Then I compare it with the use. If orders have grown by 40 percent too, it's simply success. If not, I look at the item with the largest difference.
  - q: When do you buy reserved capacity?
    level: advanced
    a: After tidying up, not before. Otherwise I commit myself for a year to what I'd have switched off next month. I look at the lowest steady use over the past few months, commit to around 70 to 80 percent of it, and pay for the rest as needed or with spot instances.
---
In a shared flat, the electricity bill comes once a year. Everyone's horrified. Someone suggests changing the provider. Nobody asks why the heating is on in the empty room.

With the cloud bill it's usually the same. The empty room is worth more than the better tariff.

## Reading the bill

:::slides
title: From the total to the culprit
frames:
  - title: The total says nothing
    text: "18,400 dollars in November. Is that a lot? Nobody can say."
    viz:
      - type: table
        cols: [item, "$ / month"]
        cells: [[Everything, 18400]]
        tones: {"0,1": amber}
  - title: By service
    text: "Computing leads, as expected. But traffic and logs together cost nearly as much as the database."
    viz:
      - type: table
        cols: [item, "$ / month"]
        cells: [[Computing, 8200], [Database, 4100], [Traffic, 2300], [Storage, 2000], [Logs, 1800]]
        tones: {"2,1": amber, "4,1": amber}
  - title: By environment
    text: "The test environment costs nearly half as much as production, and runs at night and at the weekend. Nobody's using it then."
    viz:
      - type: table
        cols: [environment, "$ / month"]
        cells: [[production, 11900], [test, 5400], ["(no tag)", 1100]]
        tones: {"1,1": bad, "2,1": bad}
  - title: Per order
    text: "Now it says something. The bill has gone up, but each order's become cheaper. That's healthy growth."
    viz:
      - type: table
        cols: [month, "$ / month", orders, "$ / order"]
        cells: [[August, 14200, 310000, 0.046], [November, 18400, 460000, 0.04]]
        tones: {"1,3": found}
:::

Two things make this possible. **Tags** on every resource (`team`, `environment`, `service`), best enforced through your infrastructure code. And a **figure per unit**: per order, per customer, per million requests. Only with that can you distinguish waste from success.

## Saving in the right order

:::order
prompt: What first?
items:
  - "Switch off what nobody uses"
  - "Let things sleep when nobody's there: test at night and at the weekend"
  - "Make too-large things smaller, by measured values"
  - "Avoid expensive journeys, and tidy up storage"
  - "Commit to what's left, for a discount"
  - "Change the architecture"
why: "If you begin with the discount, you commit yourself to waste for a year. The last step often brings the most, but it costs the most time as well."
:::

:::bars
title: "Hours in which the test environment is needed"
unit: " h/week"
caption: "10 hours on 5 days. The remaining 118 hours are 70 percent of the week. A small timetable saves more than most negotiations."
items:
  - {label: It's running, value: 168}
  - {label: It's being used, value: 50}
:::

## Where money hides

:::cards
title: The usual finds
items:
  - {front: "Disks without a computer", back: "The server was deleted, and its disk stayed. Snapshots from 2022 as well."}
  - {front: "The NAT gateway", back: "0.045 $ per gigabyte on AWS. Large images and S3 traffic belong on an endpoint instead."}
  - {front: "Chatting between zones", back: "0.01 $ per gigabyte in each direction. Two talkative services in different zones add up."}
  - {front: "Logs", back: "Paid for when written, and again when kept. A forgotten `DEBUG` in production can be the largest item of the month."}
  - {front: "Oversized requests", back: "In Kubernetes you pay for nodes, and the requests order those."}
  - {front: "Unfinished uploads and old versions", back: "Object storage keeps them for ever, unless a lifecycle rule tidies up."}
:::

## Three price models

:::compare
tabs:
  - label: On demand
    text: |
      The list price. No commitment. For what varies, and for new things that you don't know yet.
  - label: Committed
    text: |
      One or three years, for a clear discount, often a third to two thirds. For the **steady base** that's always running. Commit to a little less than you're sure of.
  - label: Spot
    text: |
      Unused capacity, often far below the list price. Can be taken away at short notice, on AWS with a two-minute warning. For everything that can be interrupted: calculations, tests, workers with a queue. And after the lesson on shutting down, your services can too.
:::

:::sort
prompt: Which model fits?
buckets: [Committed, On demand, Spot]
items:
  - {text: "The production database, for three years the same size", into: Committed, why: "Nothing's more certain."}
  - {text: "Nightly calculations that can start again", into: Spot, why: "An interruption costs a few minutes."}
  - {text: "A product launch that nobody can estimate", into: On demand, why: "Flexible first, then measure, then commit."}
  - {text: "The runners for the pipeline", into: Spot, why: "If one's taken away, the job is repeated."}
:::

## Not at any price

:::note
kind: insight
title: Your time costs something too
text: |
  Two weeks of a developer's work to save 80 dollars a month don't pay for themselves in ten years. Write next to every idea what it saves **per year** and what it costs in days. The list then nearly sorts itself.
:::

And be careful with the savings that aren't: a single zone instead of three, no backups, no logs. That isn't thrift. That's an insurance policy you've cancelled without telling anyone.

The best saving is the one that also makes things simpler. A service that no longer exists costs nothing, never fails and needs no updates.

**Set up an alarm**, today: a budget with a warning at 50, 80 and 100 percent, and the detection of unusual spending, which most providers offer. A stolen key that's used for mining cryptocurrency shows up there first.

:::quiz
questions:
  - q: "You want to save. Why is a three-year commitment the wrong first step?"
    options: ["Discounts are too small", "You'd commit yourself to things you might still switch off or make smaller", "It's only available for databases", "Prices always fall"]
    answer: 2
    why: First tidy up, then make smaller, then commit to what's left.
  - q: "The bill rises by 30 percent, and orders by 50. What's that?"
    options: ["A good sign, as each order has become cheaper", "An alarm", "A fault in the tags", "Proof of waste"]
    answer: 1
    why: 1.3 divided by 1.5 is 0.87. Each order costs 13 percent less.
  - q: "Which job suits spot instances least?"
    options: ["Converting videos from a queue", "Running tests", "Training a model with regular checkpoints", "A database without a replica"]
    answer: 4
    why: It can disappear with two minutes' notice. The others can go on or start again.
:::

:::think
prompt: |
  Management asks: "Can you halve the cloud costs by the summer?" What do you answer?
answer: |
  Neither yes nor no, but: "In two weeks I'll tell you what's possible, and what each part would cost us." Then, a list in three groups. **Without side effects:** switch off, let things sleep, make smaller, tidy up. That's often 20 to 30 percent when nobody's ever looked. **With work:** commitments, spot, changing traffic routes, with days and savings for each. **With a price:** fewer zones, shorter retention, slower answers. The third group isn't your decision, but it's your job to write down honestly what's given up. So it becomes a choice, and not a surprise in August.
:::
