---
title: Message queues
level: intermediate
minutes: 15
summary: Put the work in a tray instead of doing it at once. Why it makes systems calmer, and why every message will arrive twice some day.
outcomes:
  - Decide what belongs in a queue and what doesn't
  - Build a consumer that doesn't mind duplicates
  - Handle broken messages and a growing backlog
key_points:
  - A queue separates in time. The sender doesn't have to wait, and the receiver may be out for a moment.
  - '"At least once" is the normal promise. So processing something twice must do no harm.'
  - Messages that fail again and again must get out of the way, into a side tray that someone looks at.
  - The most important figure is the age of the oldest message, not the number.
references:
  - {kind: article, title: The big little guide to message queues, url: "https://sudhir.io/the-big-little-guide-to-message-queues", source: Sudhir Jonathan, minutes: 25, why: "Explains the terms thoroughly and without hurrying, including the promises that aren't possible."}
  - {kind: article, title: Avoiding insurmountable queue backlogs, url: "https://aws.amazon.com/builders-library/avoiding-insurmountable-queue-backlogs/", source: Amazon Builders' Library, minutes: 25, why: "What to do if the queue grows faster than it's processed. From long experience."}
  - {kind: article, title: Queueing, url: "https://samwho.dev/queueing/", source: samwho, minutes: 15, why: "Different queues as moving pictures. Shows why \"first come, first served\" isn't always best."}
interview:
  - q: Why use a queue at all, instead of calling the other service directly?
    level: intermediate
    a: For three reasons. The user doesn't have to wait for work whose result they don't need right away. If the receiver is down, the messages stay where they are, so nothing gets lost. And peaks are smoothed out, because the receiver works at its own pace. In return the sender doesn't know when and whether it's been done, errors are seen later, and there's one more thing to operate. If the user needs the answer at once, a direct call is right.
  - q: A consumer crashes after charging the card but before confirming the message. What happens?
    level: intermediate
    a: The queue doesn't get a confirmation and delivers the message again after a while. Without precautions, the card is charged twice. So the consumer has to recognise the repetition. I pass the message's ID to the payment provider as an idempotency key, or I note the processed ID in the same database transaction as the result. Exactly once across two systems doesn't exist, but at least once plus recognising repetitions has the same effect.
---
In a café, you order at the counter. Imagine the person at the till made every coffee themselves before taking the next order. The queue would reach out into the street.

In reality they write a cup with your name and put it on the counter. **Then they take the next order.** The coffee comes when it comes.

The row of cups is a queue. It separates *accepting* from *doing*.

## What it's good for

After an order, a shop has to do a lot: send an email, create an invoice, inform the warehouse, update statistics. If it does it all at once, Mia waits for everything. And if the email service is down, **the whole order fails because of an email**.

:::slides
title: Order placed, the rest later
nodes:
  c: client 0,1.5 Mia
  s: server 3.8,1.5 Shop
  q: queue 7.4,1.5 Queue
  e: worker 11.2,0 Emails
  i: worker 11.2,3 Invoices
frames:
  - title: "Everything at once"
    text: Mia waits for the email and invoice. If one of them is stuck, she's stuck too.
    links: ["c ~> s: order", "s -> e", "s -> i"]
  - title: "With a queue"
    text: The shop saves the order, puts two notes in the queue and answers at once.
    links: ["c ~> s: order", "s ~> q: 2 messages", "s -> c: thank you"]
  - title: "At its own pace"
    text: The workers fetch the messages. Today there are ten times as many orders? Then the emails come five minutes later. Nothing collapses.
    links: ["q ~> e", "q ~> i"]
  - title: "Someone's down"
    text: The email service is being updated. Its messages wait. When it's back, it carries on where it stopped.
    links: ["q ~> i", "q ..> e: waiting"]
    hot: [e]
:::

:::sort
prompt: Into the queue or straight away?
buckets: [Queue, At once]
items:
  - {text: "Send a confirmation email", into: Queue, why: "Nobody notices whether it's there in one second or in twenty."}
  - {text: "Check the password when logging in", into: At once, why: "Without the answer, nothing can go on."}
  - {text: "Create smaller versions of an uploaded photo", into: Queue, why: "Heavy work that would hold up the web servers."}
  - {text: "Check whether the item is still in stock before buying", into: At once, why: "The answer decides what the user sees."}
:::

The dividing line: **does the user need the result in order to go on?**

## Nothing gets lost, some things come twice

How does the queue know that a message has been dealt with? The worker takes it, and for the time being it's only **hidden**. When the worker says "done", it's deleted. If nothing is heard, because the worker has crashed, it becomes visible again after a while and somebody else gets it.

This gives a good promise: *every message is processed at least once*. And an uncomfortable consequence.

:::diagram
title: The gap that can't be closed
nodes:
  q: queue 0,1.5 Queue
  w: worker 5.4,1.5 Worker
  p: service 10.8,1.5 Card charged
links: ["q ~> w: 1. charge 20 euros", "w ~> p: 2. done", "w ..> q: 3. confirmation lost"]
hot: [w]
caption: "The worker dies between steps 2 and 3. For the queue, it looks as if nothing had happened. It delivers again."
:::

You can't get rid of this gap, only shift it. If the worker confirms *first* and then works, a message may be lost in a crash. So nearly everybody chooses "at least once" and makes sure that **a repetition does no harm**.

:::compare
title: How a repetition becomes harmless
tabs:
  - label: Design it that way
    text: |
      "Set the status to *paid*" instead of "add 20 euros".

      Can be done ten times, and the result is the same. The most elegant way.
  - label: Remember it
    text: |
      Save the message's ID in the database, **in the same transaction** as the result. If it's already there, skip it.
  - label: Pass it on
    text: |
      If another service does the work, give it the ID as an idempotency key. Then it recognises the repetition itself.
:::

:::quiz
questions:
  - q: "A job normally takes 40 seconds and sometimes 3 minutes. How long should the message stay hidden?"
    options: ["30 seconds", "40 seconds", "Clearly more than 3 minutes, or the worker extends it while it's working", "For ever"]
    answer: 3
    why: "If the time is too short, the message comes back while the first worker is still busy. Then two do the same thing, and under load it becomes an avalanche."
  - q: "A provider promises \"exactly once\". What does that usually mean?"
    options: ["Duplicates are physically impossible", "The message is sent once and never again", "It's encrypted", "Within the system, duplicates are recognised. For effects outside, such as an email or a payment, you still have to see to it yourself"]
    answer: 4
    why: "The queue can't know whether your email was sent before the crash."
:::

## The poisoned message

One message contains an umlaut that the program can't cope with. The worker crashes. The message comes back. The next worker crashes. And so on, for ever, and everything behind it waits.

That's why there's a **dead-letter queue**, a side tray. After, say, five failed attempts, the message goes there, and the others can move on.

:::note
kind: warning
title: A tray that nobody looks in
text: "In many companies, there are tens of thousands of messages in the dead-letter queue, and nobody knows of them. Each could be a missing invoice. Set an alarm on **anything above zero**, and build a button with which you can put messages back after a correction."
:::

## When the backlog grows

A queue swallows peaks. It doesn't swallow **permanent overload**. If 1,200 arrive per second and you manage 1,000, it grows by 720,000 an hour, for ever.

:::bars
title: Backlog when 1,200 arrive per second and 1,000 are processed
unit: messages
caption: "200 too many per second, added up."
items:
  - {label: "After 10 minutes", value: 120000}
  - {label: "After 1 hour", value: 720000}
  - {label: "After 4 hours", value: 2880000}
:::

The number by itself says little. A million short messages may be gone in a minute. Watch the **age of the oldest message** instead: "the oldest is 40 minutes old" is something that everybody understands, and you can compare it with what you've promised.

:::cards
title: The queue is growing. What do you do?
items:
  - {front: "There are simply many of them.", back: "Add more workers. That works as long as what's behind them, usually the database, can keep up."}
  - {front: "Most of the old ones aren't needed any more.", back: "Throw them away. Nobody wants a \"your driver is nearly there\" from two hours ago. Give messages an expiry date."}
  - {front: "One customer has sent two million in one go.", back: "Give them a queue of their own, or take turns between customers. Otherwise everyone waits because of one."}
  - {front: "The new ones are more important than the old.", back: "Move the backlog to a second queue and work through it at leisure. New ones get through at once."}
:::

## Order?

"First in, first out" sounds natural, but as soon as several workers are at it, number 7 may be finished before number 6. For emails it doesn't matter. For "account opened" and "account closed" it does.

Strict order over everything means one single worker, and so it's slow. Nearly always, you need it only **per item**: everything about order 42 in sequence, but order 43 at the same time. Many systems offer this through a group or key.

:::video
youtube_id: oUJbuFMyBDk
title: "What is a MESSAGE QUEUE and Where is it used?"
channel: Gaurav Sen
minutes: 9
why: "The café idea taken further, with a pizzeria that opens branches."
:::

:::think
prompt: |
  After an incident, 3 million emails are waiting: order confirmations, password resets and newsletters, all in one queue. Workers manage 500 a second. A customer who's requesting a password reset now has to wait how long? What do you do at once, and what afterwards?
answer: |
  3,000,000 ÷ 500 = 6,000 seconds, or 100 minutes. A password reset is then useless, and the link has probably expired as well. Worse, people press the button again and make the queue longer.

  **At once:** divert new password resets to a queue of their own with a few workers, so they get through immediately. Pause the newsletters. Throw away old password resets, because everybody has long since requested another. Before adding more workers, ask the email provider how much they allow, or you'll be blocked as well.

  **Afterwards:** three queues by urgency from the start, because one queue for everything means that the unimportant holds up the urgent. Each message gets an expiry date, and the alarm goes by the age of the oldest one: one minute for passwords, an hour for confirmations.
:::
