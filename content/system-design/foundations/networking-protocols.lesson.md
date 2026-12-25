---
title: TCP, UDP, HTTP and DNS
level: beginner
minutes: 15
summary: The rules by which computers talk to each other. What each one promises, what the promise costs, and when to choose which.
outcomes:
  - Explain what TCP guarantees and what you pay for it
  - Say why HTTP/2 and HTTP/3 were invented
  - Pick a protocol for a call, a page or a game, and give a reason
key_points:
  - Protocols are stacked. Each one relies on the layer below and adds one promise.
  - TCP delivers everything in order, and makes everything wait for a lost piece. UDP promises nothing and never waits.
  - HTTP/2 sends many things over one connection. HTTP/3 stops a lost packet from holding up the others.
  - DNS answers are remembered. That makes it fast, and changes slow.
references:
  - {kind: article, title: Building blocks of TCP, url: "https://hpbn.co/building-blocks-of-tcp/", source: High Performance Browser Networking, minutes: 25, why: "Handshake, slow start and lost packets, explained by someone who worked on web performance at Google."}
  - {kind: article, title: "HTTP/3: the past, the present, and the future", url: "https://blog.cloudflare.com/http3-the-past-present-and-future/", source: Cloudflare, minutes: 12, why: "Why the web moved away from TCP after thirty years. With clear pictures."}
  - {kind: docs, title: Overview of HTTP, url: "https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Overview", source: MDN, minutes: 10, why: "The basics in plain words, for looking things up."}
interview:
  - q: When would you use UDP instead of TCP?
    level: beginner
    a: When a late piece of data is worthless. In a call, a sound from two seconds ago helps nobody, and TCP would stop everything to fetch it again. Games, live audio and video are the classic cases. DNS uses it as well, because question and answer fit in one packet each, so a connection would cost more than the content. If I need some reliability on top, I'd use something that exists, such as QUIC or WebRTC, and not build my own.
  - q: What does HTTP/3 improve over HTTP/2?
    level: intermediate
    a: Two things. HTTP/2 runs over one TCP connection, and TCP delivers strictly in order, so one lost packet stops all the parallel transfers. HTTP/3 uses QUIC over UDP, where each stream is ordered by itself, so only the affected one waits. And QUIC combines greeting and encryption, so a new connection needs one round trip instead of two. The gain is largest on bad mobile connections. Inside a data centre, you'd hardly notice it.
---
You send a letter in ten postcards, because only a little fits on each. They travel separately. Number 4 gets lost, and number 7 arrives before number 6.

That's the internet. The network carries small **packets** and promises almost nothing: they can disappear, arrive twice or overtake each other. Everything you take for granted, such as a file that arrives complete, is made by **protocols** on top of it.

## A stack of promises

Each layer uses the one below it and adds one thing.

:::diagram
title: What lies beneath a web page
nodes:
  h: doc 0,0 HTTP | "what do I want?"
  t: lock 3.8,0 TLS | "nobody reads along"
  c: server 7.6,0 TCP | "complete, in order"
  i: gateway 11.4,0 IP | "to this address"
links: ["h -> t", "t -> c", "c -> i"]
caption: "Your code usually sees only HTTP. When something goes wrong, it helps to know what's underneath."
:::

## Two answers to a lost postcard

**TCP** numbers the postcards. The receiver confirms what has arrived, and what's missing is sent again. You get everything, in the right order. In return there's a greeting before the first word, and if number 4 is missing, numbers 5 to 10 lie there and **may not be read** until it arrives.

**UDP** throws the postcards into the box and forgets them. No greeting, no confirmation, no waiting.

:::compare
title: Which one, and why?
tabs:
  - label: TCP
    text: |
      Web pages, payments, databases, email, files.

      A missing number in a bank transfer isn't an option. **Better late than wrong.**
  - label: UDP
    text: |
      Calls, live video, games, DNS.

      Where was the opponent two seconds ago? Nobody cares. **Better a gap than late.**
:::

:::sort
prompt: TCP or UDP?
buckets: [TCP, UDP]
items:
  - {text: "Upload a contract as a PDF", into: TCP, why: "A gap would make the file unusable."}
  - {text: "Voice in a group call", into: UDP, why: "A short crackle is better than a voice that lags ever further behind."}
  - {text: "Position of players 30 times a second", into: UDP, why: "The next message replaces the lost one anyway."}
  - {text: "Query a database", into: TCP, why: "Every row counts."}
:::

## The price of a greeting

Before the first useful byte, TCP exchanges a greeting. That's one round trip. Then comes **TLS**, the agreement on keys. With today's version 1.3 it's one more. So a new secure connection costs two trips, before the actual question sets out.

