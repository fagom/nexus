---
title: A scheduler for millions of jobs
level: staff
minutes: 15
summary: '"Remind me tomorrow at 9." Times ten million. Punctually, exactly once if possible, and even if the machine that was meant to do it is no longer there.'
outcomes:
  - Make sure that a job isn't started twice
  - Find due jobs quickly among millions
  - Decide what happens to missed ones
key_points:
  - A run is the pair of job and planned time. It exists once, and the database guarantees it.
  - The truth is in the database. The next few minutes are in memory.
  - A worker borrows a job and has to give signs of life. If it dies, somebody else gets it.
  - At midnight and on the hour, everybody comes at once. Spread them out.
references:
  - {kind: article, title: Distributed periodic scheduling with cron, url: "https://sre.google/sre-book/distributed-periodic-scheduling/", source: Google SRE Book, minutes: 25, why: "How Google makes something as simple as cron reliable. The part on \"skip or run twice\" is essential."}
  - {kind: article, title: How we designed Dropbox ATF, url: "https://dropbox.tech/infrastructure/asynchronous-task-scheduling-at-dropbox", source: Dropbox, minutes: 18, why: "A complete design with all the states and guarantees, from a real company."}
  - {kind: docs, title: "What is Temporal?", url: "https://docs.temporal.io/temporal", source: Temporal, minutes: 10, why: "If jobs become processes with many steps, this kind of tool is what comes next."}
interview:
  - q: A worker charges a card and dies before reporting it. What now?
    level: staff
    a: Its lease expires, and another gets the same run. It'll therefore call the payment provider a second time. That does no harm if the idempotency key is derived from the run, that is, job plus planned time, and not newly rolled. The provider recognises it and returns the first result. The scheduler itself can only promise "at least once". "Exactly once" only comes about together with the work that's carried out.
  - q: The scheduler was down for an hour. Do you run everything that was missed?
    level: staff
    a: That depends on the job, so each has a setting for it. A reminder is caught up on, if it's still useful. A job that synchronises something every five minutes needs only one run and not twelve, because the last one covers the others. A report at 9 is still wanted at 10. Whatever is made up for goes through a limited queue, so that the backlog doesn't crush the services behind it.
---
Everybody knows an alarm clock. You set it, and it rings.

Now set ten million alarm clocks for other people. On a hundred machines, some of which will die tonight. Nobody may be forgotten. Nobody may be woken twice. And at 9 o'clock, **two million** ring at the same time.

## What's a run?

It begins with a distinction that sounds trivial.

- The **job** is the instruction: "send Mia the weekly report on Mondays at 9".
- The **run** is a single execution of it: "Mia's report, *Monday the 6th at 9*".

A run has a unique name: **job + planned time**. In the database there's a uniqueness rule on it. If two schedulers try to create the same run, one of them fails. So the most important guarantee is one line in the table definition.

:::slides
title: From the alarm clock to the work
nodes:
  d: db 0,1.5 Jobs and runs
  s: service 4.6,1.5 Scheduler
  q: queue 8.8,1.5 Due
  a: worker 12.8,0 Worker A
  b: worker 12.8,3 Worker B
frames:
  - title: "What's due?"
    text: The scheduler keeps asking for the runs of the next few minutes and loads them into memory.
    links: ["s ~> d: until 9:05?", "d ~> s"]
  - title: "Ring"
    text: At 9:00:00, it puts them into the queue. The table notes "handed over".
    links: ["s ~> q", "s -> d: handed over"]
  - title: "Borrow"
    text: Worker A takes a run **on loan**, for 60 seconds. As long as it's working, it extends that again and again.
    links: ["q ~> a", "a ~> d: still on it"]
  - title: "A dies"
    text: No more signs of life. After 60 seconds, the loan expires, and B gets the same run. That's why the work itself must be able to bear a repetition.
    links: ["a ..> d", "q ~> b", "b -> d: done"]
    hot: [a]
:::

:::quiz
questions:
  - q: "Can the scheduler guarantee that a job is executed exactly once?"
    options: ["No. It can only make sure that a run exists once. If a worker dies in the middle, nobody knows how far it got", "Yes, with the uniqueness rule", "Yes, with two schedulers", "Only for small jobs"]
    answer: 1
    why: "\"At least once\" by the scheduler, plus an idempotency key in the work, gives \"exactly once in effect\"."
:::

## Finding the right ones among 100 million

