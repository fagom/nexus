## 1
### The numbers first

A cricket final is streaming live. Down the side of the video, comments scroll:

```
┌──────────────────┐
│ Rohit!!!!        │
│ what a shot      │
│ 🔥🔥🔥            │
│ come on india    │
│ umpire is blind  │
└──────────────────┘
```

A chat room. You have designed a chat system before. **Do the multiplication before deciding that you know how to build this one.**

```
people watching               2,000,000
comments posted per second        5,000     (in a big moment)

if every viewer gets every comment:
  2,000,000 × 5,000  =  10,000,000,000 deliveries per second
```

**Ten billion messages a second.** At 100 bytes each, that is a terabyte a second of text, about 8 terabits. No reasonable amount of hardware makes that a sensible thing to do.

### Now look at the other end

Forget the servers for a moment and think about the person on the sofa. **How fast can a human read?**

Perhaps four or five short comments a second, if they do nothing else, and they are trying to watch cricket. At 5,000 a second, the comment panel would replace its entire contents **hundreds of times between one frame of the video and the next.** It would be a grey blur.

So the second number is:

```
what a viewer can use        ~5 comments per second
what "deliver all" sends     5,000 comments per second
```

**99.9% of that traffic would be spent delivering text that cannot be read.**

This is the most important realisation in the problem, and it changes the requirement. **We do not need to deliver every comment to every viewer. We need to deliver a readable, lively selection to each of them.** Get an interviewer to agree to that in the first five minutes and the rest of the design becomes possible.

### How this differs from group chat

It is worth being precise, since the two look alike:

| | WhatsApp group | **Live comments** |
|---|---|---|
| Members | Tens or hundreds | **Millions** |
| Must everyone get every message? | **Yes.** A missed message is a bug | **No.** A sample is fine |
| Order | Matters | Roughly is fine |
| History | For years | The last minute is nearly all that matters |
| Offline delivery | **Required** | **Meaningless.** If you weren't watching, it's gone |
| Lifetime | Indefinite | The length of the match |

Almost every hard guarantee from the chat system lesson can be dropped. **What is left is pure fan-out, at enormous scale, with permission to lose things.**

### Requirements

- **Latency**: a comment appears for others within a second or two, while the wicket is still exciting
- **Your own comment appears for you immediately.** People notice this more than anything else
- **Moderated**: abuse must not be broadcast to two million screens
- **Degrades**: in the biggest second of the year, it gets less detailed. **It does not fall over**, and above all it does not take the video down with it

### The problems, in order

| Problem | Step |
|---|---|
| Accepting a comment safely | 2 |
| Holding two million open connections | 3 |
| Getting one comment to all of them without one machine doing it | 4 |
| **The ten billion** | 5 |
| A viewer on a bad connection | 6 |
| A server with 50,000 viewers on it dies | 7 |
| The last over | 8 |

### Reading the diagram

Two boxes with nothing between them: a **commenter** and the **viewers.** One person types *"Rohit!!!!".* Two million screens should light up within a second. **The write is trivial and the read is enormous**, which is why almost every box added from here sits on the right-hand side.

### What an interviewer will push on

*"Design live comments for a stream with millions of viewers."* Do the multiplication immediately: viewers times comments per second is billions of deliveries. Then point out that humans read a few comments a second, so the system should sample per viewer, and propose two-level fan-out through gateways holding the connections.

> **New words**
> - **Fan-out:** delivering one message to many recipients.

### Check yourself

**1. A stream has 500,000 viewers and 1,000 comments a second. How many deliveries a second would "everyone sees everything" require?**
500 million.

**2. Name one guarantee that a group chat needs and live comments don't.**
Delivery of every message to every member, including when they were offline.

## 2
### Before anybody sees it

Somebody types *"Rohit!!!!"* and presses send. Before we think about broadcasting anything, consider what broadcasting means here: **whatever this person typed is about to appear on two million screens, next to a brand's logo, in a second.**

If it is a slur, a phone number with "call this girl" or a link to a scam, that is also true. **And there is no unsending something that two million people have read.** So the path in has checks on it, in a deliberate order.

### Check 1: is this person sending too much?

The cheapest check first. **A rate limit per user**, say one comment every two seconds, with a small burst allowed.

```python
if not limiter.allow(f"comment:{user.id}", rate=0.5, burst=3):
    return TooManyRequests(retry_after=2)
```

It costs a memory operation, and it removes scripts and spammers **before we spend anything more expensive on them.** It also shapes the problem: 2 million viewers at 0.5 a second each is a hard theoretical ceiling on input.

### Check 2: is it allowed?

**Moderation**, in layers that get slower and smarter:

