---
title: "Design: moving a huge database while it's running"
level: staff
minutes: 31
summary: "Five hundred terabytes, a million queries a second, and nobody's allowed to notice that everything's being moved underneath them. How to change the engine in flight, and why every step has to have a way back."
outcomes:
  - Divide a migration into steps that can each be undone
  - Copy the past and the present so that nothing slips through the gap
  - Prove that both sides are the same, instead of hoping so
  - Switch over in a second, and be able to go back an hour later
key_points:
  - A migration has no single moment. It has many small ones, and each has a way back.
  - Copying is easy. What changes while you're copying is hard.
  - Compare the answers of both systems under real load before you believe one of them.
  - After switching over, the old one has to be kept up to date. Otherwise there's no way back.
  - It's finished when the old one's been switched off, and not when the new one's running.
references:
  - {kind: article, title: "How Stripe's document databases supported 99.999% uptime with zero-downtime data migrations", url: "https://stripe.com/blog/how-stripes-document-databases-supported-99.999-uptime-with-zero-downtime-data-migrations", source: Stripe, minutes: 15, why: "The whole procedure step by step, with a switch in under two seconds."}
  - {kind: article, title: How Discord stores trillions of messages, url: "https://discord.com/blog/how-discord-stores-trillions-of-messages", source: Discord, minutes: 12, why: "From months to nine days, and what was waiting at 99.9999 percent."}
  - {kind: article, title: "TSB fined £48.65m for operational resilience failings", url: "https://www.fca.org.uk/news/press-releases/tsb-fined-48m-operational-resilience-failings", source: Financial Conduct Authority, minutes: 5, why: "The bad day of this lesson, from the regulator's point of view."}
  - {kind: article, title: "TSB's IT disaster pinned on 'big bang' approach", url: "https://www.itpro.com/business-strategy/digital-transformation/354155/tsbs-it-disaster-pinned-on-big-bang-approach-to", source: IT Pro, minutes: 5, why: "What the investigation report says about the causes."}
  - {kind: video, title: "How Stripe Moves Petabytes of Data with 5.5 Nines of Reliability", url: "https://www.youtube.com/watch?v=icizosswxsM", source: InfoQ, minutes: 44, why: "The procedure from the first source as a talk, with details about the switch."}
interview:
  - q: How do you move a table without downtime?
    level: staff
    a: In stages. First I record the position in the change log, then take a snapshot and copy it over. After that, I apply every change since that position, until the new one's only fractions of a second behind. Then I compare, first with checksums and then with real queries that go to both. Only when that's been quiet for days do I switch over the reads, one percent at a time, and then the writes, with a short stop. From this moment on, changes flow backwards into the old one, so that I can go back. After a few weeks, I switch off the old one.
  - q: Why not simply write to both databases from the application?
    level: staff
    a: Because these are two writes without a shared transaction. If the second one fails or two requests arrive in a different order on each side, they drift apart, silently. In addition, every service that writes would have to take part, and I'm bound to forget one. A change log from the old database contains all the changes in the right order, whoever made them. Writing twice can make sense if the two systems have different models, but then the old one stays the truth, errors on the new one are recorded, and there's a comparison job that finds and repairs differences.
  - q: How do you know that the data are identical?
    level: staff
    a: On three levels. Checksums for ranges of rows on both sides at the same position in the log, which finds missing and damaged rows. Then real queries sent to both, with the answers compared, which finds differences in meaning, such as sorting, rounding or time zones. And at the end, figures from the business, such as the number of orders per day or the sum of all balances. I have a rule beforehand for how many differences are allowed and who explains each class of them. "Mostly the same" isn't a result.
---
A train's travelling at 200 kilometres an hour. Your task: **change the wheels**. Without stopping. And if the new ones wobble, put the old ones back on, also without stopping.

That's a database migration. It's one of the most valuable things you can do in a company, and one of the least visible. If it goes well, nobody notices. If it goes badly, you're in the newspaper.

Ten minutes for you: you've copied 500 terabytes. It took a week. What's the first problem?

## 1. What are we building?

