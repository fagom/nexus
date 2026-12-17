## 1
### Start by posting a letter

You want to send a contract to a company in another city. Think about how many separate problems get solved before a person there reads it:

- **Getting it to the right building.** That needs a street address.
- **Getting it to the right person inside.** The building has hundreds of people, so you need a name or a desk number.
- **Making sure it arrived, all of it.** You use registered post, and resend if there is no receipt.
- **Making sure nobody read it on the way.** You seal it in a tamper-proof envelope.
- **Making sure they know what to do with it.** You write it in a language they read: "Please sign page 3 and return."

These are five *different* problems, solved by different people who do not need to know about each other. The postman does not care what the contract says.

Networking is built exactly this way. Each problem has its own protocol, and they are stacked on top of each other.

### The same five problems, with their real names

| Problem | Solved by | In the letter analogy |
|---|---|---|
| What is the address of `bank.example`? | **DNS** | Looking the company up in a directory |
| Get bytes to the right **machine** | **IP** | The street address |
| Get bytes to the right **program** on it, reliably or not | **TCP** or **UDP** | The desk number, and registered or ordinary post |
| Stop anyone reading or altering them | **TLS** | The sealed envelope |
| Say what we actually want | **HTTP** | The words in the letter |

### Follow one request down the stack and back up

Your app wants to fetch a user's balance. It writes:

```
GET /balance HTTP/1.1
Host: bank.example
```

1. **HTTP** produced that text: the meaning.
2. **TLS** encrypts it into bytes that look like noise.
3. **TCP** cuts the bytes into numbered pieces and stamps each with a **port**, 443, which means "the web server program on that machine".
4. **IP** puts each piece in a packet labelled with the destination address, `203.0.113.7`.
5. Routers across the internet pass the packets along, looking **only** at the IP label.

On the other side it happens in reverse: IP delivers to the machine, TCP reassembles in order and hands to the program on port 443, TLS decrypts, and the web server sees `GET /balance`.

### Why build it in layers?

Because each layer can change without the others noticing. When you move from Wi-Fi to a cable, nothing about HTTP changes. When the web moved from unencrypted to encrypted, TLS was slotted in and IP did not care. This idea, **a thin agreement between layers so each side can evolve alone**, is the same idea behind good API design, and it is worth recognising.

### What you actually need for interviews

You will almost never be asked to recite seven layers of anything. You will be asked questions like:

- *Should this use TCP or UDP?*
- *Why is the first request slow and the second fast?*
- *Why do we get slowdowns for mobile users only?*
- *How does the server push a message to the client?*

Each of the next steps answers one of those.

### Reading the diagram

One HTTPS request, shown as the stack of agreements it relies on. At the top is a round-trip time of 40 ms. Keep that number in mind: for the rest of the lesson, **the price of almost everything is "how many round trips does it need?"**

> **New words**
> - **Protocol:** an agreed set of rules for how two programs talk.
> - **IP (Internet Protocol):** addresses machines and routes packets between them.
> - **Packet:** a small chunk of data with a destination address on it.
> - **Port:** a number that identifies which program on a machine the data is for. Web servers usually listen on 443 for HTTPS.
> - **Router:** a device that forwards packets one hop closer to their destination.
> - **Round-trip time (RTT):** how long it takes for a message to go there and a reply to come back.

### Check yourself

**1. A server machine runs both a website and a database, on one IP address. How does incoming data reach the right one?**
By port. IP gets it to the machine, and the port number, such as 443 or 5432, gets it to the program.

**2. You switch from home Wi-Fi to an ethernet cable. Does your web app need any code changes?**
No. That change is below IP, and the layers above do not know about it.

## 2
### Two ways to send a message

The network underneath is unreliable. Packets get dropped when a router is busy, and they can arrive out of order because they took different routes. You have two choices about what to do with that.

### TCP: registered post

TCP promises that **everything you send arrives, once, in order.** It keeps that promise with a simple routine:

1. Number every piece: 1, 2, 3, 4.
2. The receiver replies "got up to 2".
3. If no confirmation arrives for 3 in time, **send 3 again.**
4. The receiver holds back anything that arrives early, and hands data to your program strictly in order.

It also watches for signs that the network is congested and slows itself down, which is why your download does not wreck the connection for everybody else.

This is what you want for a web page, a file, a database query or a payment. A file with a hole in the middle is not a file.