| Layer | Catches | Takes |
|---|---|---:|
| **Account state** | Banned or muted users | Microseconds |
| **Rules** | Known slurs, links, phone numbers, the same text repeated | Microseconds |
| **A small classifier model** | Harassment and hate that rules miss | **~20 ms** |
| **Humans and reports** | Everything that got through | **After the fact** |

The first three run **before** the comment is broadcast. The whole budget is tens of milliseconds, which is invisible against a one-second delivery target.

The fourth runs afterwards, so there must also be a way to **retract**: a small "remove comment c_8812" event that travels down the same path as comments and makes clients take it off the screen. And streamers and moderators get controls such as slow mode and a word filter for their own stream.

### Check 3: write it down

Then **persist it**, before it is broadcast. It is needed for people who join a minute later and see recent comments, for replays of the match and for moderators and legal requests.

```sql
CREATE TABLE comments (
  stream_id   bigint      NOT NULL,
  id          bigint      NOT NULL,     -- time-ordered
  user_id     bigint      NOT NULL,
  body        text        NOT NULL,
  status      text        NOT NULL,     -- visible, removed
  PRIMARY KEY (stream_id, id)
);
```

At 5,000 a second this is a modest write load for a store such as Cassandra, or it can go through a log and be written in batches.

### The path, assembled

```python
def post_comment(user, stream_id, body, client_id):
    if not limiter.allow(user.id):
        raise TooManyRequests()

    verdict = moderation.check(user, body)           # ~20 ms
    if verdict.block:
        audit.record(user, body, verdict)
        return Accepted(client_id, visible=False)

    c = store.insert(stream_id, user.id, body)
    dispatcher.publish(stream_id, c)                 # steps 3–5
    return Accepted(client_id, id=c.id)
```

Look at the blocked branch. **It returns what looks like success.** The author sees their comment on their own screen, and nobody else ever does. Telling an abuser precisely which message was caught is giving them a tool for finding one that isn't. (This is a product choice, and many platforms do tell ordinary users when something was removed.)

### The author's own screen

One detail has an outsized effect on how the product feels. **The person who typed it must see it instantly.** They should not wait for moderation, fan-out and sampling, and with sampling they might otherwise **never see their own comment at all**, which feels completely broken.

So the client draws it locally the moment they press send, keyed by a `client_id` it generated, and reconciles when the server's copy arrives, if it does.

### Rate on the way in, sample on the way out

A distinction to keep clear for later. **The rate limit is per author, and protects against one person sending a lot.** It does nothing about two million people each sending one comment at the moment of a six. That problem is on the delivery side, and is step 5.

### Reading the diagram

New boxes: a **comment service** with a rate limit, **moderation** and a **comment store.** Send three comments in: *"what a shot"*, a slur and the fortieth message in ten seconds from one account. **Say at which box each one's journey ends**, and what each author sees on their own phone.

### What an interviewer will push on

*"What happens between a user pressing send and other users seeing the comment?"* A per-user rate limit, fast moderation with rules and a small classifier, persistence and then publish to the fan-out layer, with a retraction event for anything removed later. The author sees their own comment immediately through a local echo.

> **New words**
> - **Rate limiting:** restricting how many actions a client may take in a period of time.
> - **Retraction:** an event instructing clients to remove content that was already delivered.

### Check yourself

**1. Why is moderation done before fan-out and not after?**
Once a comment has been broadcast to millions of screens it has been read. Removing it later cannot undo that.

**2. With heavy sampling on delivery, how do you make sure an author sees their own comment?**
The author's client displays it locally as soon as it is sent, without depending on the broadcast path.

## 3
### How does a comment reach a phone?

The comment is checked and stored. Two million phones should show it. **But a server cannot ordinarily start a conversation with a phone.** In HTTP, the client asks and the server answers. So how?

### Option 1: keep asking

Each phone polls: *any new comments?*, every second.

```
2,000,000 viewers × 1 request per second  =  2,000,000 requests per second
```

Each with headers, a connection and authentication, and most returning a few hundred bytes. **It is enormously wasteful**, and comments arrive up to a second late.

### Option 2: keep the line open

Each phone opens **one connection when the viewer joins, and leaves it open for the whole match.** When there is something to say, the server writes it down the open connection.

There are two standard ways:

| | **WebSocket** | **Server-sent events** |
|---|---|---|
| Direction | Both ways | **Server to client only** |
| What it is | Its own protocol, after an HTTP upgrade | **An ordinary HTTP response that never ends** |
| Reconnection | You write it | **Built into the browser** |
| Good for | Chat, games, editors | **Feeds, scores, live comments** |

For this problem, look at the traffic. **A viewer receives constantly and sends a comment once in a while, if ever.** Sending can be an ordinary POST. So the stream only needs to go one way, **and server-sent events are a very natural fit.** WebSockets would also be a fine answer. Saying why you lean one way is what counts.

### What it looks like

On the wire it is almost disappointingly simple:

```http
GET /streams/ind-vs-aus/comments HTTP/1.1
Accept: text/event-stream

HTTP/1.1 200 OK
Content-Type: text/event-stream

data: [{"u":"kavya","t":"what a shot"},{"u":"dev","t":"Rohit!!!!"}]

data: [{"u":"meera","t":"come on india"}]

...and it never closes
```

And in the browser:

```javascript
const source = new EventSource("/streams/ind-vs-aus/comments")
source.onmessage = (e) => render(JSON.parse(e.data))
```

### Gateways

Who holds the other end of two million open connections? **A fleet of servers whose only job is that.** They are called **gateways**, or edge servers.

An idle connection is cheap, but not free: a socket, some buffers and a little memory, perhaps tens of kilobytes. A well-tuned machine can hold **around 50,000 to 100,000** of them.

```
viewers                     2,000,000
connections per gateway        50,000
                            ─────────
gateways needed                    40      (plus spares. call it 60)
```

```
                 ┌─────────────┐
                 │  gateway 1  │══▶  50,000 phones
                 └─────────────┘
                 ┌─────────────┐
                 │  gateway 2  │══▶  50,000 phones
                 └─────────────┘
                        ...
                 ┌─────────────┐
                 │  gateway 40 │══▶  50,000 phones
                 └─────────────┘
```

A load balancer assigns each new viewer to a gateway with room.

### Keep them dumb

The gateway's design principle matters. **It knows nothing about cricket, users or moderation.** Its whole state is:

```python
subscribers: dict[StreamId, set[Connection]]
```

*Which of my open connections are watching which stream.* It receives a message for a stream and writes it to those connections. Comments are accepted, checked and stored elsewhere. The separation has practical value: **these are the servers that are painful to restart**, since a restart disconnects 50,000 people, **so you want them to contain as little code as possible and to be deployed rarely.** Product logic changes weekly. This should not.

### Two small things that bite

- **Idle connections get closed** by proxies and mobile networks. Send a tiny heartbeat every 15 to 30 seconds
- **Joining mid-match**: a new connection would show an empty panel until the next comment. On connect, **send the last twenty comments** from a cache

### Reading the diagram

Two new boxes: **gateway A** and **gateway B**, each with an arrow to the viewers. There is, for the moment, **no arrow into them.** The comment service has a comment and the gateways have the viewers, and nothing connects the two. That gap is the next step.

### What an interviewer will push on

*"How do you push comments to clients in real time?"* Persistent connections held by a tier of stateless gateway servers, using server-sent events since traffic is almost all server to client, or WebSockets. Size it: at about 50k connections per server, two million viewers need roughly 40 gateways. Keep product logic out of them.

> **New words**
> - **Server-sent events (SSE):** a standard for streaming events from server to client over a long-lived HTTP response.
> - **Gateway:** a server that holds client connections and relays messages to them.

### Check yourself

**1. How many gateways are needed for 600,000 concurrent viewers at 50,000 connections each?**
Twelve, plus spare capacity.

**2. Why are server-sent events a good fit for live comments?**
Almost all traffic is from server to client. SSE is a one-way stream over ordinary HTTP with reconnection built in, and posting can use normal requests.

## 4
### Who does the sending?

*"Rohit!!!!"* has passed moderation. It now has to be written to two million sockets. **Who performs two million writes?**

### Not one machine

Suppose the comment service did it. Set aside that it does not hold the connections. **Two million sends for one comment, at perhaps a microsecond or two each, is several seconds of CPU, for one comment**, and there are thousands of comments a second.

### Not a naive broadcast either

Suppose it sent each comment to every gateway. Better. But the platform has **thousands of live streams at once**: the final, a cooking show with 300 viewers, a gaming stream with 40. **If every comment goes to every gateway, a gateway receives the chat of thousands of streams that none of its viewers are watching.**

### Two levels

So split the work in two, and let each level do what it is in a position to do.

```
                        "Rohit!!!!"
                             │
                      ┌──────▼──────┐
                      │ dispatcher  │    knows: stream 77 is being
                      └──┬───────┬──┘    watched on gateways 1…40
                         │       │
  LEVEL 1            1 copy     1 copy       40 sends
  to gateways            │       │
                         ▼       ▼
                 ┌──────────┐ ┌──────────┐
                 │ gateway 1│ │ gateway 2│   ...
                 └────┬─────┘ └────┬─────┘
  LEVEL 2             │            │
  to viewers      50,000 writes  50,000 writes
                      ▼            ▼
                   phones       phones
```

- **Level 1**: a **dispatcher** sends **one copy to each gateway that has at least one viewer of this stream.** For the final, that is 40 sends. For the cooking show, perhaps 2
- **Level 2**: each gateway **loops over its own connections for that stream** and writes to each. That is the two million, **divided over 40 machines, in parallel**

