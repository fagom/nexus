---
title: When the server has something to say
level: intermediate
minutes: 12
summary: HTTP only answers when asked. For chat, prices and live scores you need a line that stays open. Three ways of doing that, and the trouble that comes with long-lived connections.
outcomes:
  - Choose between polling, server-sent events and WebSockets
  - Design reconnecting so that nothing gets lost
  - Run many open connections across several servers
key_points:
  - Asking regularly is often enough. Start with it.
  - SSE for one direction, WebSocket for two.
  - Every connection breaks at some point. Reconnecting is the normal case, not the exception.
  - A connection belongs to one server. The message has to find its way there.
references:
  - {kind: docs, title: Using server-sent events, url: "https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events", source: MDN, why: "The whole of SSE on one page. That's how simple it is."}
  - {kind: docs, title: The WebSocket API, url: "https://developer.mozilla.org/en-US/docs/Web/API/WebSockets_API", source: MDN, why: "The browser side, with links to newer variants."}
  - {kind: article, title: "RFC 6455: The WebSocket Protocol", url: "https://www.rfc-editor.org/rfc/rfc6455.html", source: IETF, why: "Readable. Look at the handshake and at ping and pong."}
interview:
  - q: How would you show live prices on a website?
    level: intermediate
    a: The data flows in one direction, so I'd take server-sent events. They run over ordinary HTTP, reconnect by themselves and send the last ID along. If prices only have to be accurate to ten seconds, I'd simply ask every ten seconds and let a cache answer. WebSockets I'd only take if the client also sends a lot.
  - q: You have ten chat servers and a million open connections. How does a message get to the right person?
    level: advanced
    a: Each server only knows its own connections. So either a directory says which server a user is on, or the servers subscribe to channels in a message broker such as Redis or NATS and pass on what concerns their users. The message is stored first, with a sequence number, so that anyone who was disconnected can catch up.
---
A child in the back of the car: "Are we there yet?" Two minutes later: "Are we there yet?" That's **polling**.

An older child says: "Tell me when we're there", and reads. That's an **open connection**. Nicer for everyone, except that you must now remember who wants to be told.

## Three ways

:::compare
tabs:
  - label: Ask regularly
    text: |
      Every 10 seconds: "Anything new?" Mostly: "No."

      Unfashionable and **surprisingly often right**. No special servers, no open connections, a cache helps. With ETags, a "no" costs hardly any bytes.

      Not suitable if it has to be immediate.
  - label: Server-sent events
    text: |
      An ordinary HTTP answer that just never ends. The server keeps writing lines into it.

      One direction only, text only. In return, the browser reconnects **by itself**. That's how language models send their words one at a time.
  - label: WebSocket
    text: |
      Starts as HTTP, and is then turned into a line of its own, in both directions.

      For chat, games and working on a document together. In return, you look after everything yourself: reconnecting, signs of life, order, authentication.
:::

There's a fourth in between, **long polling**: you ask, and the server doesn't answer until it has something. It was the standard before the other two, and is still a good emergency exit where company proxies break everything else.

:::sort
prompt: What do you take?
buckets: [Ask regularly, Server-sent events, WebSocket]
items:
  - {text: "\"Is my report ready?\" It takes around 5 minutes.", into: Ask regularly, why: "Every ten seconds is plenty."}
  - {text: "Answers from a language model, word by word", into: Server-sent events, why: "One direction, text, over ordinary HTTP."}
  - {text: "Two people drawing on the same board", into: WebSocket, why: "Both send constantly, and every millisecond counts."}
  - {text: "Live score of a football match", into: Server-sent events, why: "Only the server has anything to say."}
  - {text: "A notification badge that may be a minute late", into: Ask regularly, why: "And a cache in front keeps the cost down."}
:::

## SSE is just text

```text
HTTP/1.1 200 OK
Content-Type: text/event-stream

id: 41
data: {"tea": "Assam", "price": 4.5}

id: 42
data: {"tea": "Assam", "price": 4.6}

```

An empty line ends a message. In the browser it's `new EventSource('/prices')`, and that's it. The nice part is the `id`. If the connection breaks, the browser reconnects and sends `Last-Event-ID: 42`. Your server can then send everything from 43 on.

Two traps. A **proxy that buffers** collects your lines, and delivers them in one go at the end (with nginx: `X-Accel-Buffering: no`). And with HTTP/1.1, the limit of six connections per server applies, so with seven open tabs nothing works any more. With HTTP/2 that's no longer an issue.

