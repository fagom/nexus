---
title: Real-time updates
level: intermediate
minutes: 14
summary: Something's new, and the user should see it at once. Four ways, from asking again and again to an open line, and what's hard about a million open lines.
outcomes:
  - Choose between polling, server-sent events and WebSockets
  - Find the server on which a user's connection lives
  - Prepare for the moment when everybody reconnects at once
key_points:
  - Asking every ten seconds is often good enough and hardly costs anything.
  - If only the server has news, take server-sent events. If both sides talk, take WebSockets.
  - Open connections are state. You have to know who's connected where.
  - The hardest moment is the return after a failure, when everyone comes at the same time.
references:
  - {kind: docs, title: Using server-sent events, url: "https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events", source: MDN, minutes: 8, why: "The simple way that many overlook. Ten lines are enough."}
  - {kind: article, title: Real-time messaging, url: "https://slack.engineering/real-time-messaging/", source: Slack, minutes: 12, why: "How Slack finds the right connections for a message, with the parts by name."}
  - {kind: article, title: "How Discord scaled Elixir to 5,000,000 concurrent users", url: "https://discord.com/blog/how-discord-scaled-elixir-to-5-000-000-concurrent-users", source: Discord, minutes: 15, why: "What happens when a very large group receives a message at the same time."}
interview:
  - q: WebSockets or server-sent events?
    level: intermediate
    a: If only the server has something to report, I take server-sent events. They're ordinary HTTP, so they pass through proxies and load balancers, the browser reconnects by itself and says where it stopped. Notifications, live scores and the streaming of AI answers are typical. If both sides send often and with little delay, as in chats with a typing indicator, games and joint editing, I take WebSockets and build reconnecting and catching up myself.
  - q: User A sends a message to user B. They're connected to different servers. How does it get there?
    level: intermediate
    a: The server must find out where B is connected. Either there's a directory in a fast store, from user to server, which is updated when connecting and disconnecting. Then the message is sent there directly. Or each server subscribes to the channels of its connected users in a pub/sub system, and the message is published to the channel. The second is simpler for groups. In both cases, the message is saved first, so that B can catch up if the connection is just being interrupted.
---
"Are we there yet?" – "No." – "Are we there yet?" – "No."

Every parent knows the problem. There are two solutions. The child asks less often. Or you say: *"I'll tell you when we arrive."*

The web was built for asking. The browser asks, the server answers, end. **The server can't just ring up.** So if something new is to appear at once, you need a trick.

## Four tricks

:::slides
title: From asking to an open line
nodes:
  c: client 0,1.5 Browser
  s: server 10.6,1.5 Server
frames:
  - title: "Ask again and again"
    text: "Every ten seconds: anything new? Mostly the answer is no. Simple, robust, a bit wasteful. This is called polling."
    links: ["c ~> s: anything new?", "s -> c: no"]
  - title: "Ask and wait"
    text: The server doesn't answer at once but keeps the question open until there's something, or until 30 seconds have passed. Then the browser asks again. This is long polling.
    links: ["c -> s: anything new?", "s ~> c: … now!"]
  - title: "The server keeps talking"
    text: The browser asks once, and the answer never ends. Whenever something happens, the server adds a line. These are server-sent events.
    links: ["c -> s: subscribe", "s ~> c: news, news, news"]
  - title: "An open line"
    text: Both can talk at any time, like on the telephone. These are WebSockets.
    links: ["c ~> s: typing …", "s ~> c: hello!"]
:::

The first one deserves more respect than it gets. If a list may be ten seconds old, polling is **the best solution**: no state, no special infrastructure, and after a failure everything goes on by itself. Do the sum first: 100,000 users every ten seconds is 10,000 requests a second. With a short cache in front, that's no problem.

:::sort
prompt: What's enough?
buckets: [Polling, Server-sent events, WebSockets]
items:
  - {text: "\"Your export is being prepared\"", into: Polling, why: "Asking every few seconds for two minutes is enough."}
  - {text: "An AI's answer appears word by word", into: Server-sent events, why: "Only the server is talking. That's how most providers do it."}
  - {text: "Two people drawing on the same board", into: WebSockets, why: "Both send constantly, and every tenth of a second counts."}
  - {text: "Live football scores", into: Server-sent events, why: "Information flows in only one direction."}
:::