No component does anything unreasonable. The dispatcher does 40 things. Each gateway does 50,000 very cheap things. **It is the same shape as the distribution tree in the config rollout lesson.**

### How the dispatcher knows where to send

Gateways tell it. **When a gateway gets its first viewer for a stream, it subscribes. When its last one leaves, it unsubscribes.**

```python
# on the gateway
def on_connect(conn, stream):
    viewers = subscribers[stream]
    if not viewers:
        dispatcher.subscribe(stream, gateway=me)     # first one here
    viewers.add(conn)

def on_disconnect(conn, stream):
    viewers = subscribers[stream]
    viewers.discard(conn)
    if not viewers:
        dispatcher.unsubscribe(stream, gateway=me)   # last one gone

def on_message(stream, frame):
    for conn in subscribers[stream]:
        conn.send(frame)
```

Note the rate at which the dispatcher hears about anything. **Two million people joining the match produced about 40 subscriptions.** The churn of individual viewers stays on the gateways.

In practice the dispatcher is often an ordinary **pub/sub system**, such as Redis Pub/Sub or NATS, with a topic per stream. That is a perfectly good answer.

### Serialise once

A small optimisation at level 2 that is worth a sentence, because it matters at this multiplier. **Encode the message to bytes once per gateway, and write the same bytes to all 50,000 sockets.** Running `json.dumps` inside the loop would be 50,000 identical serialisations.

```python
frame = encode(comments)              # once
for conn in subscribers[stream]:
    conn.send_bytes(frame)            # 50,000 times
```

### Concentrate or spread viewers?

A design choice that falls out. Should viewers of the final be packed onto as few gateways as possible, or spread over all of them?

- **Packed**: fewer copies at level 1. But one gateway failure disconnects a large share of one audience
- **Spread**: a failure hurts evenly, and level 1 sends a few more copies, **which is irrelevant**, since 100 copies is as trivial as 40

**Spread them**, with a cap per gateway per stream.

### Count what we have achieved

```
for one comment on the final

  dispatcher          40 messages
  each gateway        50,000 socket writes
  in total            2,000,000 writes
```

The work is now well distributed. **But look at the last line. We have not reduced it at all.** At 5,000 comments a second, each gateway is being asked for `50,000 × 5,000 = 250 million` writes a second, **which it cannot do.** Two-level fan-out solves *who sends.* It does nothing about *how much.* That is the next step.

### Reading the diagram

The gap is filled: a **dispatcher**, marked *stream → gateways*, with arrows to both gateways. The change reads **+ dispatcher and gateway subscriptions.** Trace one comment and write a number on each arrow: how many messages travel along it?

### What an interviewer will push on

*"How do you fan one comment out to two million connections?"* Two levels. A dispatcher, or pub/sub, sends one copy to each gateway that has subscribers for the stream, and each gateway writes to its own connections in parallel, serialising once. Then note that this distributes the work without reducing it, which motivates sampling.

> **New words**
> - **Dispatcher:** a component that routes each message to the servers with interested clients.
> - **Pub/sub:** a messaging pattern in which publishers send to a topic and all subscribers to that topic receive a copy.

### Check yourself

**1. A stream has 300,000 viewers spread over 10 gateways. How many copies of a comment does the dispatcher send?**
Ten.

**2. A gateway's last viewer of a stream disconnects. What should the gateway do?**
Unsubscribe from that stream, so the dispatcher stops sending it that stream's comments.

## 5
### Stop sending what can't be read

At the end of the last step, each gateway was being asked for **250 million writes a second.** No tuning closes that gap. The fix comes from step 1's observation: **a person reads about five comments a second.**

So stop sending five thousand. There are three techniques, and they multiply.

### 1. Sample

For each second, **pick a handful of comments to send, and do not send the rest.**

```python
def select(comments, n=5):
    if len(comments) <= n:
        return comments
    must = [c for c in comments if c.pinned or c.from_host]
    rest = [c for c in comments if c not in must]
    return must + random.sample(rest, max(0, n - len(must)))
```

It need not be uniformly random. Good selections keep **comments from the host or the commentators**, prefer ones **in the viewer's language** and avoid twelve copies of "🔥". But even random is remarkably good, because a random five from a crowd feels like the crowd.

The comments that are not sent are still **stored.** They are not deleted. They are just not pushed.

Note where this runs: **once, on the server side, before fan-out.** The selection for a second is made once per stream, or once per language, and the same five go to everyone. That is what makes it cheap.

### 2. Batch

Five comments a second to a viewer could be five separate writes. **Or it could be one write containing five comments.**

Every write has a fixed cost: a system call, packet headers, waking up a phone's radio. So **collect for a second and send one frame.**