Not a system but a **move**. That's a popular question for experienced candidates, because it can't be answered with boxes.

- From: a database that has reached its limits, 500 TB, 200 servers
- To: a new one, with a different structure
- **1 million queries a second**, of which 50,000 are writes
- 300 services use it, and nobody knows them all
- Never down for more than **a few seconds**
- Going back has to be possible at any time

The first question is: *"Why at all?"* Not to be difficult. The reason decides what counts as success. *Cheaper? Faster? No longer supported?* And sometimes it turns out that half of the data can be deleted, and the old one's fine.

## 2. The calculation

**Copying.** 500 TB at 1 GB/s: 500,000 seconds, almost **six days**. And only if the old one, which is under full load after all, can spare 1 GB/s.

**The gap.** In those six days, 50,000 × 500,000 = **25 billion changes** arrived. Your copy's out of date before it's finished.

**Catching up.** If the new database manages 150,000 writes a second, 50,000 are used for what's new. That leaves 100,000 for the backlog: 25 billion ÷ 100,000 = 250,000 seconds. **Another three days.** If it only manages 60,000, it takes a month.

:::bars
title: How long does it take to catch up?
unit: " days"
caption: "25 billion open changes, 50,000 new ones a second. By write speed of the new database. Own calculation."
items:
  - {label: "150,000/s", value: 2.9}
  - {label: "100,000/s", value: 5.8}
  - {label: "75,000/s", value: 11.6}
  - {label: "60,000/s", value: 29}
:::

:::note
kind: insight
title: Watch out for errors that only occur once in a million
text: |
  With 25 billion changes, *one in a million* is 25,000 broken rows. At this size, nothing is rare any more. Every strange special case that was ever possible in the old database is in there somewhere. Somebody saved a date in the year 20223, once.
:::

## 3. The simple design

:::slides
title: Seven steps, each with a way back
nodes:
  a: client 0,1.6 300 services
  r: gateway 4.8,1.6 Switch
  o: db 9.8,0 Old
  n: db 12,3.4 New
  l: stream 17,1.6 Change log
frames:
  - title: Build in a switch
    text: "First, all the services go through **one** place. It doesn't do anything yet. This is the longest part, and the most important."
    links: ["a ~> r", "r ~> o"]
    hot: [r]
  - title: Note the position
    text: "Where's the change log right now? This number is noted down **before** the copying starts. Everything afterwards depends on it."
    links: ["o ~> l"]
    hot: [l]
  - title: Copy the past
    text: "A snapshot of the old one is loaded into the new one. Gently, and from a replica, so that nobody notices."
    links: ["o ~> n: snapshot"]
    hot: [n]
  - title: Catch up
    text: "All the changes since the noted position are applied. At some point, the new one's less than a second behind."
    links: ["o ~> l", "l ~> n"]
    hot: [n]
  - title: Compare
    text: "Reads go to both. The user gets the old answer, and the new one's only compared. For days."
    links: ["r ~> o", "r ~> n: only comparing"]
    hot: [r]
  - title: Switch over
    text: "A brief pause for the writes, the last changes flow, the switch is thrown. One or two seconds."
    links: ["r ~> n"]
    hot: [r, n]
  - title: Keep the way back open
    text: "From now on, changes flow **backwards**, from new to old. If there's a problem in a week, you simply switch back."
    links: ["n ~> l", "l ~> o"]
    hot: [o]
:::

Remember the last picture. Most plans have six steps. The seventh makes the difference between "we'll go back" and "we'll have to get through this now".

## 4. Deep dive 1: past and present

Why do you note the position **before** the copying? Because a snapshot of 500 TB isn't taken in one moment. While you're reading table 1, table 2 is changing.

If you start with the changes from *before* the copy, some of them arrive twice: once in the snapshot, and again through the log. That's harmless, **if applying them twice makes no difference**. *"Set the name to Ana"* can be done ten times. *"Increase by 1"* can't. So the log has to contain states and not calculations.