### UDP: shouting across the room

UDP does almost nothing. You hand it a message, it sends it. **No handshake, no numbering, no confirmations, no resending.** It may arrive, it may not, and you will not be told.

That sounds useless until you think about a video call.

### The example that makes it click

You are on a call. Your friend says "I'll *meet* you at six". The packet carrying "meet" is lost.

**With TCP:** TCP notices, asks for it again, and refuses to play "you at six" until "meet" has arrived, because it promised order. The resend takes 200 ms. **The call freezes for 200 ms**, then plays everything late. Do that every few seconds and the conversation is unbearable.

**With UDP:** "meet" is simply missing. You hear a tiny click. The next packet plays on time. You probably understood the sentence.

The rule that falls out: **if late data is worthless, you do not want something that delays everything in order to deliver it.**

### Head-of-line blocking

The freezing above has a name, and it will come back twice more in this lesson, so it is worth pinning down.

Picture a single-lane road. The car at the front breaks down. The ten cars behind it are fine, their engines work, and **none of them can move.** That is head-of-line blocking: one delayed item at the front holds up everything behind it, even though those items are ready.

In TCP, if packet 3 is lost, packets 4 to 40 can be sitting in the receiver's memory, complete and correct, and your program sees none of them until 3 is resent.

### Choosing

| You are building | Use | Because |
|---|---|---|
| A REST API | TCP | Half a JSON document is useless |
| File upload | TCP | Every byte matters |
| Voice or video call | UDP | Late is worse than missing |
| Positions of players in a shooter game | UDP | The next update replaces this one in 30 ms anyway |
| DNS lookups | UDP, mostly | One small question, one small answer. If it is lost, just ask again. |
| Chat messages | TCP | A lost message is a bug |
| Netflix | TCP (or QUIC) | It buffers many seconds ahead, so a resend has time to happen |

That last row is the good test of whether it has clicked. Netflix is video, but it is **not live**. The player is thirty seconds ahead of what you are watching, so waiting for a resend costs nothing.

### Reading the diagram

The top pair is TCP: notice the three messages, SYN, SYN-ACK, ACK, before any data can flow. That is the handshake, one round trip, 40 ms here. The bottom pair is UDP: datagrams just go.

### What an interviewer will push on

*"Could you build reliability on top of UDP?"* Yes, and people do, when they want to choose *which* things are reliable. A game might resend "you picked up the key" and never resend "you were at position 4,7 a second ago". QUIC, which HTTP/3 runs on, is a general-purpose version of this idea.

> **New words**
> - **TCP:** a protocol that provides a reliable, ordered stream of bytes, at the cost of a handshake and possible waiting.
> - **UDP:** a protocol that sends individual messages with no guarantees and no setup.
> - **Datagram:** one self-contained UDP message.
> - **SYN / ACK:** short for synchronise and acknowledge. The message types in TCP's opening handshake.
> - **Head-of-line blocking:** items that are ready being held up by a delayed item in front of them.
> - **Congestion control:** slowing down sending when the network shows signs of being full.

### Check yourself

**1. You are building live location sharing: a friend's dot moves on a map, updated twice a second. TCP or UDP, in principle?**
UDP fits: a lost position is replaced half a second later, and waiting to redeliver an old one is pointless. (In a browser you would likely use a WebSocket over TCP for practical reasons, and it is fine to say so.)

**2. Packets 1, 2, 4, 5 have arrived over TCP and 3 has not. What can your program read?**
Only 1 and 2. 4 and 5 are held back until 3 arrives, to keep the order.

## 3
### The problem

You are in an airport on free Wi-Fi, logging in to your bank. Without encryption, two things could happen:

1. **Somebody reads it.** Your password crosses the network as plain text, and anyone on that Wi-Fi with the right tool sees it.
2. **Somebody pretends to be the bank.** The Wi-Fi router answers in the bank's place, shows you a perfect copy of the login page, and collects your password.

TLS has to solve both. Encryption alone only solves the first: a beautifully encrypted conversation with a thief is not an improvement.

### How it solves them, in one round trip

With TLS 1.3, the current version:

1. **You send:** "Hello. Here are the ciphers I support, and my half of a key."
2. **The server replies:** "Hello. Here is my half of the key, my certificate, and a signature proving I own that certificate."
3. **You check** the certificate: is it for `bank.example`, is it in date, and was it signed by an authority my browser already trusts?
4. **Both sides combine the two halves** into the same secret key, which someone who watched both messages still cannot work out. Everything from here is encrypted.

