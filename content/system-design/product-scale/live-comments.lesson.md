---
title: Live comments for millions
level: staff
minutes: 14
summary: Two million are watching the same goal and typing at the same time. Showing everybody everything is impossible. Fortunately, nobody wants that anyway.
outcomes:
  - Calculate why full delivery fails
  - Build a distribution in two stages
  - Deal with slow receivers without everybody suffering
key_points:
  - What a person can read limits what you have to send. About five a second at most.
  - One message goes to a hundred gateways, and each passes it on to its viewers.
  - If someone's too slow, throw away old comments. Never let a queue grow.
  - Lowering the rate per viewer is your best brake in an emergency.
references:
  - {kind: article, title: Real-time messaging, url: "https://slack.engineering/real-time-messaging/", source: Slack, minutes: 12, why: "Two stages of distribution, though for work chat, where nothing may be missing."}
  - {kind: article, title: "How Discord scaled Elixir to 5,000,000 concurrent users", url: "https://discord.com/blog/how-discord-scaled-elixir-to-5-000-000-concurrent-users", source: Discord, minutes: 12, why: "What becomes expensive when one message goes to very many people, and how it's divided up."}
  - {kind: docs, title: Server-sent events, url: "https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events", source: MDN, minutes: 10, why: "Because comments flow only in one direction, this is often enough instead of WebSockets."}
interview:
  - q: Must every viewer see the same comments?
    level: staff
    a: No, and with millions that would be impossible as well as useless. Each sees a selection that they can read. But some things have to be certain. They see their own comment straight away, those of friends and of the presenter with priority, and pinned ones everybody sees. The rest is a random sample from the stream, perhaps favouring the ones that get reactions. Hardly anyone notices, because no two people compare their screens line by line.
  - q: A gateway with 300,000 connections dies. What happens?
    level: staff
    a: The apps notice it and reconnect to other gateways, after a random waiting time, spread over perhaps 30 seconds, so that they don't all come at once. The others need enough reserve for it. After connecting, each gets the last few dozen comments from a small cache, and then it carries on. Missed ones aren't delivered later, since nobody reads old live comments. That makes it far simpler than with a chat.
---
Two million people are watching a final. Goal! In the next ten seconds, 400,000 of them type "GOOOAL".

Every comment to everybody? Do the sums: 40,000 comments a second × 2,000,000 viewers = **80 billion deliveries per second**.

And even if it were possible: Mia would have 40,000 lines a second rushing across her phone. She can read about **five**.

That's the whole key. The limit isn't in the data centre but in Mia's head.

## Less is right

:::bars
title: Deliveries per second with 2 million viewers
unit: million
caption: "Calculated. Everything, or a selection of five."
items:
  - {label: "Everybody gets everything", value: 80000}
  - {label: "Everybody gets 5 a second", value: 10}
:::

A factor of 8,000, and the result is *better*. But which five?