:::quiz
questions:
  - q: "What's an advantage of server-sent events over WebSockets?"
    options: ["They're always faster", "They're ordinary HTTP, and the browser reconnects by itself", "They work in both directions", "They're encrypted"]
    answer: 2
    why: "The browser also remembers the last ID it received and sends it along when it reconnects. So the server can catch up on what was missed."
:::

## Who's where?

With ordinary requests it doesn't matter which server answers. With open connections it does. Mia's line ends at server 3. If Ben writes to her and his line ends at server 7, **how does the message get from 7 to 3?**

:::compare
title: Two ways of finding Mia
tabs:
  - label: Directory
    text: |
      A fast store contains: *Mia → server 3*. Whoever has something for Mia looks there and sends it to server 3.

      **Good for** messages to individuals. If a server crashes, the entries are wrong, so they need an expiry date.
  - label: Channels
    text: |
      Server 3 says: "I've got someone in the *Family* group, send me everything from there." Whoever writes to the group publishes once.

      **Good for** groups. With very large ones, nearly every server gets everything.
:::

:::diagram
title: Channels between the servers
nodes:
  b: client 0,3 Ben
  y: server 3.4,3 Server 7
  k: stream 6.4,1.5 Channel "Family"
  x: server 9.4,0 Server 3
  m: client 12.4,0 Mia
  d: db 6.4,4.4 Messages
links: ["b ~> y: hello", "y -> d: save first", "y ~> k", "k ~> x", "x ~> m: hello"]
caption: "The message is saved before it's distributed. If Mia is in a tunnel at the moment, she'll find it later."
:::

The open line is only the **fast** way, and not the reliable one. The reliable one is the database. That's why each message has a rising number per conversation. After an interruption, the app says "the last one I have is 412", and gets everything after that.

## A million lines

An idle connection costs hardly anything, just a few kilobytes of memory. A well-set-up server keeps hundreds of thousands. The difficulties are elsewhere.

:::cards
title: What gets difficult
items:
  - {front: "Mia's phone switches off. The server doesn't notice.", back: "The line looks open, but nobody's there. So both sides send a small sign of life every 30 seconds or so. If it fails to arrive twice, the line is dead."}
  - {front: "You want to update a server. 200,000 people are on it.", back: "Close the lines in small portions over several minutes, instead of all at once."}
  - {front: "A star posts something in a group with a million listeners.", back: "One message becomes a million deliveries. Distribute it over several stages, and combine several updates into one."}
  - {front: "The load balancer cuts every connection after 60 seconds.", back: "It thinks that they're idle. Signs of life more frequent than its limit help, or a higher limit."}
:::

## The return

Your server fails for ten seconds. A million apps notice that the line is dead. **They all try to reconnect at the same moment**, and log in, and fetch missed messages. The server that has just got back on its feet is knocked down again.

It's called a **thundering herd**, and it makes ten seconds into an hour.

:::order
prompt: How does an app return politely?
items:
  - Notice that the line is dead
  - Wait for a random time, for example between 0 and 5 seconds
  - Try to connect
  - If it fails, wait twice as long, again with an element of chance
  - After connecting, say what the last message received was
  - Fetch only what's missing
why: "Chance is the crucial thing. If everybody waits for exactly two seconds, they'll all be back in two seconds."
:::

:::note
kind: tip
title: Test it before it happens
text: "Restart a server with many connections in a test environment and watch what the others do. If their load jumps and doesn't go down again, you've found your next outage in time."
:::

:::video
youtube_id: 1BfCnjr_Vjg
title: "WebSockets in 100 Seconds & Beyond with Socket.io"
channel: Fireship
minutes: 8
why: "Builds a small chat live, so that you can see how little code the beginning needs."
:::

:::think
prompt: |
  A company would like to have a dashboard that shows sales "in real time". 300 employees have it open all day. The head of development wants WebSockets, Kafka and a cluster of its own for that. What do you ask, and what do you suggest?
answer: |
  First ask: what does somebody do when a number changes? If nobody reacts within a second, a second isn't needed. With sales figures, the honest answer is usually "I look at it a few times a day".

  300 browsers that ask every 15 seconds are 20 requests a second. The server calculates the figures once every 15 seconds and puts them in a cache, so the database sees one single query. That's an afternoon's work, and it goes on working after every restart.

  If it's to be livelier, server-sent events are the next step, still without new infrastructure. WebSockets only pay off if employees also send something at a high rate, and Kafka if many other systems need the sales events as well. The difference between "every 15 seconds" and "at once" is hardly visible on this screen, but in operating costs it's considerable.
:::
