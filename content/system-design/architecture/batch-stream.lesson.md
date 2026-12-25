---
title: Batch and stream processing
level: advanced
minutes: 15
summary: Do the washing once a week, or each sock straight away? What speaks for the nightly run, what for the continuous one, and what to do with data that arrives late.
outcomes:
  - Decide how fresh a result really has to be
  - Explain windows, event time and late data
  - Build processing that you can repeat without harm
key_points:
  - Batch is simpler, cheaper and easier to repeat. Take streams when somebody acts on fresh results.
  - What counts is when something happened, not when it arrived.
  - Late data will come. Decide how long you'll wait and what happens after that.
  - Write each result so that a second run replaces the first instead of adding to it.
references:
  - {kind: article, title: "Streaming 101: the world beyond batch", url: "https://www.oreilly.com/radar/the-world-beyond-batch-streaming-101/", source: Tyler Akidau, minutes: 30, why: "The classic text on time in data streams, by one of the people behind it at Google."}
  - {kind: article, title: "Streaming 102: the world beyond batch", url: "https://www.oreilly.com/radar/the-world-beyond-batch-streaming-102/", source: Tyler Akidau, minutes: 45, why: "The second part, with animations of windows and watermarks. It's worth the time."}
  - {kind: docs, title: Timely stream processing, url: "https://nightlies.apache.org/flink/flink-docs-stable/docs/concepts/time/", source: Apache Flink, minutes: 12, why: "The same terms in the most widely used tool of today."}
interview:
  - q: A dashboard should show yesterday's sales and today's. Batch or stream?
    level: advanced
    a: I first ask what "today" needs. If a quarter of an hour's delay is all right, I run a small batch job every 15 minutes, the same as for yesterday, just more often. That's one piece of code and easy to repeat. A real stream processor is only worth it if someone or something reacts within seconds, such as fraud detection. Two separate ways for the same number are to be avoided, because then they'll differ, and nobody knows which is right.
  - q: What's a watermark?
    level: advanced
    a: It's the system's assumption that all events up to a certain time have arrived. If the watermark has passed 12:05, the window up to 12:05 can be closed and the result issued. It's an estimate, usually the latest time seen minus a tolerance. If the tolerance is large, results come late but complete, and if it's small, they're quick and may have to be corrected. For data that comes later still, I need a rule, such as sending a correction or collecting it separately.
---
You can do your washing in two ways. Collect everything and wash it on Saturday. Or run the machine for each sock as soon as it's dirty.

The second way always gives you clean socks. It also costs an absurd amount of water. Most people wash **when there's enough**.

With data, it's the same decision, and it's often made wrongly, because "real time" sounds so good.

## How fresh does it have to be?

Ask one single question: **what does someone do with it, and how soon?**

:::sort
prompt: How fresh is fresh enough?
buckets: [Seconds, Minutes, A day]
items:
  - {text: "Detect a stolen card before the payment goes through", into: Seconds, why: "Afterwards the money's gone."}
  - {text: "Report for the monthly accounts", into: A day, why: "What counts here is that it's right and not that it's quick."}
  - {text: "Trending topics on the start page", into: Minutes, why: "Nobody notices whether it's one minute or three."}
  - {text: "Data for tomorrow's delivery plan", into: A day, why: "It's needed once, in the morning."}
:::

:::compare
title: Two ways of working
tabs:
  - label: Batch
    text: |
      Data is collected and processed at a fixed time.

      **You know when it's complete.** If there's a bug, you correct it and run it again. Cheap, because the machines are only running for an hour.

      Its weakness: until tomorrow, you know nothing.
  - label: Stream
    text: |
      Each event is processed as soon as it arrives.

      **Results within seconds.** But it's never finished, it runs around the clock, and it has to remember intermediate results that survive a crash.
  - label: Small portions
    text: |
      A batch job every five minutes.

      **Often the best compromise.** The simplicity of the one and nearly the freshness of the other.
:::

## When is it five o'clock?

As soon as you're counting "per hour", a strange question arises. Mia plays a game on the train and passes level 7 at 16:58. She's in a tunnel. Her phone reports it at 17:20.

Does it belong to the hour before five or the one after? Of course to the one **before**. It happened at 16:58.

There are two times: when something **happened**, and when it **arrived**. Whoever counts by arrival will find an increase in "activity" whenever a server was stuck.

:::slides
title: The window that doesn't know whether it may close
nodes:
  a: stream 0,1.5 Events
  w: clock 5.4,1.5 Window | 16 to 17
  r: doc 10.8,1.5 Result
