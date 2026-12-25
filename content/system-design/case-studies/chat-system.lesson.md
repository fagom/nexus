---
title: "Design: a chat"
level: advanced
minutes: 18
summary: A message leaves a phone in Lisbon and has to appear on three devices in Toronto, in the right order, even if one of them is just in a tunnel.
outcomes:
  - Follow a message from sending to the second tick
  - Guarantee the order within a conversation
  - Handle small groups and huge channels differently
key_points:
  - First save, then distribute. The open connection is fast, and the database is reliable.
  - One number per conversation provides the order and shows the gaps.
  - The device makes up an ID before sending, so that a repetition isn't shown twice.
  - A group of 20 is distributed, a channel with a million is read.
references:
  - {kind: article, title: How Discord stores trillions of messages, url: "https://discord.com/blog/how-discord-stores-trillions-of-messages", source: Discord, minutes: 15, why: "Partitions that become too hot, and a service in front that combines identical questions."}
  - {kind: article, title: Real-time messaging, url: "https://slack.engineering/real-time-messaging/", source: Slack, minutes: 12, why: "How the open connections and channels interact in a large work chat."}
  - {kind: docs, title: Signal documentation, url: "https://signal.org/docs/", source: Signal, minutes: 60, why: "The methods with which only sender and receiver can read along, from the original source."}
interview:
  - q: How do you guarantee that everybody in a conversation sees the same order?
    level: advanced
    a: All messages of a conversation go through one place that gives them a consecutive number, for example the partition responsible for that conversation. The devices sort by this number and not by arrival time or the clock of the sender. If number 8 arrives after 6, the device knows that something's missing and fetches it. Between different conversations, no order is needed, and that's why it can be spread over as many machines as you like.
  - q: How does it work with end-to-end encryption?
    level: advanced
    a: The server then only passes on sealed packets. It can still take care of delivery, order and storage, because these need only metadata. What's no longer possible is search on the server, previews in notifications and automatic checks for abuse. That moves to the devices. Every device needs its own keys, and in groups people agree on a common key that changes whenever somebody leaves. I'd use the Signal protocol and an existing library for this.
---
You drop a postcard into the letterbox. Has it arrived? In what order will your friends receive the three that you wrote? No idea.

With a chat, everybody expects the opposite. **At once, complete, in the right order, on every device**, with a tick when it's been read. And the network in between is no more reliable than the post.

## The job

One-to-one and groups. Several devices per person. Offline for days and then everything's there. Ticks for "sent", "delivered", "read". Say 100 million people a day with 40 messages each:

- 4 billion messages a day ≈ 46,000 per second, at the peak around 150,000.
- 500 bytes each, so 2 TB a day. In a few years, you're in the petabytes.
- Perhaps 30 million connections open at the same time.

The third number is unusual. The servers here aren't busy calculating but **holding the line**.

## The path of a message

:::slides
title: From Mia to Ben
nodes:
  m: client 0,1.5 Mia
  g: gateway 3.2,1.5 Gateway 3
  c: service 6.4,1.5 Chat service
  d: db 6.4,4 Messages
  h: gateway 9.6,1.5 Gateway 7
  b: client 12.6,1.5 Ben
frames:
  - title: "Off it goes"
    text: Mia's phone makes up an ID (a81f), shows the message in grey and sends it over the open connection.
    links: ["m ~> g: a81f hello", "g ~> c"]
  - title: "Save and number it"
    text: The service gives it the next number in this conversation, 57, and saves it. **Only now** does Mia get her first tick.
    links: ["c ~> d: no. 57", "c -> g", "g -> m: ✓ 57"]
  - title: "Find Ben"
    text: A directory knows that Ben's phone is connected to gateway 7. The message goes there.
    links: ["c ~> h", "h ~> b: 57 hello"]
  - title: "The second tick"
    text: Ben's phone confirms receipt. This confirmation is itself just a tiny message going the other way.
    links: ["b -> h: got 57", "h -> c", "c ~> g", "g ~> m: ✓✓"]
  - title: "Ben is in a tunnel"
    text: No connection. The message is lying safely in the database. In addition, a push message goes to his phone. When he's back, he says "I've got up to 56" and gets the rest.
    links: ["c ..> h", "b ~> d: everything after 56"]
    hot: [h]
:::

The last picture is the reason why saving comes before distributing. The fast way may fail at any time, because **the slow one always catches up**.

