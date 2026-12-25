---
title: Clicks that cost money
level: staff
minutes: 14
summary: Every click on an ad is billed. So it mustn't be missing, not be counted twice, and not come from a bot. Counting, but this time with an invoice at the end.
outcomes:
  - Remove duplicates in a stream, even across restarts
  - Join a click with its display
  - Explain why a second, slow calculation has the last word
key_points:
  - Every event has an ID from the beginning. Without it, no duplicate can be recognised.
  - Write results so that they replace instead of adding.
  - What counts is when somebody clicked, and not when it arrived.
  - The stream is for the dashboard. The invoice comes from the recalculation.
references:
  - {kind: docs, title: Timely stream processing, url: "https://nightlies.apache.org/flink/flink-docs-stable/docs/concepts/time/", source: Apache Flink, minutes: 15, why: "Event time, watermarks and latecomers. The foundation for everything here."}
  - {kind: docs, title: Kafka design, url: "https://kafka.apache.org/42/design/design/", source: Apache Kafka, minutes: 40, why: "The section on delivery guarantees. What \"exactly once\" really means there."}
  - {kind: article, title: Accounting for developers, url: "https://www.moderntreasury.com/journal/accounting-for-developers-part-i", source: Modern Treasury, minutes: 15, why: "Because it's an invoice in the end, and corrections have to be traceable."}
interview:
  - q: A click arrives before its display. What then?
    level: staff
    a: That's normal, since both go different ways through the network. I don't throw it away but put it aside and try again after a few minutes, several times, up to an hour, say. As a rule, the display has arrived by then. If it still hasn't, the click goes to a separate list and isn't billed. The share of these is an important alarm. If it jumps from 0.1 to 3%, the recording of displays is broken.
  - q: You find a bug that has been counting wrongly for three days. What do you do?
    level: staff
    a: I have the raw events, so I fix the bug and let the new version calculate the three days again, into a separate table next to the old one. Then I compare the two, by day and customer, and see whether the difference is what I'd expect. If so, I swap them over. Because results replace each other and don't add up, that's harmless. Invoices already sent aren't changed. For these there's a correction, visible to the customer.
---
In the last lesson, it didn't matter whether there were three views more or fewer.

Now each click costs an advertiser 50 cents. If you count one too many, you're cheating them. If you count one too few, you're cheating yourself. With a billion clicks a day, 0.1% is **half a million dollars. Every day.**

It's the same task, with a lawyer in the room.

## What can go wrong

:::cards
title: The journey of a click
items:
  - {front: "The phone sends the click, gets no answer and sends it again.", back: "Two events, one click."}
  - {front: "Mia is in the underground. The click arrives 20 minutes later.", back: "Which minute does it belong to? The one in which she **clicked**."}
  - {front: "The worker crashes after writing and before noting it.", back: "It counts the same minute twice."}
  - {front: "A program clicks on an ad 10,000 times to ruin a competitor.", back: "10,000 genuine events, and none of them should cost anything."}
:::

Against the first one, only an ID helps that's created **when the ad is delivered**. Each display gets its own number, and the click bears the same one. A display can be clicked on once at most (for billing purposes). So a second click with the same number is a duplicate, wherever it came from.

:::slides
title: From the click to the invoice
nodes:
  c: client 0,1.5 Click
  l: stream 3.8,1.5 Raw events | kept
  j: worker 7.6,0 Stream | seconds
  b: worker 7.6,3 Recalculate | daily
  d: db 11.6,0 Dashboard
  r: doc 11.6,3 Invoice
frames:
  - title: "Safe first"
    text: The click goes unchanged into a log that keeps everything. Whatever goes wrong afterwards, you can always start again.
    links: ["c ~> l"]
  - title: "The quick way"
    text: Remove duplicates, find the matching display, count per ad and minute. After a few seconds, the customer sees on the dashboard what's happening.
    links: ["l ~> j", "j ~> d: ad 7, 14:03 = 412"]
  - title: "The thorough way"
    text: Next day, with calm and with all the latecomers, everything's calculated again from the raw data. Fraud detection now sees the entire day.
    links: ["l ~> b", "b ~> r"]
  - title: "Compare"
    text: Do the two agree? Within 0.1%, all's well. More than that, and one of the two has a bug, and you know it **before** the customer does.
    links: ["d <-> r: same?"]
:::

Two calculations sound like double the work. But the second is the safety net, and at the same time the best test that the first one can have.