```
without batching                  with batching

t=0.1  "what a shot"   ─▶ send
t=0.3  "Rohit!!!!"     ─▶ send
t=0.5  "come on india" ─▶ send    t=1.0  [ "what a shot",
t=0.7  "🔥"            ─▶ send            "Rohit!!!!",
t=0.9  "unreal"        ─▶ send            "come on india",
                                          "🔥",
5 writes                                  "unreal" ]     ─▶ send

                                  1 write
```

The client can still **animate them in one by one over the following second**, so it looks continuous. Nobody can tell.

### 3. Count the reactions

A large share of the input is not really text. It is **🔥, ❤️ and 👏**, thousands a second. Delivering 40,000 individual flames is absurd when what the viewer wants to know is **that there are a lot of flames.**

So aggregate them into numbers:

```json
{ "comments": [ ... 5 items ... ],
  "reactions": { "🔥": 41203, "❤️": 18840, "👏": 6512 } }
```

**Forty thousand events have become one integer.** The client renders a shower of emoji whose density follows the number.

### Now recount

The callout says to state the new number, and it is a satisfying one to say:

```
before     2,000,000 viewers × 5,000 comments   =  10,000,000,000 deliveries/s

after      2,000,000 viewers × 1 frame per sec  =       2,000,000 frames/s
                                                        ─────────
                                                        5,000× less
```

And per gateway: **50,000 writes a second**, of perhaps a kilobyte each. That is 50 MB/s. **An ordinary server does that without effort.**

The same experience, to the person on the sofa: a lively panel, moving as fast as they can read, with a torrent of flames when India hit a six.

### Put it together

The dispatcher, or a small aggregator just before it, runs a loop per stream:

```python
async def stream_loop(stream):
    while live(stream):
        await sleep(1.0)
        comments, reactions = buffer.drain(stream)
        frame = encode({
            "comments":  select(comments, n=5),
            "reactions": Counter(reactions),
        })
        dispatcher.publish(stream, frame)
```

**One frame per stream per second enters the fan-out**, however many comments came in. Read that again: **the delivery cost no longer depends on the comment rate at all.** It depends only on the number of viewers. A wicket that triples the comments changes nothing downstream.

That decoupling is the real achievement of the step.

### Small streams don't need any of it

And it degrades in the right direction. The cooking stream with 300 viewers gets 2 comments a second. `select` returns both of them. **Everybody sees every comment**, and the system behaves like an ordinary chat room. Sampling switches itself on only when there is too much to read.

### What it costs

Say it plainly, since an interviewer may ask:

- **Most comments are seen by no one but their author.** For a public firehose, that was true anyway
- **Two viewers may see different comments**, if selection is per language or per region. Friends on the same sofa may notice
- **A conversation is hard to hold.** Replies to you should be delivered to you specifically, outside the sample

### Reading the diagram

The same boxes. Put **5,000 per second** on the arrow from the comment service into the dispatcher, and **1 frame per second** on the arrows from the dispatcher to each gateway. **Find the point on the diagram where the big number becomes the small one.**

### What an interviewer will push on

*"Even with two-level fan-out, each gateway would need hundreds of millions of writes a second. Now what?"* Sample to a readable number of comments per second, batch them into one frame per second and send reactions as aggregate counts. Delivery becomes one frame per viewer per second regardless of the comment rate. State the reduction: from ten billion to two million.

> **New words**
> - **Sampling:** delivering only a selected subset of messages.
> - **Frame:** one batched message sent to clients, containing several items.

### Check yourself

**1. A stream has 1 million viewers and uses one frame per second. How many writes per second is that, and does it change if comments double?**
One million, and no. The comment rate affects what is in the frame and not how many frames are sent.

**2. How should 25,000 "❤️" reactions in one second be delivered?**
As a single count in that second's frame, rendered by the client as an animation.

## 6
### Arjun is on a train

Of the two million viewers, one is Arjun, **on a train between Nagpur and Bhopal**, watching on a connection that drops to almost nothing every few minutes. He is one viewer. **He can take down a gateway.**

### How

Look at what happens inside the gateway when it sends Arjun a frame. It writes to his socket. If his phone is not acknowledging data, the bytes cannot leave, **so they wait in a buffer in the gateway's memory.**

A second later there is another frame. It joins the queue. And another.

```
t =   0 s    Arjun enters a cutting. his link stalls
t =  60 s    buffered for Arjun:    60 frames      60 KB
t = 600 s    buffered for Arjun:   600 frames     600 KB
t = 900 s    ...still "connected" ...             900 KB
```

One Arjun is nothing. **But a gateway has 50,000 viewers, and on a match night thousands of them are on trains, in lifts and on bad mobile networks.**

```
5,000 slow viewers × 2 MB buffered each  =  10 GB
```

The gateway runs out of memory and is killed. **All 50,000 of its viewers are disconnected, including the 45,000 on perfect fibre.** A few slow clients have caused an outage for everybody else.