Point 3 is what defeats the fake bank. It can copy the bank's certificate, which is public, but it does not have the private key needed to produce the signature.

### Now price it

Each step that needs an answer before the next can start costs a round trip. A fresh HTTPS request over TCP:

| Step | Round trips | At 40 ms RTT | At 150 ms RTT (across an ocean) |
|---|---|---|---|
| TCP handshake | 1 | 40 ms | 150 ms |
| TLS 1.3 handshake | 1 | 40 ms | 150 ms |
| The request and the start of the response | 1 | 40 ms | 150 ms |
| **Total before you see a byte** | **3** | **120 ms** | **450 ms** |

And that assumes the server took no time at all to think. For the user across the ocean, **nearly half a second has gone before your code has run.**

### The fixes, in order of how much you should care

**1. Reuse the connection.** The handshakes are per connection, not per request. The second request on the same connection pays 1 round trip instead of 3. This is the big one, and it is why the first click on a site is slower than the rest.

The same applies between your own services, where it is easy to get wrong:

```python
# Slow: a new connection, and both
# handshakes, on every single call.
for order in orders:
    requests.get(url + order.id)

# Fast: one connection, reused.
with requests.Session() as s:
    for order in orders:
        s.get(url + order.id)
```

**2. End TLS closer to the user.** A CDN or edge server 10 ms away can do the handshake at 10 ms per round trip, and keep its own long-lived connection to your servers.

**3. Resume a previous session.** If a client has talked to this server recently, both sides can skip part of the handshake. TLS 1.3 even allows **0-RTT**, where the client sends its request along with its first message.

### The catch with 0-RTT

An attacker who records that first message can **send it again later**, and the server may process it a second time. That is called a replay attack. For `GET /homepage` it is harmless. For `POST /transfer?amount=5000` it is a disaster. So 0-RTT is only appropriate for requests that are safe to repeat. This is a good detail to have ready.

### Where TLS ends matters

In most real systems, TLS is decrypted at the load balancer, and the hop from there to your service is a separate connection. Whether that internal hop is also encrypted is a decision. Companies with strict requirements use **mutual TLS** internally, where both sides present certificates, so a service can verify *which other service* is calling it.

### Reading the diagram

Browser on the left, server on the right, and the link is labelled with both costs: one round trip for TCP, one for TLS. **Setup** at the top has gone from 40 ms to 80 ms.

### What an interviewer will push on

*"Our service makes 500 calls a second to a partner API and p99 is terrible, though their processing time is 15 ms. Where do you look?"* At whether connections are being reused. If each call opens a new one, each pays two or more round trips of handshake, plus the CPU cost of the cryptography. A connection pool with keep-alive is often the whole fix.

> **New words**
> - **TLS:** Transport Layer Security. Encrypts a connection and verifies the server's identity.
> - **Certificate:** a document that binds a domain name to a public key, signed by a trusted authority.
> - **Private key:** the secret that only the real owner of the certificate has.
> - **Session resumption:** reusing secrets from an earlier connection to shorten a new handshake.
> - **Replay attack:** capturing a valid message and sending it again to make something happen twice.
> - **Mutual TLS (mTLS):** TLS in which the client presents a certificate too, so each side verifies the other.

### Check yourself

**1. A user's RTT is 100 ms. How long before the first byte of a response on a new HTTPS connection, and on a reused one? Ignore server time.**
New: 300 ms. Reused: 100 ms.

**2. Why not enable 0-RTT for your payments endpoint?**
0-RTT data can be replayed. A replayed payment request could charge someone twice.

## 4
### One counter, one clerk

Imagine a post office counter. You may hand the clerk one request, and you must wait for it to be completely finished before you hand over the next. You have 80 errands.

That is HTTP/1.1. **One connection carries one request at a time.** Request, wait for the whole response, then the next request.

### Now load a real page

A product page needs its HTML and then 80 more files: images, scripts, styles, fonts. Say the round trip is 40 ms and each file is small.

**On one connection, in sequence:** 80 files × 40 ms = **3.2 seconds**, almost all of it spent waiting for messages to travel. The network is idle most of the time.

**So browsers cheat.** They open up to **6 connections** to the same site and use them in parallel. 80 files over 6 counters is about 14 rounds: roughly **560 ms.** Much better.