:::slides
title: The snapshot and a change at the same time
frames:
  - title: Position 100 noted
    text: "The copying begins. Row 7 has the value “A”."
    viz:
      - {type: table, title: Old, cols: [Row, Value, Position], cells: [["7", "A", "90"]]}
      - {type: table, title: New, cols: [Row, Value, Position], cells: [["7", "", ""]], tones: {"0,1": dim, "0,2": dim}}
  - title: At position 120, somebody changes row 7
    text: "Only after that does the copying reach row 7. The snapshot already contains “B”."
    viz:
      - {type: table, title: Old, cols: [Row, Value, Position], cells: [["7", "B", "120"]], tones: {"0,1": blue}}
      - {type: table, title: New, cols: [Row, Value, Position], cells: [["7", "B", "120"]], tones: {"0,1": blue}}
  - title: The log's played back from 100
    text: "At position 120 it says: “row 7 is B”. It already is. Nothing happens. All's well."
    viz:
      - {type: table, title: Log, cols: [Position, Change], cells: [["120", "row 7 is B"]], tones: {"0,0": active}}
      - {type: table, title: New, cols: [Row, Value, Position], cells: [["7", "B", "120"]], tones: {"0,1": done}}
  - title: The rule
    text: "Only apply a change if its position is **newer** than what's there. That way, the order in which copy and log arrive makes no difference."
    viz:
      - {type: table, title: Comparison, cols: [Arrives, Is there, Result], cells: [["120", "120", "ignore"], ["95", "120", "ignore"], ["130", "120", "apply"]], tones: {"0,2": dim, "1,2": dim, "2,2": done}}
:::

And the **deleted rows**? If row 9 was deleted at position 110, but the copy only comes along with the old state at 115, it rises from the dead. So deletions are applied as a mark (*"9 is deleted, as of 110"*) and only tidied up at the very end.

Now for speed. Stripe reports a trick that made copying **ten times** as fast: insert the data in the order in which the index of the target is sorted. Then neighbouring rows land in the same place on the disk, instead of all over it. Discord rewrote its copying tool, and an estimate of three months turned into **nine days**.

## 5. Deep dive 2: prove it

*"The number of rows is the same."* That's a beginning, but no proof.

:::compare
title: Three nets with different meshes
tabs:
  - label: Checksums
    text: |
      Calculate a checksum over ranges of 10,000 rows on both sides, **at the same position in the log**. If one differs, look into it more closely.

      Finds: missing, duplicate and damaged rows. Doesn't find: a different *meaning*.
  - label: Shadow reads
    text: |
      Every real query goes to both. The user gets the old answer, and the difference is recorded.

      Finds: different sorting, rounding, upper and lower case, time zones, missing indexes. And it shows whether the new one can take the load.
  - label: Figures from the business
    text: |
      Orders per day, sum of all balances, number of active customers.

      Coarse, but understandable for everybody. And it's what somebody will ask you about at the end.
:::

Shadow reads have a trap. The new one is always a few milliseconds behind. So you find differences that aren't any: somebody wrote just between the two reads. Compare **again** in such cases, a second later. What's still different after that is genuine.

And then the rule: **every difference is explained.** Not "0.01 percent, that's fine". Those are 100 queries a second, and behind them there's a *reason*. It's usually one, sometimes two, and they're either harmless or terrible. You only know once you've looked.

:::quiz
questions:
  - q: "Checksums are all the same, but shadow reads show different orders for a list. What could be the reason?"
    options: ["The network", "Data were lost while copying", "The old database is broken", "The databases sort text or empty values differently"]
    answer: 4
    why: "The rows are identical, but the behaviour isn't. Only real queries find that, and it's exactly what users see."
  - q: "Why is the position in the log noted before copying, and not afterwards?"
    options: ["Because otherwise changes during the copying would be missing", "Because it's faster", "For the documentation", "Because the log is deleted afterwards"]
    answer: 1
    why: "Too early only means doing some things twice, and that's harmless. Too late means a gap."
:::

## 6. Deep dive 3: the second in which it happens

Reads are switched first, slowly: 1 percent, 10, 50. If something's wrong, back again.

Writes can't be done like that. At any moment, there may only be **one** truth. So there's a very short stop:

:::order
prompt: The switch, in the right order
items:
  - The old one gets a new version number, and rejects writes with the old one
  - The last changes in the log flow into the new one
  - Check that nothing's open any more
  - The switch now points to the new one
  - The services repeat their rejected writes, and they land on the new one
  - Changes now flow backwards into the old one
why: "The first point's decisive. The old one itself has to refuse. If you only tell the services, there'll be one that hasn't heard."
:::

At Stripe, that takes under two seconds, and the services' ordinary retries cover it up. Users see a slightly slower request.

The version number is the elegant part. Every request says *"I think version 7 applies"*. The old one's already at 8 and says no. The service asks again where it should go. So nobody has to reach 300 services at the same moment. **The late ones are caught by the database.**

And divide it up: not all 500 TB at once, but by customer or by shard. The first one's your own test account. Then a small customer. Then 1 percent. If something's wrong, it's wrong for a few.

## 7. The last 0.0001 percent

:::sort
prompt: "After the switch: what has to happen before you can say “finished”?"
buckets: [Yes before finished, Can come later]
items:
  - {text: "All reads and writes run on the new one", into: Yes before finished, why: "Including the monthly report that only runs on the 31st."}
  - {text: "The old one's been switched off", into: Yes before finished, why: "Two systems are twice the costs, twice the patches, and somebody will write to the old one."}
  - {text: "The synchronisation in both directions has been removed", into: Yes before finished, why: "It's code that nobody's going to understand any more in a year, and that can overwrite data."}
  - {text: "The new features that the new one makes possible", into: Can come later, why: "Never move and rebuild at the same time. Otherwise, you don't know which of the two caused the error."}
:::

Discord tells a nice story about this. The copying ran to 99.9999 percent, and got stuck. In the last piece, there were gigantic amounts of deleted messages that the old database hadn't tidied up. A cleaning run, and in seconds it was finished.

It's nearly always like that. **The last bit contains everything unusual.** Plan a third of the time for it.

How do you find the forgotten services? Not by asking. Look at who's connected to the old one. Then take away access for ten minutes, announced, on a Tuesday morning. Whoever cries out has been found. After that, for an hour, and then for a day.

## 8. The bad day

April 2018, Great Britain. TSB bank moves to a new platform. Five million customers, over **one weekend**. More than 70 suppliers and 1,400 people were involved.

According to the regulator, **the data arrived correctly**. And yet: on Sunday evening, customers can't get into their accounts. Some see other people's. Branches, telephone and app are affected. Fraudsters use the chaos. It takes until **December** until everything's back to normal.

32.7 million pounds in redress, and a fine of 48.65 million. The investigation report names, among other things, that two data centres which were supposed to be the same had been configured differently, and that testing hadn't been thorough enough. And above all: everything at once.

:::think
prompt: |
  The data were right, and it was still a catastrophe. What wasn't being tested? Then: the management says, "with a bank, you can't move customers one by one, everything hangs together". What do you answer?
answer: |
  **What wasn't tested** was the platform under real load. A migration moves data, but what's switched over is *everything*: logins, permissions, connections, a second data centre, staff who are seeing new screens. Copying correctly was perhaps ten percent of the risk. Shadow reads and real queries over weeks would have found a large part of the rest, because nobody depends on the answer.

  **To management**, I'd say: you can, it just costs something. For a while, both have to run, and there has to be a switch that knows for each customer where they live. A transfer between an old and a new customer goes through both. That's months of extra work.

  But look at the alternative. With the big bang, the first real test is at the same time the last, with five million participants. And there's no way back, as by Monday morning there are new bookings that only exist in the new one.

  So in stages: first 500 employees who are allowed to complain. Then 10,000 customers. Then a break. Each stage has a list of numbers that have to be right *before* the next one starts. And someone who may say **"no, not this weekend"**, without having to justify it for long. The pressure of a fixed date is the most dangerous component in such a project.

  And the honest restriction: sometimes it really can't be divided up. Then you need the complete rehearsal, several times, with the real data, and a rehearsed way back including the time until which it's still possible.
:::

## 9. The interviewer changes the task

