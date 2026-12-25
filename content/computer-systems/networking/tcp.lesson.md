---
title: How TCP keeps its promises
level: intermediate
minutes: 14
summary: Out of packets that get lost, TCP makes a stream in which nothing's missing. It takes a handshake, numbers, and a lot of politeness towards the network.
outcomes:
  - Explain the three-way handshake and what it costs
  - Tell flow control from congestion control
  - Interpret TIME_WAIT, CLOSE_WAIT and timeouts
key_points:
  - Before the first byte there's a round trip. So distance costs more than bandwidth.
  - Every byte is numbered and confirmed. What isn't confirmed is sent again.
  - The receiver's window protects the receiver. The congestion window protects the network.
  - A new connection starts slowly. That's why it pays to keep connections open.
references:
  - {kind: article, title: Building Blocks of TCP, url: "https://hpbn.co/building-blocks-of-tcp/", source: Ilya Grigorik, minutes: 29, why: "The best chapter on it, with calculations you can check."}
  - {kind: video, title: How TCP Works - The Handshake, url: "https://www.youtube.com/watch?v=HCHFX5O1IaQ", source: Chris Greer, minutes: 14, why: "The three packets, looked at in Wireshark."}
  - {kind: video, title: "TCP Congestion Control // Hands-On Deep Dive TCP Analysis with Wireshark", url: "https://www.youtube.com/watch?v=IRXP1vJ6-vM", source: Chris Greer, minutes: 16, why: "You see the window grow and shrink."}
  - {kind: article, title: Coping with the TCP TIME-WAIT state on busy Linux servers, url: "https://vincent.bernat.ch/en/blog/2014-tcp-time-wait-state-linux", source: Vincent Bernat, minutes: 16, why: "Which advice on the net you should not follow."}
interview:
  - q: Why does TCP need three packets to open a connection and not two?
    level: intermediate
    a: Both sides choose a starting number, and each has to know that the other has received it. With two packets, the server wouldn't know whether its number arrived, or whether the first packet was an old one that had been wandering about. The third confirms that.
  - q: A server has thousands of connections in CLOSE_WAIT. What does that tell you?
    level: advanced
    a: The other side has hung up, but our program hasn't closed its end. That's nearly always a bug in our own code, for example a response that's never closed in the error case. TIME_WAIT, by contrast, is normal, and is on the side that closed first. I look with ss -tnp for which program it is.
---
Two people on a bad phone line, one dictating a number. "Four seven." "Four seven, got it." "One nine." Silence. "Did you get the one nine?" "No, once more please."

That's tedious, but at the end the number's right. TCP does nothing different, only a few thousand times a second.

## Hello, can you hear me?

:::slides
title: The three-way handshake
nodes:
  c: client 0,1.4 Client
  s: server 9,1.4 Server
frames:
  - title: SYN
    text: "\"I'd like to talk. My numbering starts at 1000.\""
    links: ["c ~> s: SYN 1000"]
  - title: SYN-ACK
    text: "\"Gladly. I've got your 1000. Mine starts at 5000.\""
    links: ["s ~> c: SYN 5000, ACK 1001"]
  - title: ACK
    text: "\"I've got your 5000.\" Now both know that the line works in both directions. The first data may travel with this packet."
    links: ["c ~> s: ACK 5001 + data"]
:::

So before the first useful byte, there's a **round trip** (RTT). In the same city that's a few milliseconds. From India to the east coast of the USA it's around 200. No amount of bandwidth makes that shorter, since the speed of light doesn't negotiate.

I measured this with `curl`:

:::bars
title: "A first HTTPS request, step by step"
unit: " ms"
caption: "Measured from India to a nearby server of a CDN. The connection and encryption together take more than half the time, before a single byte of the page has been requested. On a connection that's already open, only the last bar is left."
items:
  - {label: DNS, value: 53}
  - {label: TCP handshake, value: 67}
  - {label: TLS handshake, value: 110}
  - {label: Question and answer, value: 74}
:::

That's why **keeping connections open** is the simplest optimisation in networking. HTTP clients have a pool for it. Use one client object for the whole program, and don't create a new one for each request.

## Numbers and receipts

Every byte has a number. The receiver confirms: "I've got everything up to 4000." If something's missing, it keeps repeating the last number that was complete. If the sender hears the same thing three times, it knows that one's been lost, and sends it again. If it hears nothing at all, it waits, and doubles the waiting time with each attempt.

The program notices nothing of this, apart from a pause. And that leads to a weakness: if packet 5 is missing, packets 6 to 50 wait in the operating system, although they arrived long ago. TCP hands them over only in order. This is called **head-of-line blocking**, and is one of the reasons for HTTP/3.