### But the cheat has a price

Each of those six connections is a real connection, and needs its own handshakes:

- 1 connection: 80 ms of TCP and TLS setup
- **6 connections: 6 × 80 ms = 480 ms of setup work**, the figure at the top of this step

They happen in parallel, so the user does not wait 480 ms, but the server does six times the cryptography, holds six times the connections, and each new connection starts in TCP's cautious slow-start mode.

With a million users online, "six connections per user instead of one" is a capacity planning problem.

### And head-of-line blocking is back

Remember the broken-down car. Suppose one of the files on connection 3 is a slow one: a report that takes the server 2 seconds to produce.

Everything queued behind it **on that connection** waits 2 seconds, including a 1 KB icon that the server could have returned instantly. This is head-of-line blocking again, one layer up: this time it is caused by HTTP, not TCP.

### The workarounds people invented

It is worth knowing these, because you will still see them in older codebases, and they make no sense until you know what problem they were for:

- **Sprite sheets:** gluing 50 icons into one big image, so they cost one request.
- **Bundling:** concatenating 30 JavaScript files into one.
- **Domain sharding:** serving assets from `img1.shop.com`, `img2.shop.com`, so the browser would open 6 connections to *each*.
- **Inlining:** pasting small images directly into the HTML.

Every one of them is a way of saying "requests are expensive, so make fewer".

### "Didn't HTTP/1.1 have pipelining?"

On paper, yes: you could send several requests without waiting. But the responses still had to come back **in the same order**, so a slow first response blocked the rest anyway, and enough proxies handled it badly that browsers never turned it on. It is a nice answer if it comes up.

### When HTTP/1.1 is completely fine

A service that makes one call to another service and gets one JSON response does not suffer from any of this, provided it keeps a pool of open connections. The pain is specifically about **many requests at once to the same server**, which is what a web page is.

### Reading the diagram

Several parallel arrows from the browser to the server: those are separate connections. **Setup** at the top has jumped to 480 ms, which is six lots of the 80 ms from the previous step.

### What an interviewer will push on

*"A dashboard makes 30 API calls when it opens and feels slow, though each call takes 20 ms on the server."* With 6 connections, those 30 calls run in about 5 waves, each at least one round trip. Options: use HTTP/2 so they all go at once, combine them into one endpoint that returns what the screen needs, or load only what is visible first.

> **New words**
> - **HTTP/1.1:** the long-standing version of HTTP, which handles one request at a time per connection.
> - **Asset:** a file a page needs, such as an image, script or stylesheet.
> - **Pipelining:** sending several requests on a connection before the earlier responses have arrived.
> - **Bundling:** combining many files into fewer, larger ones.

### Check yourself

**1. A page needs 60 small files, RTT is 50 ms, and the browser uses 6 connections that are already open. Roughly how long?**
60 / 6 = 10 waves, about 500 ms.

**2. On one connection, a request for a 3-second report is followed by a request for a tiny icon. When does the icon arrive?**
After more than 3 seconds. It is stuck behind the report, which is head-of-line blocking.

## 5
### HTTP/2: many conversations on one line

The fix for "one request at a time" is delightfully simple. **Give every request a number, and chop the responses into small labelled pieces.**

Now the browser can send all 80 requests at once, down one connection. The server replies with pieces in whatever order they are ready:

```
← [stream 7: icon, all of it]
← [stream 3: report, piece 1]
← [stream 9: font, piece 1]
← [stream 9: font, piece 2, done]
← [stream 3: report, piece 2]
```

The icon does not wait for the report. Each request-and-response is called a **stream**, and interleaving them is called **multiplexing**.

One connection, one set of handshakes, 80 requests in flight. Sprite sheets and domain sharding stopped being necessary. HTTP/2 also compresses headers, which helps because the same long cookie used to be resent in full with every single request.

### But one problem moved down a floor

HTTP/2 still runs on TCP. And TCP, remember, promises to deliver **all bytes in order**. TCP does not know there are 80 independent streams inside. It sees one long stream of bytes.

So: a single packet is lost, and that packet happened to contain a piece of the font. TCP holds back **everything behind it**, including complete pieces of the icon, the report and 77 other responses, until the resend arrives.

On office fibre, you will never notice. On a phone on a train losing 2% of its packets, **every lost packet freezes all 80 requests.** In bad conditions HTTP/2 on one connection can be worse than HTTP/1.1 on six.