:::sort
prompt: Which comments does Mia have to see?
buckets: [Always, When there's room]
items:
  - {text: "Her own", into: Always, why: "If it doesn't appear, she thinks it's broken and types it again. The app shows it itself, straight away."}
  - {text: "Those of the presenter", into: Always, why: "There are few, and everyone wants them."}
  - {text: "Those of her friends", into: Always, why: "As far as possible. For these, people put up with an extra step."}
  - {text: "The 38,000th \"GOOOAL\"", into: When there's room, why: "A sample will do. The feeling comes across all the same."}
:::

## Two stages

:::slides
title: From one to two million
nodes:
  m: user 0,1.5 Ben types
  c: guardrail 3.4,1.5 Check
  d: service 6.8,1.5 Distributor | stream 7
  g: gateway 10.4,0 Gateway 1
  h: gateway 10.4,3 Gateway 50
  v: crowd 14,1.5 2 million
frames:
  - title: "Check"
    text: Insults, spam, limits per person. In milliseconds, before it's sent out. What's gone out can't be taken back.
    links: ["m ~> c", "c ~> d"]
  - title: "Select"
    text: 40,000 a second arrive. The distributor passes on a few hundred, enough for every gateway to choose from.
    links: ["c ~> d: 40,000", "d ~> d: → 300"]
  - title: "To the gateways"
    text: It knows which gateways have viewers of this stream, and sends each of them **one** packet. 50 packets, not two million.
    links: ["d ~> g", "d ~> h"]
  - title: "To the people"
    text: Each gateway has 40,000 connections. It packs it up once, and sends the same bytes to everyone, twice a second.
    links: ["g ~> v", "h ~> v"]
:::

Look at the last picture. **Packing once** and copying 40,000 times is cheap. Packing separately for each is expensive. So the gateways usually don't choose for each person individually but, say, per group. Mia's own and her friends' are added separately.

And two packets a second instead of five individual ones: that halves the effort and spares the phone battery. Nobody sees half a second.

:::quiz
questions:
  - q: "Why does the distributor only know the gateways and not the viewers?"
    options: ["Data protection", "It then has 50 receivers instead of 2 million, and viewers coming and going don't concern it", "It's a mistake", "Because it doesn't have enough disks"]
    answer: 2
    why: "Every stage only knows the next one. That's the same trick as with the configuration tree: large numbers are broken down into several small ones."
:::

## The heart button

Even more frequent than comments are hearts. A hundred thousand a second. You certainly don't send those individually.

Each gateway collects for a second and reports "+4,120" upwards. The distributor adds up, and sends back one number, "100,000 hearts in the last second". Mia's phone turns that into a **shower of hearts**. They're invented, but their number is right. People don't see hearts, they see enthusiasm.

## Slow receivers

Carla's in the train and her reception is poor. Her connection takes one packet every three seconds instead of two a second.

:::compare
title: What does the gateway do with Carla's packets?
tabs:
  - label: Wait
    text: |
      The gateway only continues when Carla has everything.

      Now 39,999 others are waiting for Carla. **Never.**
  - label: Collect
    text: |
      An ever longer queue for Carla.

      After ten minutes, 1,200 packets. With thousands of Carlas the memory's full, and the gateway dies. For *everybody*.
  - label: Throw away
    text: |
      At most, say, 20 packets per person. If it's full, the **oldest** goes out.

      Carla sees less, but it's up to date. Nobody else notices anything.
:::

This is the opposite of a chat, where nothing may be lost. **Ask what an old message is still worth.** Here the answer is nothing.

:::cards
title: The brake
items:
  - {front: "The gateways are at 90% load.", back: "Send 3 comments a second instead of 5. The load falls by 40%, at once. No other lever is as simple."}
  - {front: "Even worse", back: "Only one packet a second. Hearts every three seconds. In the extreme case only the presenter."}
  - {front: "The final whistle: 2 million go at once", back: "And immediately come to the next stream. Connections are expensive when they're set up. Leave the connection open, and only change the channel."}
  - {front: "The start of the match", back: "A million connections in one minute. You know the kick-off time beforehand, so have the gateways ready."}
:::

## Moderation in seconds

With live, there's no time for a team that looks at things tomorrow.

:::order
prompt: What does a comment go through?
items:
  - "How often has this person written in the last few seconds?"
  - "Lists of prohibited words and links"
  - "A small, quick model"
  - "Sending out"
  - "Humans look at reported ones and conspicuous ones, and withdraw them"
why: "The first two cost nothing and catch most of it. The last has to work quickly too, since a withdrawal is itself just a small message to everybody, \"remove comment 88\"."
:::

A trick that's often used: someone who's been excluded doesn't notice it. They go on seeing their own comments, but nobody else does. This slows down troublemakers better than a ban, because they don't simply create a new account. (Whether that's fair is a good question. Many platforms have rules on this today, and in the EU you generally have to tell people.)

:::note
kind: tip
title: You don't need WebSockets
text: "Comments flow from the server to viewers, all day long. Someone writes only rarely, and an ordinary request is enough for that. *Server-sent events* go over ordinary HTTP, reconnect by themselves and get through most company networks. For millions of silent viewers, it's the simpler choice."
:::

:::think
prompt: |
  A school with 800 pupils wants live comments during its online assembly. A developer presents the design from this lesson, with distributor, gateways and sampling. What do you suggest?
answer: |
  800 viewers, perhaps 5 comments a second at the peak: 4,000 deliveries a second. **One** ordinary server does that alongside other things. An open connection each, a list in memory, and every new comment is sent to all of them. A few dozen lines. No stages, no sampling: if somebody writes something here, everybody should see it.

  What I'd take from the lesson nevertheless is the limit for slow connections. That's a matter of three lines, and it prevents a single bad Wi-Fi from bringing everything down.

  But the real task here is a different one. These are **children**. So names have to be visible for the teachers, no anonymous accounts, and I'd have comments approved by a teacher before they appear. At five a second, one person can't manage that, so either two people, or only questions instead of free chatter. At the end, delete everything after a short period.

  And reactions, such as a heart or applause, without any text: for 800 children in an assembly, that's probably the best function of all. It lets everyone take part, and nothing has to be moderated.
:::