:::quiz
questions:
  - q: "Mia sends \"hello\". The tick doesn't come, and her phone sends it again. Why doesn't Ben see \"hello\" twice?"
    options: ["Because the network recognises duplicates", "Because the ID a81f is the same, and the service only saves it once", "Because Ben's phone deletes identical texts", "He does see it twice"]
    answer: 2
    why: "The ID is created on the device **before** the first attempt. Identical texts can be intentional (\"ha!\", \"ha!\"), but identical IDs can't."
  - q: "Ben's phone has received 55, 56 and 58. What does it do?"
    options: ["Nothing", "It shows 58 and forgets the gap", "It restarts", "It recognises that 57 is missing and fetches it"]
    answer: 4
    why: "Consecutive numbers make gaps visible. With timestamps it would never know that something is missing."
:::

## Where are the messages?

The most frequent question is always the same: *"The latest 50 from this conversation."* So everything belonging to one conversation lies together, sorted by number. It's the textbook case for a wide-column store such as Cassandra or ScyllaDB.

The trap: some conversations are enormous. A channel with years of history becomes a giant lump on one machine. That's why Discord divides by conversation **and period**: this channel, these ten days. Old lumps lie quietly, and the new one is small.

And when an announcement goes to a million people, all of them open the same channel at the same time. A small service in front of the database notices that a hundred people are asking the same thing at the moment, and **asks only once**.

## Small groups, huge channels

:::compare
title: One message, many receivers
tabs:
  - label: Group of 20
    text: |
      Distribute to everybody, to each device. 20 people with 2 devices are 40 deliveries. No problem.
  - label: Company with 5,000
    text: |
      Distribute only to those who have the channel **open**. The others get a number: "3 unread".
  - label: Channel with a million
    text: |
      Don't distribute the message itself, only a hint, "there's something new in here". Whoever's looking fetches it, from a cache.

      Ticks for each reader? No. Nobody needs a list of 800,000 names.
:::

You've seen the pattern in the news feed: distribute to few, have it fetched by many.

## Typing, online, read

"Ben is typing…" may get lost. It isn't stored, never repeated, and is out of date after five seconds.

"Online" is more expensive than it looks. 30 million devices that connect and disconnect all the time, and each change interests hundreds of contacts. So people cheat a little: only tell those who can see Ben in their list **at the moment**, and wait half a minute before reporting somebody as gone. A tunnel isn't a goodbye.

:::sort
prompt: How important is it that it arrives?
buckets: [Must arrive, May get lost]
items:
  - {text: "The message itself", into: Must arrive, why: "Saved, numbered, caught up on."}
  - {text: "\"Ben is typing\"", into: May get lost, why: "The next one comes in two seconds."}
  - {text: "\"Read up to 57\"", into: Must arrive, why: "But only the highest number counts, so it can be combined."}
  - {text: "\"Online\"", into: May get lost, why: "It's just an estimate, and it expires by itself."}
:::

## The bad day

:::cards
title: What if …?
items:
  - {front: "… a gateway with 200,000 connections dies?", back: "The apps notice, wait for a random time and connect to another one. Then each asks for what's missing. Nothing is lost, because nothing was only there."}
  - {front: "… the push service is down?", back: "Messages don't get lost, but nobody notices them. Repeat, and combine them so that Ben doesn't get 40 vibrations later."}
  - {front: "… Mia deletes a message after Ben has received it?", back: "Deleting is a message too: \"57 is gone\". Ben's app obeys. There's no guarantee, since he may have a photo of his screen."}
  - {front: "… New Year's Eve, ten times the load?", back: "Turn off typing indicators and online status first. Nobody misses them, and it's a large part of the traffic."}
:::

:::note
kind: insight
title: End-to-end encryption
text: "If the server isn't supposed to be able to read along, it passes on sealed envelopes. Delivery and numbering go on working. But searching, spam detection and previews move to the devices, and a new phone doesn't know the old messages unless you have a clever plan for it. So it isn't an addition for later but a decision for the beginning."
:::

:::think
prompt: |
  Users want to log in on a new laptop and see all their old conversations immediately. Some have 200,000 messages in 900 conversations. What do you load, and when?
answer: |
  Certainly not everything. What's visible is a list of perhaps 20 conversations, each with its last message and the number of unread ones. That's **one** request, if this overview is kept ready per person. It's updated with each new message, and that's precisely a read model as in the lesson on CQRS.

  Then load on demand. Mia clicks on a conversation, and the latest 50 messages arrive. She scrolls up, and the next 50 follow. In the background, the app can quietly prepare the five most recent conversations, so that the first click is immediate.

  And search? For 200,000 messages it runs on the server, which has an index for it, and the laptop only shows the hits. With end-to-end encryption that isn't possible. Then an already logged-in device has to send the history to the new one in encrypted form, and that takes time and needs an honest progress bar. That's why it's so different in WhatsApp and in Slack.
:::