## Two brakes

:::compare
tabs:
  - label: Flow control
    text: |
      **Protects the receiver.** With every confirmation it says how much room it still has: "64 KB more, please." If the program doesn't read, the room fills up, the window goes to 0, and the sender stops.

      If you see a window of 0, the **program** on the receiving side is too slow.
  - label: Congestion control
    text: |
      **Protects the network.** Nobody tells the sender how much the line can take. So it feels its way forward: start small (about 14 KB), then double with every round trip. When something's lost, it slows down.

      Linux uses CUBIC by default. BBR, from Google, watches delay and throughput instead of waiting for loss.
:::

The slow start explains why a small page arrives in one go, and a large one doesn't. The first 14 KB come in the first round trip, 28 in the second, 56 in the third. With a new connection over a long distance, a file of 200 KB is therefore limited by round trips, and not by your fibre connection.

:::note
kind: insight
title: More bandwidth, same waiting
text: |
  From a certain point on, a faster line does nothing for small requests. Fewer round trips do: keep connections open, be nearer to the user (a CDN), and send less.
:::

## Saying goodbye

Each side closes its own direction: "I've finished" (FIN), "all right" (ACK), and the same the other way round. Two states turn up in every investigation:

:::cards
title: What ss shows you
items:
  - {front: "ESTABLISHED", back: "Connected. Everything's fine."}
  - {front: "SYN_SENT", back: "You're calling, and nobody's answering. Usually a firewall that silently throws packets away."}
  - {front: "TIME_WAIT", back: "Finished, waits for a minute in case stragglers arrive. Normal. Many thousands are a sign that somebody's opening a new connection for each request."}
  - {front: "CLOSE_WAIT", back: "The other side's hung up, and **your program** hasn't noticed. A bug in your code if they pile up."}
:::

:::sort
prompt: What does the message mean?
buckets: [Somebody answered, Nobody answered]
items:
  - {text: "Connection refused", into: Somebody answered, why: "The computer sent a RST back: nobody's listening on this port."}
  - {text: "Connection timed out", into: Nobody answered, why: "The SYN disappeared. A firewall, a wrong address, or the computer's off."}
  - {text: "Connection reset by peer", into: Somebody answered, why: "The other side broke off hard. The program crashed, or a proxy lost patience."}
:::

## Three settings that you should know

**Timeouts.** TCP itself is patient for up to a quarter of an hour. Your program needs its own: a short one for connecting (a second or two), a longer one for the answer. Many libraries have **none** by default.

**Keepalive.** If a connection is silent for long, load balancers and NAT routers forget it, often after a few minutes. Neither side finds out. The next request goes nowhere. Either send a sign of life regularly, or close idle connections before the others do.

**The queue at the entrance.** If your program accepts connections too slowly, they wait in a queue, and when that's full, the SYN is dropped. The client sees a delay of exactly one second, then three. If you see such round numbers, that's the operating system repeating it.

:::quiz
questions:
  - q: "Your service opens a new HTTPS connection for each request to an API 100 ms away. What helps most?"
    options: ["More bandwidth", "Larger packets", "Reusing connections", "UDP"]
    answer: 3
    why: It saves the round trips for TCP and TLS, at least 200 ms per request here.
  - q: "Many connections in CLOSE_WAIT on your server. What do you look for?"
    options: ["A place in your code that doesn't close connections", "A firewall", "Too little bandwidth", "An attack"]
    answer: 1
    why: The other side has already closed. Only your program can finish it.
  - q: "What does congestion control protect?"
    options: ["The receiver from too much data", "The data from being read", "The server from too many clients", "The network in between from overload"]
    answer: 4
    why: The receiver is protected by the window it announces itself. The network can't say anything, so the sender has to infer it from losses and delays.
:::

:::video
youtube_id: HCHFX5O1IaQ
title: How TCP Works - The Handshake
channel: Chris Greer
minutes: 14
why: "The three packets with all their fields. Afterwards, open Wireshark yourself, and look for them."
:::

:::think
prompt: |
  Copying a large file from Mumbai to Frankfurt runs at 4 MB/s, although both have a gigabit line. The round trip takes 120 ms. What could be the reason?
answer: |
  With TCP there's never more under way than the window allows. Throughput is at most **window ÷ round trip**. 4 MB/s × 0.12 s is about 480 KB. So the window's probably stuck at about half a megabyte. For a gigabit (125 MB/s) you'd need 15 MB in flight. Either the operating system's buffers are too small, or the program limits them, or there's a little loss that keeps making the window smaller. Test: if two copies in parallel together reach 8 MB/s, it's the window. That's exactly why download tools use several connections.
:::