frames:
  - title: "Counting"
    text: Events from 16:03, 16:20 and 16:41 arrive and are added together.
    links: ["a ~> w: +1 +1 +1"]
  - title: "17:00. Close it?"
    text: Something might still be on its way. If we close it now, Mia's point is missing.
    links: ["a ..> w: anyone else?"]
  - title: "The watermark"
    text: "The system says: \"I assume that everything up to 17:00 has arrived by 17:05.\" Then it closes and issues the result."
    links: ["w ~> r: 1,204"]
  - title: "17:20, Mia is out of the tunnel"
    text: Too late for the first result. Now there's a choice of discarding it, sending a correction, or collecting it for the nightly run.
    links: ["a ~> w: 16:58!", "w ~> r: correction 1,205"]
    hot: [w]
:::

:::quiz
questions:
  - q: "You raise the tolerance for late data from 1 minute to 1 hour. What happens?"
    options: ["Results become more complete but come an hour later", "Results become quicker and more accurate", "Nothing", "Less memory is needed"]
    answer: 1
    why: "And all the open windows have to be kept in memory for longer. There's no setting that's both quick and complete, so choose for the purpose."
  - q: "Your statistics count by arrival time. On Tuesday, there's a gap from 14 to 15 and a peak at 15. What's the likely explanation?"
    options: ["Users took a break", "The data was stuck somewhere for an hour and then arrived all at once", "A holiday", "A new feature"]
    answer: 2
    why: "By event time, the curve would be flat. The peak shows a technical fault and not the behaviour of people."
:::

## Counting twice

The job runs at night and crashes at 80%. You start it again. **Is 80% now in there twice?**

That's where good processing differs from bad.

:::cards
title: Is a second run harmless?
items:
  - {front: "`UPDATE totals SET sales = sales + 500`", back: "**No.** Each run adds another 500."}
  - {front: "\"Replace all of Tuesday's results with these\"", back: "**Yes.** However often you run it, the result is the same. The most important habit in this lesson."}
  - {front: "Append the new rows to the table", back: "**No.** After the second run, everything's in there twice."}
  - {front: "Write rows with a fixed ID, and existing ones are overwritten", back: "**Yes.** The ID recognises the repetition."}
:::

Stream processors such as Flink solve it with regular **snapshots**. Every few seconds they save their intermediate results together with the place in the stream that they've reached. After a crash, both are set back together and it carries on from there. For their own state, each event thus counts exactly once. For anything outside, such as emails, that isn't true, as always.

:::order
prompt: "You discover that a total has been calculated wrongly for two weeks. How do you repair it?"
items:
  - Correct the error and test it with known values
  - Recalculate the two weeks from the raw data into a second table
  - Compare the two, and explain the differences
  - Switch the reports to the new table
  - Inform everybody who has used the wrong figures
why: "It's only possible if the raw data still exists. Keep it, unchanged, for as long as is allowed. It's your insurance against your own mistakes."
:::

## Two ways, two truths

For a long time the recommendation was to do both: a fast stream for now, and a slow batch run for the truth. That's two programs that are supposed to calculate the same thing, by two teams, in two languages. **They never do.** On Monday the figures differ by 0.3%, and a week goes into finding out why.

Today people try to have *one* logic: either small batches at short intervals, or a stream that you can let run over old data too, because it's still in the log.

:::note
kind: insight
title: Tables instead of programs
text: "Much of it can be expressed as an SQL query today, which the system keeps up to date by itself, known as a materialised view or a streaming table. Before you build a processing pipeline of your own, check whether your data warehouse can do it with ten lines."
:::

:::think
prompt: |
  A scooter company wants to know per district how many scooters are free, in order to send drivers. The scooters report their position every 30 seconds, often with gaps. The data team suggests a nightly report, the developers a stream with results every second. What do you think?
answer: |
  The nightly report is no good, because drivers need to know where to go **now**. Results every second are too much: a driver needs 15 minutes to get anywhere. A map that's a minute or two old would do perfectly.

  And look closely at the question. "How many are free at the moment?" doesn't need any window or counting over time at all. All you need is the **latest** report from each scooter. That's a table with one row per scooter, which is overwritten with each report, provided the new one is more recent by event time. Then a query per district, once a minute. An ordinary database is quite enough for 10,000 scooters.

  For gaps, a rule is needed: whoever hasn't reported for ten minutes is regarded as "unknown" and not as free. That's more important for the drivers than any freshness, since they'd otherwise be sent to scooters that are in someone's cellar.

  You should keep the raw data anyway. For planning ("where are scooters missing on Friday evenings?") you then have the nightly run, on the same data. So both teams are right, only for different questions.
:::