The bug is a queue with no limit. **Any buffer that can grow without bound will, in production, do so.** Hence the title of the step.

### Bound it, and ask what to throw away

So each connection gets a **small, fixed-size outgoing queue**, say three frames. When it is full, something has to go. **Which?**

Think about what Arjun wants when his signal returns after two minutes:

- **Option A: all 120 frames he missed**, in order. His phone spends its precious reconnected seconds downloading **comments about a ball that was bowled two minutes ago**
- **Option B: the newest frame.** He sees what people are saying **now**

For live comments, **the newest is the only one with value.** So when the queue is full, **drop the oldest.**

```python
class Viewer:
    def __init__(self, conn, max_frames=3):
        self.queue = deque(maxlen=max_frames)     # full → oldest falls out
        self.conn = conn

    def offer(self, frame):
        self.queue.append(frame)                  # never blocks

    async def writer(self):
        while True:
            frame = await self.next_frame()
            await self.conn.send_bytes(frame)     # waits for THIS viewer only
```

Two things to notice:

- `deque(maxlen=3)` **is the entire fix.** Memory per viewer now has a hard ceiling, however slow they are
- **Each viewer has their own writer.** The broadcast loop calls `offer`, which never waits. **A stalled socket holds up nobody but its owner.** If the loop awaited each send in turn, Arjun would delay everyone after him in the list

### This has a name

It is a form of **load shedding**, applied per connection, and it is the answer to a general question: **what do you do when a consumer is slower than its producer?** There are only a few possibilities:

| Policy | Right for |
|---|---|
| Buffer without limit | **Never** |
| **Block the producer** | A file copy. Here it would freeze the match for everyone because of one train |
| **Drop the oldest** | **Live data where only the present matters**: comments, scores, cursor positions, prices |
| Drop the newest | Rarely |
| Disconnect the consumer | A consumer that needs every message and can re-sync, such as a replica |

Being able to say *"it depends on whether old data has value"*, with an example for each, is the transferable part.

### If they stay slow, let them go

A backstop. A connection that has accepted nothing for, say, 30 seconds is almost certainly dead: the phone was switched off, and nobody sent a goodbye. **Close it** and reclaim the socket. If Arjun is in fact still there, his app will reconnect.

### When he comes back

The second half of the summary. Arjun's train leaves the cutting and his app reconnects. **What do we send first?**

Not a replay. **The latest page**: the most recent twenty comments and the current reaction counts, from a small cache that is shared by everybody joining the stream.

```python
async def on_connect(conn, stream):
    await conn.send_bytes(latest_page.get(stream))   # precomputed, shared
    subscribe(conn, stream)
```

It is **the same code path as a brand new viewer.** There is no per-user catch-up logic, no tracking of what Arjun last saw and no replay. That simplicity is a direct benefit of having established, back in step 1, that nobody is owed every comment.

### Reading the diagram

No new boxes. Zoom into **gateway A** and draw one small queue of three slots per viewer. Freeze one viewer's connection for ten minutes and **say how much memory they are using at the end of it, and what the other 49,999 noticed.**

### What an interviewer will push on

*"Some clients can't keep up with the stream. What happens?"* Each connection gets a small bounded queue that drops the oldest frames, with its own writer so it never blocks the broadcast. Long-stalled connections are closed, and reconnecting clients receive the latest page without any replay. An unbounded buffer would let slow clients OOM the gateway.

> **New words**
> - **Backpressure:** the condition of a consumer being unable to accept data as fast as it is produced, and the handling of it.
> - **Bounded queue:** a queue with a maximum size and a defined policy for when it is full.

### Check yourself

**1. A gateway keeps an unlimited send buffer per connection. What happens when thousands of viewers enter a period of poor connectivity?**
Their buffers grow until the gateway runs out of memory, disconnecting all of its viewers.

**2. When a live comments client reconnects after two minutes, should it receive the comments it missed?**
No. It should receive the most recent page. Old live comments have little value and replaying them wastes bandwidth.

## 7
### Fifty thousand people, at once

It is the 18th over. **Gateway 12 loses power.**

It was holding 50,000 connections. All 50,000 break in the same instant.

### What the clients do

Every one of those apps has sensible code in it: *if the connection drops, reconnect.* **So 50,000 phones attempt to reconnect, in the same second.**

```
t = 0.0 s   gateway 12 dies
t = 0.5 s   50,000 reconnection attempts arrive
            → TLS handshakes      (expensive, CPU)
            → authentication      (a call to another service)
            → "latest page"       (a read from the cache)
            → subscription
```

They land on the other gateways, which were already busy with a cricket final. TLS handshakes alone saturate their CPUs. **Gateway 7 stops responding under the load, and is marked dead. Now its 50,000 viewers reconnect too**, plus those from gateway 12 who had landed on it.