So we have now seen head-of-line blocking three times: in TCP, in HTTP/1.1, and in TCP again underneath HTTP/2.

### HTTP/3: fix it at the bottom

If the problem is that TCP insists on one ordered stream, **stop using TCP.**

HTTP/3 runs on a protocol called **QUIC**, which is built on top of UDP. QUIC does the things TCP does, numbering, acknowledging, resending, controlling congestion, but it does them **per stream**. A lost packet belonging to the font holds up the font. The icon is delivered.

Building it fresh allowed two more wins:

- **The handshakes are merged.** QUIC sets up the connection and the encryption in the same exchange: **1 round trip instead of 2.** At 40 ms RTT, setup drops from 80 ms to 40.
- **Connections survive a change of network.** A TCP connection is identified partly by your IP address, so when your phone moves from Wi-Fi to mobile data, every connection breaks. QUIC identifies the connection by an ID instead, so it carries on.

### All three, side by side

| | HTTP/1.1 | HTTP/2 | HTTP/3 |
|---|---|---|---|
| Runs on | TCP | TCP | QUIC, over UDP |
| Requests at once per connection | 1 | Many | Many |
| Round trips to set up, with TLS 1.3 | 2 | 2 | 1 |
| A slow response blocks others? | Yes | No | No |
| A lost packet blocks others? | On that connection | **All of them** | Only its own stream |
| Survives Wi-Fi → mobile data? | No | No | Yes |

### So should everything be HTTP/3?

No, and being measured about it is the senior answer.

- **Between your own services in a data centre**, packet loss is tiny and round trips are under a millisecond, so HTTP/3's advantages nearly vanish. HTTP/2 is excellent there, and it is what **gRPC** uses.
- **For users on mobile networks**, far away, HTTP/3 helps most.
- **Some networks block or throttle UDP**, so clients must be able to fall back to HTTP/2.
- In practice you often get HTTP/3 by **turning it on at your CDN**, without changing your servers at all.

### Reading the diagram

One connection between browser and server, carrying many streams. **Setup** has fallen from 480 ms across six connections to 40 ms for one QUIC connection.

### What an interviewer will push on

*"We moved to HTTP/2 and desktop got faster, but mobile p95 got worse. Explain."* All requests now share one TCP connection, so one lost packet stalls all of them, and mobile networks lose far more packets. Before HTTP/2, a loss only stalled one of six connections. HTTP/3 addresses exactly this.

> **New words**
> - **HTTP/2:** a version of HTTP that multiplexes many requests over one TCP connection.
> - **Stream:** one request and its response, inside a shared connection.
> - **Multiplexing:** interleaving several independent conversations over one connection.
> - **QUIC:** a transport protocol built on UDP, with reliability handled per stream and TLS built in.
> - **HTTP/3:** HTTP running over QUIC.
> - **gRPC:** a framework for calls between services, which runs over HTTP/2.

### Check yourself

**1. On HTTP/2, the server takes 4 seconds to produce one response. Do the other 20 requests on the connection wait?**
No. A slow response does not block other streams. A lost packet would.

**2. A rider's app drops its connection every time the phone switches between cell and Wi-Fi. Which of the three versions helps, and why?**
HTTP/3. QUIC identifies the connection by an ID and not by IP address, so it survives the change.

## 6
### The problem: HTTP only answers

Everything so far has the same shape. The client asks, the server answers. **The server cannot speak first.**

Now build chat. Priya sends you a message. It arrives at the server. You are sitting there with the app open. How does it get to you? The server has something for you, and no way to say so, because you have not asked anything.

There are four standard answers. They are best understood in the order you would invent them.

### Attempt 1: polling

Just ask, over and over.

```javascript
setInterval(async () => {
  const msgs = await fetch("/messages");
  show(await msgs.json());
}, 3000);
```

It works, and it is bad in two directions at once. A message takes **up to 3 seconds** to appear. And with a million users asking every 3 seconds, you serve **333,000 requests a second**, nearly all of which answer "no, nothing".

Poll faster and the delay improves and the waste explodes. Poll slower and the reverse.

### Attempt 2: long polling

Change one thing: **when there is nothing new, the server does not answer yet.** It holds the request open. It is like asking "any post for me?" and the clerk saying nothing until a letter actually comes in.

