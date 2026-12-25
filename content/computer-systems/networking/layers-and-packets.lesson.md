---
title: Envelopes within envelopes
level: beginner
minutes: 11
summary: A network carries small packets and promises very little. Everything reliable is built on top, layer by layer, and each one only needs to know its neighbours.
outcomes:
  - Follow a request down through the layers and up again on the other side
  - Say which layer an address, a port and a URL belong to
  - Explain why a large file is cut into packets
key_points:
  - Each layer puts its own envelope round what it gets from above.
  - IP finds the computer. The port finds the program.
  - Packets can get lost, overtake each other or arrive twice. IP doesn't mind.
  - Usually about 1,500 bytes fit into a packet. Larger things are divided up.
references:
  - {kind: video, title: What is OSI Model | Real World Examples, url: "https://www.youtube.com/watch?v=0y6FtKsg6J4", source: ByteByteGo, minutes: 5, why: "The layers in five minutes, with a real request."}
  - {kind: article, title: High Performance Browser Networking, url: "https://hpbn.co/", source: Ilya Grigorik, why: "A whole book, free to read, and the best on networks for web developers. Some details are dated, but the foundations aren't."}
  - {kind: article, title: Beej's Guide to Network Programming, url: "https://beej.us/guide/bgnet/", source: Brian Hall, why: "If you'd like to see it in C, with plenty of humour."}
interview:
  - q: What's the difference between a MAC address, an IP address and a port?
    level: beginner
    a: The MAC address names a network card and is only valid within the local network. The IP address names a computer across networks, and routers use it to find the way. The port names the program on that computer. On the way, the MAC addresses change at every hop, while the destination IP stays the same, apart from NAT.
  - q: Why does the Internet use packets, and not a fixed line for each connection as telephones once did?
    level: intermediate
    a: Because lines can then be shared. Someone who's just reading a page needs no capacity, and others can use it. If a route fails, packets take another. In return, nobody guarantees order, delay or arrival, so TCP or QUIC look after that at the ends.
---
You want to send a 300-page book to a friend, but the post only accepts postcards. So you write one page on each, number them and put them in the letter box. A few get lost. Some arrive in the wrong order. Your friend sorts them and writes: "Page 17 is missing."

That's the Internet. Honestly, that's nearly all of it.

## Four layers

There's a famous model with seven layers. In practice four are enough:

| Layer | Its question | Examples | Its address |
|---|---|---|---|
| Application | What do we say to each other? | HTTP, DNS, SSH | URL, name |
| Transport | Which program? Did it all arrive? | TCP, UDP, QUIC | Port |
| Internet | Which computer, and which way? | IP | IP address |
| Link | How do I reach the next device? | Ethernet, Wi-Fi | MAC address |

When people talk about a "layer 7 load balancer", they're counting in the seven-layer model. 7 means that it understands HTTP. 4 means that it only looks at addresses and ports.

:::slides
title: A request gets packed
nodes:
  h: doc 0,1.4 HTTP | GET /tea
  t: doc 3.4,1.4 + TCP | port 443
  i: doc 6.8,1.4 + IP | 203.0.113.7
  e: doc 10.2,1.4 + Ethernet | next device
  w: gateway 13.6,1.4 Router
frames:
  - title: What you want to say
    text: "Your browser writes a text: \"GET /tea\". It has no idea how that gets to its destination."
    hot: [h]
  - title: To which program?
    text: "TCP puts it in an envelope with two ports and a number, so that nothing's missing and nothing's in the wrong order."
    links: ["h ~> t"]
  - title: To which computer?
    text: "IP puts another round it, with the sender's address and the recipient's."
    links: ["h -> t", "t ~> i"]
  - title: To the next device
    text: "Ethernet or Wi-Fi puts on the last one. It only says: to the router over there."
    links: ["h -> t", "t -> i", "i ~> e"]
  - title: The router
    text: "It throws the outer envelope away, reads the IP address, chooses the next step and puts on a new outer one. It doesn't need to open the rest. That's repeated ten or fifteen times."
    links: ["e ~> w"]
    hot: [w]
:::

That's the beauty of it: a router needn't know anything about web pages. And when a new protocol such as HTTP/3 comes along, no router in the world has to be changed.

## Two addresses, two jobs

**IP finds the building, and the port finds the flat.** On one server there may be a web server at 443, SSH at 22 and a database at 5432. Your own side has a port as well, a random one with a high number. A TCP connection is recognised by all four values together: both addresses and both ports. That's why you can have ten tabs open on the same page.

:::sort
prompt: Which layer is it about?
buckets: [Application, Transport, Internet, Link]
items:
  - {text: "\"404 Not Found\"", into: Application, why: "The web server has understood the question, and has an answer."}
  - {text: "\"Connection refused\"", into: Transport, why: "The computer was reached, but no program's listening at that port."}
  - {text: "\"No route to host\"", into: Internet, why: "Nobody knows the way there."}
  - {text: "The Wi-Fi keeps dropping out", into: Link, why: "The very first step to the router isn't working."}
:::

This assignment is the most useful thing in this lesson. An error message nearly always tells you how **far** you got.

## Why so small?

A packet on Ethernet holds at most **1,500 bytes** (the MTU). A photo of 3 MB is therefore about 2,000 packets. Why not a single large one? Because everybody's sharing the line. If yours took a whole second, your neighbour's telephone call would stop for a second. And if one byte is damaged, only one small packet has to be sent again.

:::bars
title: "What's in a full packet"
unit: " bytes"
caption: "With IPv4 and TCP without options: 40 bytes of envelope for 1,460 of content. With very many tiny messages, the ratio's reversed. A single key press in SSH travels with far more envelope than letter."
items:
  - {label: Content, value: 1460}
  - {label: TCP envelope, value: 20}
  - {label: IP envelope, value: 20}
:::

In tunnels and VPNs another envelope is added, and then less fits. If the sizes don't match, there's a wonderfully strange error: small requests work, and large ones hang. Think of "MTU" when you see that.

## IP promises nothing

:::cards
title: What can happen to a packet
items:
  - {front: "It gets lost", back: "A router's queue is full, so it throws it away. That isn't a fault. It's the normal signal for \"too much\"."}
  - {front: "It's overtaken", back: "The next one takes another route and is there first."}
  - {front: "It arrives twice", back: "Someone thought that it was lost, and sent it again."}
  - {front: "It's too late", back: "It arrives, but the video frame it belonged to was shown long ago."}
:::

For the first three, there's **TCP**: number, confirm, send again, sort. For the fourth, TCP is the wrong answer, and so video calls use **UDP**: send it and forget it. What's missing is missing.

:::quiz
questions:
  - q: "What does a router look at to find the way?"
    options: ["The port", "The URL", "The destination's IP address", "The sender's MAC address"]
    answer: 3
    why: Ports and URLs are further inside. They only concern the end points, and devices that look inside on purpose, such as firewalls and load balancers.
  - q: "A web page answers with 500. What do you know about the network?"
    options: ["It's working, right up to the program", "The router's overloaded", "The port is closed", "Packets are getting lost"]
    answer: 1
    why: 500 is an answer from the application. Everything below it has done its job.
:::

:::video
youtube_id: 0y6FtKsg6J4
title: What is OSI Model | Real World Examples
channel: ByteByteGo
minutes: 5
why: "The same way through the envelopes, animated, with all seven layers."
:::

:::think
prompt: |
  A colleague says: "TCP makes sure that my message has arrived at the other program." Is that right?
answer: |
  Not quite, and the difference costs people money. TCP confirms that the bytes have arrived **in the other computer's operating system**. Whether the program has read them, processed them or crashed just before, TCP doesn't know. If you want to know whether an order was accepted, you need an answer from the program itself: a `200 OK`, a message ID. And if that doesn't come, you don't know whether the question or the answer was lost. You'll meet this problem again in every distributed system, and the cure is to make repeating harmless.
:::