Most jobs are far in the future. You're only interested in "due in the next few minutes". With an index on the due time, this is a tiny question, whatever the size of the table.

:::compare
title: Where's the time kept?
tabs:
  - label: Only in the database
    text: |
      Ask every second: "what's due?"

      **Simple and good for a long time.** Several schedulers can work side by side if each takes different rows (`SKIP LOCKED`). To the second, that's enough.
  - label: Only in memory
    text: |
      Very precise, but everything's gone in a crash. Never on its own.
  - label: Both
    text: |
      The database is the truth. The next five minutes are additionally in memory, in a **timing wheel**: a dial with 300 compartments, and every second you empty one.

      If the machine crashes, another one loads the same five minutes.
:::

With more jobs, you divide them up by job ID, and each part has a responsible scheduler. If it fails, another takes over. The old one, which may only have been stuck, mustn't go on handing out work. So a **number** is given with each takeover, and whoever comes with an old number is turned away. More on that in the lesson on locks.

## 9:00:00

When do people set jobs? On the hour. "Daily at 0:00", "every hour". So it's quiet for 59 minutes, and then everything comes at once.

:::cards
title: Smoothing the peak
items:
  - {front: "\"Clean up daily at midnight\"", back: "Does anybody care whether it's 0:00 or 0:37? Offer \"daily at some point during the night\", and distribute them. Google has an `H` for this in its cron: some time in the hour, but the same every day."}
  - {front: "\"Email at 9:00\"", back: "It should be there at 9, and not be created then. Prepare it from 8:30."}
  - {front: "Two million at once all the same", back: "A queue takes the peak, and the workers process it at their own pace. Urgent ones first."}
  - {front: "One customer has 800,000 jobs at 9", back: "A queue per customer, or a limit. Otherwise everyone else waits for them."}
:::

## What if we've missed it?

The scheduler was down from 9 to 10. At 10, it wakes up and sees 200,000 overdue runs.

:::sort
prompt: What do you do with a missed run?
buckets: [Catch up, Only the latest, Forget it]
items:
  - {text: "Collect the monthly subscription fees", into: Catch up, why: "It's money, and an hour's delay doesn't matter."}
  - {text: "Synchronise stock levels every 5 minutes", into: Only the latest, why: "Twelve missed ones, and one run repairs them all."}
  - {text: "\"Your meeting starts in 10 minutes\"", into: Forget it, why: "It's long over. A late reminder only causes confusion."}
  - {text: "Invoices for yesterday", into: Catch up, why: "Each day has its own run and its own result."}
:::

You can't guess this. **Every job has to say so itself**, when it's created. And one more question belongs there: what if the previous run is still going when the next one is due? Skip, wait or run in parallel?

:::note
kind: warning
title: Time zones
text: "\"Daily at 2:30\" in Berlin: on one night in March that time doesn't exist, and on one night in October it exists twice. So don't save \"in 24 hours\" but the **rule with its time zone**, and calculate the next time from it each time. And run cleaning jobs in UTC."
:::

:::order
prompt: You need scheduled jobs. In which order do you look at the solutions?
items:
  - "The cron of your platform, or a table with `SKIP LOCKED`"
  - "A finished library or a queue with a delay"
  - "A workflow engine, if jobs have many steps"
  - "Your own distributed scheduler"
why: "The last one is a wonderful exercise and hardly ever the right decision. A table in Postgres manages thousands of jobs a second."
:::

:::think
prompt: |
  In a company, 400 cron jobs run on one old server. Nobody knows all of them. The server is to be switched off. How do you proceed?
answer: |
  First make a list, automatically from the configuration, and next to it write when each last ran, how long it took and whether it succeeded. Experience shows that some have been failing for months without anyone noticing, and some produce files that nobody picks up.

  Then find an owner for each. Ask, and set a deadline. For those that nobody claims: don't delete, but **pause**, for a month, with a date. If nobody shouts, it was unnecessary. The monthly and yearly jobs have to be marked beforehand, though, since for them a month of silence means nothing.

  Move over the remaining 200 or so in small groups, beginning with harmless ones. For each: is it bad if it runs twice? During the move, it could briefly run in both places. Those that can't bear it are switched off on the old one before they're switched on in the new one.

  And while you're at it, fix what caused this situation. In the new system, every job has an owner, a description and an alarm for **"hasn't run successfully"**. This last one is the point. A cron job that fails in silence is worse than none, because everybody believes that it's working.
:::
