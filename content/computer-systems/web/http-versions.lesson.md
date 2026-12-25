---
title: Three versions of HTTP
level: intermediate
minutes: 12
summary: The question and the answer have stayed the same since 1997. What's changed is how many of them fit through a line at once, and what happens when a packet's lost.
outcomes:
  - Name what HTTP/2 and HTTP/3 each solve
  - Explain head-of-line blocking at two levels
  - Decide which version belongs where
key_points:
  - HTTP/1.1 handles one request per connection at a time. Browsers open six.
  - HTTP/2 sends many side by side over one connection, but a lost packet holds up all of them.
  - HTTP/3 runs over QUIC, where each stream waits only for itself.
  - Methods, status codes and headers are the same in all three.
references:
  - {kind: video, title: HTTP 1 Vs HTTP 2 Vs HTTP 3!, url: "https://www.youtube.com/watch?v=UMwQjFzTQXw", source: ByteByteGo, minutes: 8, why: "The three versions side by side, animated."}
  - {kind: article, title: HTTP/2, url: "https://hpbn.co/http2/", source: Ilya Grigorik, minutes: 33, why: "Streams, frames and header compression in depth."}
  - {kind: article, title: HTTP/3 explained, url: "https://http3-explained.haxx.se/", source: Daniel Stenberg, minutes: 77, why: "A small book by the author of curl. Read the first three chapters."}
  - {kind: video, title: Everything You Need to Know About QUIC and HTTP3, url: "https://www.youtube.com/watch?v=_QQX0Ezpq8U", source: NGINX, minutes: 29, why: "Seen from the server's side."}
interview:
  - q: Why does HTTP/3 use UDP?
    level: intermediate
    a: Because a new transport protocol next to TCP and UDP wouldn't get through the world's firewalls and routers. QUIC therefore sits on UDP and does everything itself, including confirmation, repetition, congestion control and encryption. It also runs in the program and not in the kernel, so it can be developed further quickly.
  - q: When does HTTP/2 bring nothing, or even harm?
    level: advanced
    a: With heavy packet loss, one connection with everything in it is worse than six separate ones. For a few large downloads the difference is small. And behind a load balancer that distributes connections, a long-lived HTTP/2 connection ties all the requests to one server, which surprises many people with gRPC.
---
A supermarket with one till. HTTP/1.1 is the customer who pays for one item, waits for the change, and only then puts down the next. So the browser sends six customers at once.

HTTP/2 is a conveyor belt: everything goes on it, all mixed up. Wonderful, until something falls off and the belt stops.

HTTP/3 gives every item its own small belt.

## What's stayed the same

```text
GET /tea HTTP/1.1          →  HTTP/1.1 200 OK
Host: shop.example.com        Content-Type: application/json
Accept: application/json      Cache-Control: max-age=60

                              {"name": "Assam", "price": 4.5}
```

A method, a path, headers, a status code, a body. Your program doesn't notice which version is underneath. That's intentional, and it's one of the reasons that the web has been able to change its foundations while running.

## HTTP/1.1: one after the other

One connection, one request, wait, one answer. For a page with 80 small files, browsers open up to **six** connections per server. Each has its own TCP and TLS handshake, and each starts slowly. In those days people came up with tricks: pack all the pictures into one large one, join all the scripts together, spread them over several domains. Most of them are no longer needed today, and some are harmful.

## HTTP/2: everything at once

:::slides
title: One lost packet, two outcomes
nodes:
  s: server 0,1.7 Server
  a: doc 5,0 Script
  b: doc 5,1.7 Picture
  c: doc 5,3.4 Font
  u: client 10,1.7 Browser
frames:
  - title: HTTP/2 mixes
    text: "The answers are cut into small frames, and sent over **one** connection, all mixed up. None has to wait for another to finish."
    links: ["s ~> a", "s ~> b", "s ~> c", "a -> u", "b -> u", "c -> u"]
  - title: A packet gets lost
    text: "It belonged to the picture. But TCP knows nothing about pictures. It only sees one stream, with a gap in it. So it holds back everything that comes after, the script and font too, which are complete."
    links: ["s -> a", "s ..> b: lost", "s -> c", "a ..> u: waits", "c ..> u: waits"]
    hot: [a, c]
  - title: HTTP/3 separates
    text: "QUIC knows the individual streams. Only the picture waits for its missing packet. The script and the font are handed over at once."
    links: ["s ~> a", "s ..> b: lost", "s ~> c", "a ~> u", "c ~> u"]
    hot: [b]
:::

HTTP/2 also **compresses headers**. With each request, browsers send the same cookies and the same user agent, often more than a kilobyte. Now only what's changed is sent.