:::quiz
questions:
  - q: "Why does the table say \"ad 7, 14:03 = 412\" and not \"ad 7: +412\"?"
    options: ["If it's calculated a second time, the first replaces and the second would add", "It looks better", "It's shorter", "It makes no difference"]
    answer: 1
    why: "Replacing is repeatable. This one decision takes the terror out of restarts, replays and late corrections."
:::

## Has it already been here?

To recognise duplicates, you'd have to remember all the IDs ever seen. A billion a day.

But duplicates usually arrive close together: seconds, sometimes minutes. So remember the IDs of the last hour, or day, in the memory of the worker, divided up by ID, so that the same one always goes to the same machine. This memory is saved regularly **together with the reading position**. After a crash, both go back to the same point.

A duplicate after three days will slip through. That's what the daily calculation is for.

## A click needs a display

A click alone proves nothing. Was the ad displayed at all? For whom, at what price? So each click has to be joined to its display.

:::order
prompt: "What happens to a click whose display hasn't arrived yet?"
items:
  - "Look in the store of displays, not there"
  - "Put it aside and try again in a few minutes"
  - "Try several more times, at growing intervals"
  - "After an hour, on to the list of the unresolved"
  - "Don't bill it, but count how many there are"
why: "Nothing is thrown away and nothing's guessed. And the length of the last list is one of the best alarms in the entire system."
:::

## When's a minute over?

You want to say "14:03 had 412 clicks". But at 14:04, a few are still on their way. The stream uses a **watermark**: "I assume that everything up to 14:03 is here." It lags behind real time by, say, a minute.

And what comes even later? Then the minute's calculated again, and 412 is **replaced** by 415. The dashboard says "provisional". After a day, it's fixed.

:::sort
prompt: Which calculation decides?
buckets: [Stream, Recalculation]
items:
  - {text: "The graph on the customer's screen", into: Stream, why: "They want to see whether the campaign's running."}
  - {text: "The daily budget's used up, stop the ad", into: Stream, why: "It has to be quick. A small overshoot is the platform's risk."}
  - {text: "The invoice at the end of the month", into: Recalculation, why: "Complete, and with fraud removed."}
  - {text: "Refund because of fraud", into: Recalculation, why: "Some patterns only become visible over a whole day."}
:::

## The hot ad

During the final, one ad gets a hundred times as many clicks as all the others. It lands on one machine. You already know the remedy: divide the key up, `ad7#1` to `ad7#20`, count twenty times, and add up at the end. Sums can be added.

**With different people that isn't possible**, or only with HyperLogLog. That's why "clicks" is easy and "people reached" is an entirely different task.

:::compare
title: Fraud
tabs:
  - label: Straight away
    text: |
      Known data centres, impossible speeds, the same display clicked twice.

      Simple rules, in the stream.
  - label: Afterwards
    text: |
      200 phones that only ever click on ads from one website. Clicks without anyone ever buying.

      Such patterns need a whole day and a model.
  - label: Important
    text: |
      Never delete anything suspicious. **Mark it**, with the reason.

      Rules get better, customers object, and then you have to be able to explain it.
:::

:::note
kind: insight
title: Exactly once, truly?
text: "Stream systems like to advertise \"exactly once\". It's true, but only **within** the system: from their input to their state. As soon as you write to an outside database or call another service, it's up to you again, through replacing instead of adding. If you look closely, exactly-once is always \"at least once, plus a write that can bear it\"."
:::

:::think
prompt: |
  A customer complains: your dashboard said 10,412 clicks, the invoice says 9,980, and their own website counted 9,310 visits. Which number is right, and how do you explain it?
answer: |
  All three can be right, because they're counting three different things.

  **10,412** is the quick number: everything that arrived, with duplicates and simple fraud removed.

  **9,980** is the checked one. The daily calculation found 432 further clicks that weren't billed: say, 380 with a suspicion of fraud, 40 duplicates after more than a day, 12 without a display. In the customer's favour, incidentally. That's the figure that counts.

  **9,310** counts loaded pages. Between a click and a page that's completely loaded, people get lost: the page took too long, they pressed back, an ad blocker stopped the counting. 7% is quite normal there, and if the page loads slowly, it's more. That's a useful hint for the customer: *a faster page would save you money.*

  What I'd change: the dashboard should say "provisional" and explain the difference to the invoice itself, with the reasons and numbers. This conversation comes from every customer at some point. If they can open a page with "432 not billed, for these reasons", an accusation has turned into a sign of trust.
:::