TCP also starts cautiously. It doesn't know how much the line can take, so it first sends a little, waits for confirmation and then increases. That's called **slow start**. A fresh connection is slow even on a fast line.

Both have the same consequence: **keep connections open.**

:::quiz
questions:
  - q: "A round trip takes 100 ms. How long is it until the first byte of the answer on a new HTTPS connection over TCP with TLS 1.3, if the server answers at once?"
    options: ["300 ms", "100 ms", "200 ms", "600 ms"]
    answer: 1
    why: "One round trip for TCP, one for TLS and one for question and answer. On an open connection it would be 100 ms."
  - q: "Which connections benefit most from staying open?"
    options: ["Those that you use once a day", "Only those without encryption", "Those to distant servers that you use often", "None, open connections are dangerous"]
    answer: 3
    why: "The further away and the more frequent, the more greetings you save. Someone who's used once a day only takes up memory."
:::

## HTTP learns to do several things at once

:::slides
title: Three versions, three attempts to overcome waiting
nodes:
  b: client 0,1.5 Browser
  s: server 10.6,1.5 Server
  p: gateway 5.3,1.5 Line
frames:
  - title: "HTTP/1.1: one after another"
    text: One question, one answer, then the next. If a large picture is in front, the small file behind it waits. Browsers therefore open about six connections at a time.
    links: ["b ~> p: A", "p ~> s: then B"]
  - title: "HTTP/2: all together"
    text: Everything is cut into small pieces and mixed over a single connection. A, B and C make progress at the same time.
    links: ["b ~> p: A B C", "p ~> s: A B C"]
  - title: "HTTP/2 on a bad line"
    text: One packet of A is lost. TCP insists on order, so B and C wait too, although all their pieces have already arrived.
    links: ["b -> p: A B C", "p ..> s: all wait"]
    hot: [p]
  - title: "HTTP/3: everyone for themselves"
    text: HTTP/3 leaves TCP and uses QUIC, which is built on UDP. Each transfer has its own order. Only A waits for its missing piece.
    links: ["b ~> p: A B C", "p ~> s: B C run on"]
:::

QUIC also combines the greeting and the keys, which saves another round trip. And it survives when a phone changes from Wi-Fi to mobile data, because the connection isn't tied to the address.

Do you have to do anything about it? Hardly. A CDN or a modern load balancer speaks HTTP/3 to the outside, and your servers can go on speaking HTTP/1.1 or HTTP/2 inside.

## DNS: a phone book with a memory

DNS turns `shop.example` into an address. The answer is remembered in many places: in the browser, in the operating system, at the provider. How long is up to you, through a value called **TTL**.

:::compare
title: How long should an answer be valid?
tabs:
  - label: Long (a day)
    text: |
      Fast, and few questions. It keeps working for a while even if the DNS server is down.

      But if you move, some will still end up at the old address tomorrow.
  - label: Short (a minute)
    text: |
      Changes take effect quickly. Good before a move, or if you want to switch to another data centre when one fails.

      In return there are more questions, and you depend more on DNS.
:::

:::note
kind: warning
title: Programs with too good a memory
text: "Some programs look up a name once at the start and then never again. You remove a server, and one service goes on calling it for weeks. If a call hangs although \"everything's been switched\", check how long the caller remembers addresses."
:::

:::cards
title: Typical puzzles with networks
items:
  - {front: "After five quiet minutes, the next request hangs for a long time.", back: "A device in between has quietly dropped the idle connection. Send a sign of life more often than its limit."}
  - {front: "Under load: \"no free port\".", back: "Your program opens a new connection for each request. Use a pool."}
  - {front: "Fast in the office, erratic on the train.", back: "Lost packets. Test with artificial loss and delay. A perfect network proves nothing."}
:::

:::think
prompt: |
  A team is building an app in which couriers send their position every 2 seconds, often with poor reception. Someone suggests UDP, "because it's faster". What do you say?
answer: |
  The argument for UDP is right in principle: the next position replaces a lost one. But ask what it gains. Two seconds is a long time, so a repeated packet doesn't matter much. In return, the team would have to solve encryption, identity and passing through firewalls themselves. Some networks block UDP entirely.

  An open, encrypted connection over HTTP/2 or a WebSocket is simpler. The messages are tiny, and the greeting is needed only once. If poor reception is the real trouble, HTTP/3 brings most of UDP's advantages without any of that work. What matters more is that the app collects positions while it's offline and sends them later in one go. UDP by hand is worth it for games and calls, where 50 milliseconds count.
:::