The moment Priya's message arrives, the server responds to your waiting request. You display it and immediately ask again. Messages are now near-instant and there are no empty answers. The cost is that every user has a request hanging open.

### Attempt 3: Server-Sent Events

Why end the response at all? With SSE, the client makes one request and the server **keeps writing to the response for as long as it likes**, one event at a time.

```javascript
const events = new EventSource("/messages");
events.onmessage = (e) => show(e.data);
```

This is ordinary HTTP, the browser reconnects automatically if it drops, and it is very simple. The limitation is in the name: **server to client only.** That is perfect for live scores, notifications, a progress bar, or the words of an AI reply appearing as they are generated.

### Attempt 4: WebSockets

If both sides need to talk at any moment, open a WebSocket. It begins life as an HTTP request that says "can we switch protocols?", and after the server agrees, the same connection becomes **a two-way pipe for messages.** Either side sends whenever it wants, with very little overhead per message.

This fits chat, multiplayer games and collaborative editing.

### Choosing

| | Delay | Direction | Effort | Good for |
|---|---|---|---|---|
| Polling | Up to the interval | Client asks | Trivial | "Is my export ready?" checked every 10 s |
| Long polling | Near-instant | Server replies when ready | Moderate | A fallback where the others are blocked |
| SSE | Near-instant | Server → client | Low | Notifications, live scores, AI token streams |
| WebSocket | Near-instant | Both ways | Higher | Chat, games, shared editing |

A good default for interviews: **use the simplest one that meets the requirement.** If only the server needs to push, say SSE and explain why you do not need a WebSocket.

### The part that makes it a system design problem

Choosing the protocol is the easy half. **All three of the last options mean connections that stay open for hours**, and that changes how you build the backend.

- **Capacity is counted differently.** A normal API server is sized by requests per second. A chat server is sized by *how many connections it can hold*, mostly a memory question. At 20 KB per connection, a million connections is 20 GB, before anyone says anything.
- **You need to know where each user is connected.** Priya's message arrives at server 4. You are connected to server 17. Something has to route it across, typically a shared pub/sub system that server 17 subscribes to.
- **Deploys become events.** Restart a server holding 100,000 connections and 100,000 clients reconnect in the same second, a stampede. So you drain servers gradually and have clients wait a random moment before reconnecting.
- **Connections die silently.** A phone goes into a tunnel and no goodbye is sent. Both sides send periodic heartbeats to notice.
- **Messages are missed during a disconnect.** On reconnect, the client says "I last saw message 8,812" and the server sends what came after. The WebSocket does not do this for you.

### Reading the diagram

The app holds a WebSocket to a gateway, which is a layer of servers whose only job is to hold open connections, a million of them. Behind it sits the chat service, which pushes messages out through the gateway. Separating "holding connections" from "business logic" lets you deploy the logic all day without disconnecting anyone.

### What an interviewer will push on

*"You chose WebSockets. A user's phone was in a tunnel for two minutes. What do they see when they come out?"* If your answer is only "the socket reconnects", they see a gap in the conversation. The full answer: messages are stored with increasing ids, the client reconnects and asks for everything after the last id it saw, and it ignores any it already has.

> **New words**
> - **Polling:** the client asking the server repeatedly whether anything is new.
> - **Long polling:** polling in which the server holds the request open until it has something to say.
> - **Server-Sent Events (SSE):** a long-lived HTTP response through which the server sends a series of events.
> - **WebSocket:** a long-lived, two-way message connection, started from an HTTP request.
> - **Pub/sub:** publish/subscribe. Senders publish to a topic and every subscriber to that topic receives the message.
> - **Heartbeat:** a small periodic message whose only purpose is to show the connection is still alive.
> - **Draining:** moving connections off a server gradually before shutting it down.

### Check yourself

**1. You are showing the text of an AI answer word by word as it is generated. SSE or WebSocket?**
SSE. Data flows one way, from server to client, and SSE is simpler.

**2. 500,000 users poll an endpoint every 5 seconds, and new data appears about once an hour. What is wrong?**
That is 100,000 requests a second to deliver roughly one update per user per hour. Almost all of it is waste. Push the update with SSE, or at the very least poll far less often.

**3. A deploy of your WebSocket servers takes down the database every time. Suggest why.**
All the clients disconnect and reconnect at once, and each reconnect loads state from the database. Drain servers gradually and have clients reconnect after a random delay.