```
t = 0 s     1 gateway down     50,000 reconnecting
t = 8 s     2 gateways down   110,000 reconnecting
t = 15 s    4 gateways down   240,000 reconnecting
t = 30 s    everything down
```

**One power supply has taken down live comments for two million people.** This is a **reconnection storm**, a form of thundering herd, and it is one of the standard ways for systems with persistent connections to fail.

### Fix 1: jitter

The clients are synchronised, **so desynchronise them.** Each waits a **random** time before reconnecting.

```javascript
function reconnectDelay(attempt) {
  const max = Math.min(30_000, 1000 * 2 ** attempt)
  return Math.random() * max
}
```

Two ideas in three lines:

- **Exponential backoff**: the ceiling doubles with each failed attempt, 1 s, 2 s, 4 s, up to 30 s, **so a struggling server is asked less and less**
- **Jitter**: the actual wait is random between zero and that ceiling, **so clients spread out** and do not return in waves

With the first attempt spread over, say, ten seconds, the same event is **5,000 reconnections a second in place of 50,000 in one.** The other gateways absorb that.

The random part is the part people forget. **Backoff without jitter gives you the same stampede, at 1 second, then again at 2 and again at 4.**

### Fix 2: somewhere to go

Jitter spreads the arrivals. **There still has to be room for them.** 50,000 people need 50,000 free slots.

So gateways are deliberately **not run full**:

```
needed for 2M viewers at 50,000 each      40 gateways
provisioned                               55 gateways, each ~36,000 full

lose one:  36,000 viewers spread over 54  →  +670 each.  trivial
lose five: 180,000 spread over 50         →  +3,600 each. fine
```

That is ordinary N+k capacity planning. **The sum to do is: can the survivors take the load of the largest failure I intend to survive?**

### Fix 3: let gateways say no

Even so, a gateway must protect itself. **Each has a hard cap on connections and on new connections per second**, and refuses beyond it, immediately and cheaply.

```python
def on_new_connection(conn):
    if connections >= MAX or not accept_rate.allow():
        return conn.reject(503, retry_after=random.randint(5, 20))
    ...
```

A refused client backs off and tries later, possibly elsewhere. **A gateway that accepts until it dies takes all of its existing viewers with it.** Refusing 5,000 people for ten seconds is much better than losing 50,000, and it is the thing that stops the cascade in the timeline above.

### Fix 4: make reconnection cheap

Look again at what each reconnection cost, and cut it:

- **TLS session resumption** avoids most of the handshake
- **A short-lived signed token** lets the gateway verify the viewer locally, with no call to the auth service
- **The latest page comes from memory on the gateway**, and not from a shared cache

### What the viewer experiences

It is worth ending on this, because it puts the engineering in proportion. With all four in place, a viewer on gateway 12 sees **the comments pause for a few seconds, and then resume.** The video, which is served by entirely separate systems, **never stopped.** Most of them will not realise that anything happened.

That last property is a requirement in its own right: **comments failing must not affect the video.** Separate fleets, and a client that treats the comment panel as optional.

### Reading the diagram

Cross out **gateway A.** Draw where its viewers go, and write on the arrows **when** each group of them arrives. Then remove the jitter and draw it again.

### What an interviewer will push on

*"A gateway with 50k connections dies. What happens next?"* All its clients try to reconnect at once, which can cascade through the remaining gateways. I'd use exponential backoff with jitter on clients, run gateways with headroom, have them cap new connections and reject early and make reconnection cheap with session resumption.

> **New words**
> - **Reconnection storm:** a surge of simultaneous reconnection attempts after many connections are lost at once.
> - **Jitter:** randomness added to a delay so that many clients don't act at the same moment.

### Check yourself

**1. 60,000 clients each wait a uniformly random time between 0 and 20 seconds before reconnecting. Roughly what arrival rate do the servers see?**
About 3,000 a second.

**2. Why should a gateway refuse new connections when it is near capacity, when it could try to serve them?**
If it overloads and fails, every viewer already on it is disconnected too, adding to the storm. Refusing some is far cheaper.

## 8
### The last over

Six needed off the last ball. **Every number in the system is about to move at once**: viewers jump from 2 million to 6 million in four minutes, comments go from 5,000 a second to 60,000 and gateways are taking connections faster than at any time this year.

The final step is how to get through the biggest five minutes of the year on purpose.

### One knob

During an incident, nobody can reason about twenty settings. **So the system has one main dial for overload, decided in advance: how much is sent to each viewer.**

It is the sampling and batching from step 5, made adjustable:

| Level | Comments per frame | Frames | Reactions | Relative load |
|:---:|---:|---|---|---:|
| 0, normal | 8 | Every second | Live counts | 100% |
| 1 | 5 | Every second | Live counts | ~70% |
| 2 | 3 | **Every 2 seconds** | Counts every 2 s | **~35%** |
| 3 | 1 | **Every 4 seconds** | Counts only | **~15%** |
| 4 | 0 | Every 5 seconds | Counts only | ~8% |

Look at what happens to the product on the way down the table. **At level 3, the panel is slower and calmer, with a storm of flames. It still works**, and most viewers would not describe anything as broken. They are watching the last ball.

### Turn it automatically, and early

The dial is driven by the health of the gateways, **and it moves before anything fails.**

```python
def choose_level(cpu: float, current: int) -> int:
    if cpu > 0.75:
        return min(current + 1, 4)          # step up quickly
    if cpu < 0.50 and calm_for(seconds=60):
        return max(current - 1, 0)          # step down slowly
    return current
```

Three details in five lines:

- **It acts at 75%**, with headroom left. A control that engages at 100% engages after the outage
- **It steps up fast and down slowly**, and the gap between 75% and 50% prevents it from **oscillating**, degrading, recovering and degrading again every few seconds. That gap is called hysteresis
- **On-call can override it** in either direction

This is the sentence in the step: **lower the sample rate before anything breaks.**

### Then an order of sacrifice

If the dial is not enough, the next things to give up are also **decided in advance, on a calm afternoon**:

1. Animations and avatars in the comment panel
2. Posting new comments, **for viewers at large.** Reading continues
3. The comment panel altogether
4. **Never: the video**

Writing this list down with the product team beforehand is valuable in itself. **At 10:58 pm during a final is a bad time to have the first conversation about whether comments matter more than the scoreboard.**

### What can be done beforehand

Now the callout. Most traffic spikes are surprises. **This one was on a calendar six months ago.** Waiting for autoscaling to react would be silly, for a specific reason: **new servers take minutes to start, and the spike takes seconds.**

So for scheduled events:

- **Pre-provision.** Estimate peak viewers from the last comparable match, add a generous margin and **have the gateways running and warmed an hour before the toss**
- **Load test at that number**, the week before, including killing a gateway during the test
- **Freeze deploys** for the day
- **Have people watching**, with the dial and the runbook

```
last final's peak         5.2M viewers
expected growth           +25%              →  6.5M
margin for being wrong    +50%              →  ~10M
gateways at 40k each                        →  250, running by 6 pm
```

They are needed for five hours. **In the cloud, that is a very cheap insurance policy.**

### Keep it off shared capacity

The second half of the callout. The platform has thousands of other live streams tonight: a yoga class, a chess match, somebody's wedding in Jaipur.

If the final shares gateways with them and overloads those gateways, **the wedding's chat goes down because of a cricket match.** So the largest stream gets **its own dedicated pool of gateways and its own dispatcher.**

```
pool A   dedicated: the final            250 gateways
pool B   everything else                  60 gateways
```

If everything goes wrong with the final, **the blast radius is the final.** This is a **bulkhead**, after the walls in a ship that keep one flooded compartment from sinking the whole vessel.

### The whole answer, in one minute

> "Comments are rate limited, moderated and stored, then aggregated per stream into one frame a second containing a few sampled comments and reaction counts, because nobody can read thousands a second. A dispatcher sends each frame once to every gateway with viewers of that stream, and gateways write it to their SSE connections, with a bounded drop-oldest queue per viewer. Clients reconnect with jitter into spare capacity. Overload is handled by lowering the sample rate, and the biggest events are pre-provisioned on dedicated gateways."

### Reading the diagram

The complete system. Point to the box where the **one knob** lives: it is wherever frames are assembled, before the dispatcher sends them. **Turn it from level 0 to level 3 and re-label every arrow to the right of it.**

### What an interviewer will push on

*"Traffic triples in four minutes during the final over. How does the system cope?"* It's a known event, so capacity is pre-provisioned on a dedicated pool and load tested. At runtime, one automated dial reduces comments per frame and frame frequency as gateway utilisation rises, with hysteresis, and there's a pre-agreed order for switching features off that never touches the video.

> **New words**
> - **Hysteresis:** using different thresholds for switching on and switching off, so that a control doesn't oscillate.
> - **Bulkhead:** isolating resources for one workload so that its failure or overload doesn't affect others.

### Check yourself

**1. Why does the overload dial engage at 75% CPU and not at 95%?**
It needs to reduce load while there is still headroom to do so. At 95% a further rise can cause failures before the change takes effect.

**2. Why give the largest stream its own gateways?**
So that if it overloads or fails, the thousands of smaller streams on the platform are unaffected.

**3. Why pre-provision for a scheduled final when autoscaling exists?**
Autoscaling reacts after load rises and new servers take minutes to be ready, while the spike can arrive in seconds. For a known event, the capacity can simply be running in advance.