One idea didn't catch on: **server push**, sending things without being asked. The server didn't know what the browser already had. Browsers have removed it again. What's used instead is `103 Early Hints`: "You'll need this in a moment, start fetching."

## HTTP/3: a new foundation

QUIC replaces TCP **and** TLS together, on top of UDP:

:::cards
title: What QUIC does better
items:
  - {front: "Starts faster", back: "Transport and encryption are negotiated in one go. One round trip instead of two, and with a server you know already, none."}
  - {front: "Streams on their own", back: "A lost packet only holds up the stream it belongs to."}
  - {front: "Survives a change of network", back: "A connection has its own ID, and isn't tied to the IP address. Go out of the house, from Wi-Fi to mobile, and the download goes on."}
  - {front: "Always encrypted", back: "Nearly the entire envelope as well. Devices in the middle can't meddle with it any more."}
:::

It has a price: more computing on the server, since the kernel and network cards have been optimised for TCP for thirty years. And some company networks block UDP. Browsers then fall back to HTTP/2 without a word. That's why you need both.

How does a browser find out that a server can do HTTP/3? It comes with HTTP/2 the first time, and the server replies with a header: `Alt-Svc: h3=":443"`. Or it's already in DNS, in an `HTTPS` record.

:::bars
title: "Round trips before the first request can be sent"
unit: ""
caption: "Without DNS. With 150 ms per round trip, the difference between the first and the third is 300 ms. That's noticeable."
items:
  - {label: "HTTP/1.1 or 2, TLS 1.2", value: 3}
  - {label: "HTTP/1.1 or 2, TLS 1.3", value: 2}
  - {label: HTTP/3, value: 1}
  - {label: "HTTP/3, known server", value: 0}
:::

## Which one where?

:::sort
prompt: Where does it bring the most?
buckets: [HTTP/3, HTTP/2, HTTP/1.1 is enough]
items:
  - {text: "Mobile users with a poor connection", into: HTTP/3, why: "Losses and changing networks are what it was made for."}
  - {text: "gRPC between services in one data centre", into: HTTP/2, why: "gRPC is built on it. There are hardly any losses there."}
  - {text: "A load balancer talking to an app next to it", into: HTTP/1.1 is enough, why: "With a connection pool and half a millisecond of distance, there's nothing to gain. Simple to debug too."}
  - {text: "A web page with 100 small files, via a CDN", into: HTTP/3, why: "The CDN offers it at the press of a button, and HTTP/2 for those who can't."}
:::

:::note
kind: tip
title: Look for yourself
text: |
  In the browser's developer tools, on the network tab, right-click on the headings and switch on "Protocol". It says `h2`, `h3` or `http/1.1`. On the command line: `curl -sI --http2 https://example.com | head -1`.
:::

## What you no longer do

- **Join everything into one file.** With one changed line, everyone has to load it all again. Medium-sized pieces are better.
- **Spread files over several domains.** Each domain costs a new connection.
- **Pictures as text in the CSS.** At best for very small ones.

What still applies: send less, cache more, and keep an eye on round trips. No protocol saves a page that loads eleven things one after the other because each only knows about the next.

:::quiz
questions:
  - q: "What does HTTP/3 solve that HTTP/2 couldn't?"
    options: ["Several requests over one connection", "Compressed headers", "That one lost packet holds up all the streams", "Encryption"]
    answer: 3
    why: HTTP/2 can do the others too. The blocking was in TCP, and that's why TCP had to go.
  - q: "Your gRPC clients all send to the same pod, though five are running. Why?"
    options: ["The connection stays open for a long time, and connections are balanced rather than requests", "gRPC only supports one server", "HTTP/2 forbids load balancers", "The pods are too slow"]
    answer: 1
    why: All the requests run over one connection. You need balancing at the level of requests.
:::

:::video
youtube_id: UMwQjFzTQXw
title: HTTP 1 Vs HTTP 2 Vs HTTP 3!
channel: ByteByteGo
minutes: 8
why: "The conveyor belts from the beginning, only drawn better."
:::

:::think
prompt: |
  On your monitoring, HTTP/3 looks **slower** on average than HTTP/2. Someone wants to switch it off. What do you check first?
answer: |
  **Who** is using it. HTTP/3 is used by modern browsers, a lot of them on mobiles, on poor connections, while HTTP/2 is also what's left over from fast office networks and data centres. You're comparing different people. A fair comparison: assign users at random to a group with and one without, and compare percentiles, by country and type of network. Probably little changes in the middle, and the slowest tenth gets better. The general lesson: when users choose for themselves which group they're in, the difference between the groups says little about the thing.
:::