## The connection will break

In the lift. When changing networks. With every one of your deployments. So plan it from the outset:

:::slides
title: Without a gap
nodes:
  c: client 0,1.5 Phone | saw 42
  s: server 5,1.5 Server
  d: db 10,1.5 Messages | up to 45
frames:
  - title: Gone
    text: "The phone's in a tunnel. Meanwhile messages 43, 44 and 45 arrive. The server can't deliver them, but they're **stored**."
    links: ["c ..> s: gone", "s -> d: 43 to 45"]
    hot: [d]
  - title: Back again
    text: "The phone doesn't come back at once, but after a **random** wait that gets longer each time. If a server restarts, a hundred thousand would otherwise all knock at the same second."
    links: ["c ~> s: I'm back"]
  - title: From where?
    text: "It says the last number it saw. The server reads out the rest and sends it, then new ones live."
    links: ["c -> s: after 42", "d ~> s: 43 to 45"]
  - title: Twice doesn't hurt
    text: "If 45 arrives twice, the phone sees that from the number, and ignores it. That's more robust than trying to deliver everything exactly once."
    links: ["s ~> c: 45"]
    hot: [c]
:::

And how do you notice that the other side's gone? Often **not at all**. If somebody pulls the plug, no FIN comes. The connection looks healthy, for hours. So both sides send a **sign of life** every 20 or 30 seconds (ping and pong). It helps with a second problem too: load balancers cut silent connections, often after one minute.

## Many connections, several servers

An idle connection costs hardly any computing, but memory: some 10 to 50 KB, depending on the language. 100,000 are therefore a few gigabytes, and quite possible on one computer. The limit on **open files** has to be raised too, since every connection is one.

The harder problem is this: Anna is connected to server 3, and Ben to server 7. Ben writes to Anna.

:::diagram
title: From Ben to Anna
nodes:
  b: user 0,1.5 Ben
  s7: server 3.4,1.5 Server 7
  p: stream 6.8,1.5 Broker | channel anna
  s3: server 10.2,1.5 Server 3
  a: user 13.6,1.5 Anna
links:
  - "b ~> s7"
  - "s7 ~> p: publish"
  - "p ~> s3: subscribed"
  - "s3 ~> a"
caption: Server 3 subscribes to the channel when Anna connects. Server 7 doesn't need to know where she is.
:::

With **deployments** it gets uncomfortable again: if you replace all the servers, all the connections break. So tell the clients one after the other to reconnect, spread over a few minutes, and only then stop.

:::note
kind: warning
title: Who are you, actually?
text: |
  The check happens when connecting, and the connection then lives for hours. If someone's locked out in the meantime, they go on reading along. So check regularly, or cut the connections of a user when their rights change. And with WebSockets, check the `Origin` header. The browser's usual protection between websites doesn't apply here, and a foreign page could open a connection with your user's cookies.
:::

:::quiz
questions:
  - q: "What does the ID in a server-sent event do?"
    options: ["It encrypts the message", "After a break, the browser says how far it got", "It speeds up the transfer", "It identifies the user"]
    answer: 2
    why: It comes back as Last-Event-ID. Your server has to keep the messages for it, though.
  - q: "After a server restart, everything collapses because all the clients reconnect at the same moment. What's missing?"
    options: ["A larger server", "WebSockets instead of SSE", "Shorter pings", "A random, growing waiting time"]
    answer: 4
    why: Randomness spreads the rush over time, and the growing wait gives the server air.
:::

:::read
title: Using server-sent events
url: https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events
source: MDN
why: "Ten minutes, and you can build it."
:::

:::think
prompt: |
  Your WebSocket chat works perfectly on your computer. In production, connections break after exactly 60 seconds if nobody's writing. Where do you look, and what do you change?
answer: |
  An **exact, round** number is nearly always somebody's setting, and not a fault. Here it's most likely the idle timeout of a load balancer or proxy in front, which is 60 seconds in many of them (nginx's `proxy_read_timeout`, AWS's load balancer). On your computer there's nothing in between. You could raise the limit, but there may be others on the way that you don't control: company proxies, mobile networks. So it's better to send a **ping every 25 seconds or so**. Then no connection's ever silent, and as a bonus you'll notice the dead ones too.
:::