:::cards
title: Think first, then turn over
items:
  - {front: "\"The new structure is completely different.\"", back: "Then two migrations, and not one. First the same structure in the new place. Then rebuild it there, step by step. If that isn't possible, a translator sits between the log and the new one, and it has to be testable on its own: a million real rows in, and the result compared. And think about the way back, as the translation has to work in reverse too."}
  - {front: "\"The old one doesn't have a change log.\"", back: "Triggers that write each change to a separate table work nearly everywhere, but they cost write speed. Or the switch from step 1 writes to both, and a comparison job finds and repairs the differences. Reading everything regularly by the change date is the worst solution, since it doesn't see deleted rows."}
  - {front: "\"We've got a week, and not six months.\"", back: "Then ask what really has to be done within a week. Often it's enough to move the largest table, or the last 90 days. Or switch off what's causing the pressure. If it really is everything, then agree on a planned maintenance window and say so openly. Four announced hours are better than an unannounced day."}
  - {front: "\"Somebody finds a wrong row three weeks later.\"", back: "Don't correct it at once, but first ask: how did it get there? Through the copy, the log, or an application? This decides whether there's one or a million. Then look for the pattern in all the data, repair it with a script that writes down what it's changed. For this, the snapshot from before the move still has to be there."}
  - {front: "\"Halfway through, the budget's cut.\"", back: "The worst state is half and half, for ever. So plan so that every stage has a value of its own: each moved customer costs less, and each cleared server's gone. Then you can stop at the edge of a stage. And say from the beginning that the last 10 percent are part of the project, and not the clearing up afterwards."}
:::

## 10. What does each level sound like?

:::compare
title: "\"How do you go about it?\""
tabs:
  - label: Senior
    text: |
      "Snapshot, replication, compare, switch over during the night. If it goes wrong, we go back to the old one."

      The right structure. But how do you go back when 50,000 new writes a second have only gone to the new one?
  - label: Staff
    text: |
      "Every step has a way back, including the last one, because we replicate backwards. I start with our own test account and move by shard. For each stage, there are criteria written down beforehand. And before that comes the unspectacular part: bringing all 300 services behind one switch."

      Thinks about the way back, and knows where the time goes.
  - label: Principal
    text: |
      "I wouldn't build a migration but the **ability** to migrate. If moving a shard is an ordinary operation that runs automatically, we do it a hundred times a month: for distribution, for new versions, for large customers. The first time costs us a year. After that, we never have a project like this again. Stripe has done exactly that, and thus reduced the number of its shards by around three quarters."

      Turns a one-off feat into a tool.
:::

:::quiz
questions:
  - q: "What protects against a service that still writes to the old database after the switch?"
    options: ["An email to all teams", "The old database itself rejects requests with an outdated version", "A comment in the code", "Waiting until the evening"]
    answer: 2
    why: "Whoever hasn't heard about the change can't be reached by a message. The database is the only place that everyone passes through."
  - q: "Why do changes flow back into the old one after the switch?"
    options: ["For the statistics", "So as to use the servers", "So that you can go back at any time without losing data", "Because the log can't be stopped"]
    answer: 3
    why: "Without this, the way back would be shut after a few seconds: everything new would only be in the new one."
  - q: "Why don't you add new features during the migration?"
    options: ["Because the team's tired", "The licence forbids it", "New features always slow things down", "If there are differences, you'd no longer know whether they came from the move or the rebuild"]
    answer: 4
    why: "The whole comparison relies on both sides having to do the same thing. Change one thing at a time."
:::

## 11. Now you

45 minutes, aloud. Then tick off:

- Did I ask why the move's being made?
- Did I calculate how long copying and catching up will take?
- What happens to a row that's changed while it's being copied?
- How do I prove that both are the same, in meaning too?
- What does the way back look like, one week after the switch?
- When do I switch off the old one, and how do I find the last users?

:::video
youtube_id: icizosswxsM
title: "How Stripe Moves Petabytes of Data with 5.5 Nines of Reliability"
channel: InfoQ
minutes: 44
why: "Pay attention to the switch with the version numbers. It's the most elegant part."
:::
