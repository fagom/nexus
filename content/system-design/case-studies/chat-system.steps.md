## 1
### It looks like the easiest problem there is

Alice types *"running 10 min late"* and presses send. Bob sees it. A table of messages and two API calls would seem to cover it.

Then consider what Alice and Bob will, without ever thinking about it, **expect.**

- It appears on Bob's screen **within a second**
- If Bob's phone is off, **it is there when he turns it on**, tomorrow
- If Alice's signal drops as she presses send, **it is sent once**: not lost and not twice
- *"running 10 min late"* appears **before** *"actually 20"*
- When Bob opens his laptop, **the same conversation is there**
- The same is true in a family group of 12

Every one of those is a design problem, and this lesson takes them more or less one per step. It is a good list to say at the start of an interview, because it turns a vague prompt into requirements.

### Scope

Agree what is in and what is out:

| In | Out, unless asked |
|---|---|
| One-to-one and group text messages | Voice and video calls |
| Delivery while online and offline | End-to-end encryption |
| Message history, multiple devices | Search, stories, bots |
| Sent and delivered status | Media, beyond "it is a link to object storage" |

Mention encryption and set it aside consciously. It changes a lot and can fill an interview by itself.

### Numbers

```
daily active users        100 million
messages per user         40 a day
messages      100M × 40 / 86,400   ≈  46,000 per second
peak          × 3                  ≈ 140,000 per second

open connections at peak           ≈  20 million devices

storage       4B messages × 300 B  ≈  1.2 TB per day
```

What the numbers say:

- **Unlike most products, writes are heavy.** Every message is a durable write. We will want a store that partitions well
- **20 million devices connected at once** is its own problem, and probably the most unusual number here. Step 2
- **Storage grows by over a terabyte a day**, so it must scale out, and old history can move to cheaper storage

### The central idea, in advance

Most of the design follows from one decision, so it helps to see it early:

> **The stored conversation is the truth. Delivering a message to a device live is an optimisation on top of it.**

If we get that right, then a dropped connection, a crashed server or a lost push notification can delay a message and **cannot lose it**, because the device can always come back and ask the store what it missed. Designs that treat live delivery as the main event end up with a long list of special cases.

### A first sketch of the data

```
conversations   id · type · created_at
members         conversation_id · user_id
messages        conversation_id · seq · sender_id
                · client_id · body · created_at
```

Two columns in `messages` will do a surprising amount of work later. **`seq`** is a number that counts up within one conversation: 1, 2, 3. **`client_id`** is a random id that the sending phone makes up. Note them now. Steps 3 and 7 are largely about these two.

### Reading the diagram

Alice's phone, Bob's laptop and a chat service labelled **assign seq · dedupe.** There are no connections drawn between them yet, which is fair, because the first real question is how a server can reach Bob's laptop at all.

### What an interviewer will push on

*"Design WhatsApp."* Narrow it: one-to-one and group text, online and offline delivery, multiple devices. State the guarantees: no lost messages, no duplicates visible, ordered within a conversation. Then say that you will persist first and treat live delivery as best effort on top.

> **New words**
> - **Conversation:** a chat between two or more users, the unit within which messages are ordered.
> - **Sequence number:** a number assigned to each message in a conversation, increasing by one each time.

### Check yourself

**1. Which guarantee matters more: that a message is delivered in under a second, or that it is never lost?**
Never lost. Low latency matters and can degrade. Silent loss destroys trust in the product, and it is why messages are persisted before anything else.

**2. Is global ordering of all messages in the system required?**
No. Only the order within a conversation matters, which is much cheaper to provide and lets conversations scale independently.

## 2
### The server needs to speak first

On the normal web, conversations are started by the client. A browser asks, a server answers. **The server cannot ring the browser up.**

That is a problem. When Alice's message arrives at our servers, Bob has not asked for anything. He is sitting on his sofa. **How do we get it to him?**

### Option 1: have Bob ask, constantly

Bob's app requests "any new messages?" every 2 seconds. This is **polling**, and it works. Cost it:

> 20 million devices ÷ 2 seconds = **10 million requests a second**

of which well over 99% return "no". And Bob still waits up to 2 seconds for a message. It is also terrible for his battery.

### Option 2: long polling

Bob asks, and **the server does not answer until it has something**, holding the request open for up to 30 seconds. Then he asks again. Latency becomes good and the empty traffic mostly goes. It works through almost any network and it is a reasonable fallback. It is also somewhat awkward, with a new request for every message.

### Option 3: keep the line open

A **WebSocket** starts as an ordinary HTTP request and is then upgraded into a connection that stays open, on which **either side can send at any time.**

```
phone                              server
  │── GET /ws  Upgrade: websocket ──▶│
  │◀──── 101 Switching Protocols ────│
  │                                  │
  │── {send, "running 10 min late"}─▶│
  │◀──── {ack, seq: 4812} ───────────│
  │◀──── {message from mum} ─────────│   unprompted
  │◀──── {bob is typing} ────────────│
```

It is the difference between posting letters and being on a phone call. For chat, this is the answer.

### Then who holds twenty million phone calls?

An open connection is cheap but not free: a socket, some buffers, perhaps 20 to 50 KB of memory. A tuned server can hold **a few hundred thousand to a million** of them. So 20 million devices need on the order of **100 servers whose main job is to hold connections open.**

These are called **gateways**, or connection servers, and it is worth making them a separate tier from the logic.

| | Gateway | Chat service |
|---|---|---|
| Job | Hold sockets, pass bytes | Validate, store, decide who receives |
| State | **The open connections** | None |
| Changes to its code | **Rarely** | Daily |
| Scales with | Number of connected devices | Messages per second |

The third row is the real argument. **Restarting a gateway disconnects 200,000 people.** You do not want that to happen every time someone fixes a bug in how group names are validated. Keep the gateways boring and deploy them rarely.

### Keeping a connection honest

Mobile networks have an unpleasant habit: a connection can die **without either side being told.** Bob walks into a lift. The server believes he is connected and writes messages into a socket that goes nowhere.

So both sides send a tiny **heartbeat**, a ping every 30 seconds or so. No answer to a couple of them and the connection is declared dead. And it is one more reason why "I wrote it to the socket" must never be treated as "he received it".

### The path of a message so far

Alice is connected to gateway 12 and Bob to gateway 87.

```
alice ──▶ gateway 12 ──▶ chat service ──▶ gateway 87 ──▶ bob
```

Two questions are hiding in that line. **What does the chat service do before passing it on?** That is step 3. **How does it know Bob is on 87?** That is step 4.

### Reading the diagram

The devices now connect to gateways, 12 and 87, marked WebSockets, and the chat service sits between them with arrows labelled *send* and *deliver*. Note that Alice and Bob are on different gateways. That is the normal case, and any design that quietly assumes otherwise will not work.

### What an interviewer will push on

*"How does the server push a message to the client?"* A persistent WebSocket to a gateway tier, with long polling as a fallback, heartbeats to detect dead connections and mobile push notifications when the app is not running. Mention why the gateways are separate from the business logic.

> **New words**
> - **Polling / long polling:** repeatedly asking for updates / asking and having the server hold the request until there is an update.
> - **WebSocket:** a persistent, two-way connection between a client and a server.
> - **Gateway (connection server):** a server whose job is to hold client connections and relay messages.

### Check yourself

**1. 5 million devices poll every 5 seconds. How many requests a second is that, when nobody is chatting at all?**
One million.

**2. Why separate the gateways from the service that stores messages?**
Restarting a gateway drops all its connections. Separating them lets the business logic be deployed often without disconnecting users.

## 3
### The most important line in the design

Alice's message has reached the chat service. It could be forwarded to Bob immediately. **Do not.** Consider what happens if we do:

1. Forward to Bob's gateway. He sees it
2. Start writing it to the database
3. **The server crashes**

Bob has read a message that **does not exist.** It is not in the history, it will not appear on his laptop and if he scrolls up tomorrow it is gone.

Or the other ordering: tell Alice "sent ✓", then crash before writing. **Alice believes she told Bob she is late, and she did not.**

### The rule

> **Write the message durably. Then acknowledge the sender. Then deliver it.**

```python
async def on_send(conv, sender, client_id, body):
    msg = await store.append(conv, sender,
                             client_id, body)     # 1
    await gateways.ack(sender, client_id,
                       seq=msg.seq)               # 2
    await deliver(conv, msg)                      # 3
```

Now crash it at each point:

| Crash | State | Outcome |
|---|---|---|
| Before 1 finishes | Nothing stored | Alice got no ack. **Her phone resends.** Fine |
| After 1, before 2 | Stored | Alice got no ack, so **she resends a message we already have.** See below |
| After 2, before 3 | Stored and acked | Bob was not told live. **He gets it when he next syncs.** Fine |

Two rows are fine as they are. The middle one needs a small addition.

### The resend problem

Play it on a real commute. Alice presses send as her train enters a tunnel.

1. Her message reaches us and is stored as number 4812
2. We send back the ack
3. **The ack is lost in the tunnel**
4. Her phone waits, sees nothing and does the right thing: it sends the message again
5. We store it again, as 4813

**Bob sees "running 10 min late" twice.** And note that nobody can fix this by being more careful with the network. Her phone cannot distinguish "my message was lost" from "the reply was lost".

### The fix is the client id

When Alice taps send, **her phone generates a random id for the message, once, and uses the same id for every retry**:

```json
{ "client_id": "b7f2-41aa", "body": "running 10 min late" }
```

The database enforces that it can appear only once in a conversation:

```sql
UNIQUE (conversation_id, client_id)
```

Replay the tunnel. The retry arrives with `b7f2-41aa`. **The insert finds it already there, and the service returns the existing message's number, 4812, as the ack.** One message stored, and Alice's phone gets the confirmation it was waiting for.

This is an idempotency key, the same idea as in payments. It gives you **at-least-once sending with exactly-once storage.**

### The sequence number

The other thing `store.append` does is assign `seq`: **the next number in this conversation.**

```
conversation 77
seq   sender   body
4811  bob      where are you?
4812  alice    running 10 min late
4813  alice    actually 20
4814  bob      ok
```

That number becomes the order of the conversation. **Every device renders by `seq`**, so everyone sees the same order, whatever order packets arrived in and whatever their clocks say. Do not order by the phone's timestamp: Alice's clock might be wrong.

It is assigned in one place per conversation, for example by the leader of the conversation's partition or with an atomic increment, and that is affordable because it is per conversation. **Nobody needs a global counter.**

### Where the messages live

The access pattern is very consistent: *append to a conversation*, and *read a range of a conversation*. So partition by conversation and sort by sequence:

```
PRIMARY KEY ((conversation_id), seq)
```

"Give me the last 50 messages in conversation 77" is one contiguous read from one partition. Wide-column stores such as Cassandra or ScyllaDB fit this shape well and take heavy writes comfortably. Discord has written publicly about storing messages this way. (Very old and very large conversations are split further, commonly by adding a time bucket to the partition key.)

### What the ticks mean

A nice way to show that you understand the states:

- **One tick**: we have stored it. That is our ack in step 2
- **Two ticks**: Bob's device has received it. His device sent a receipt back
- **Blue ticks**: Bob has opened the conversation

Each is a different event, and only the first is something the server can promise on its own.

### Reading the diagram

A new box: **messages, conversation_id + seq**, and the arrow to it from the chat service is labelled **persist first.** Those two words are this step. Trace the order of the arrows out of the chat service: down to the store before across to Bob.

### What an interviewer will push on

*"The client sends a message and the connection drops before the ack. What happens?"* The client retries with the same client-generated id, the store has a uniqueness constraint on it and the server returns the original sequence number. No loss and no duplicate.

> **New words**
> - **Acknowledgement (ack):** a reply confirming that a message was received and stored.
> - **Idempotency key:** a client-generated id that lets the server recognise a retry of the same operation.
> - **Partition key:** the column that decides which partition a row is stored in.

### Check yourself

**1. Why persist before delivering to the recipient?**
If the server crashed after delivering and before persisting, the recipient would have seen a message that does not exist in history or on their other devices.

**2. Alice's phone retries a message three times because of a bad network. How many rows are stored?**
One. All three carry the same `client_id`, which is unique within the conversation.

## 4
### Where is Bob?

The message is stored as 4812. Now we would like to deliver it live, and we arrive at a very practical question. **Bob is connected to one of 100 gateway servers. Which one?**

### The bad answers first

- **Ask all 100 gateways.** At 140,000 messages a second, that is 14 million questions a second, and 99% of the answers are "not me"
- **Force Bob onto a gateway computed from his user id**, by hashing. No lookup needed. But when a gateway is added or dies, assignments move and connections must be torn down, and a hot gateway cannot shed load

### Write it down when he connects

The good answer is a lookup table, maintained as connections come and go. Call it the **session registry**, and keep it in something fast, such as Redis.

**When Bob connects** to gateway 87:

```
SET session:bob:laptop  "gw-87"  EX 90
```

**While he stays connected**, his heartbeats refresh the expiry.

**When he disconnects cleanly**, the gateway deletes it. **When the gateway crashes**, nobody deletes anything, and **the 90-second expiry does it for us.**

That is the same pattern as service discovery: entries expire unless renewed, because the thing that fails cannot report its own failure.

### Deliver

Now step 3 of the send path is easy.

```python
async def deliver(conv, msg):
    for user in await members(conv):
        if user == msg.sender:
            continue
        for device, gw in await registry.devices(user):
            await gateways[gw].push(device, msg)
```

Trace message 4812:

1. Members of conversation 77: Alice and Bob
2. Where is Bob? Registry says: `laptop → gw-87`
3. Call gateway 87: *push this to Bob's laptop*
4. Gateway 87 writes it down the open WebSocket
5. Bob's laptop shows it and sends back a receipt, which becomes Alice's second tick

End to end, typically **under 100 ms.**

### One person, several devices

Notice that the loop is over **devices.** Bob has a phone and a laptop, possibly on different gateways:

```
session:bob:phone   → gw-31
session:bob:laptop  → gw-87
```

Both receive the message. And there is a subtle one worth mentioning: **Alice's own other devices should receive it too**, so that the message she sent from her phone appears on her laptop. In a real implementation the loop skips the sending *device* and not the sending *user*.

### The registry will sometimes be wrong

It is a cache of a fast-changing fact, so consider the cases:

- **It says gw-87 and Bob left 20 seconds ago.** The push fails or goes into a dead socket
- **It says nothing and Bob connected 50 ms ago.** We treat him as offline
- **Redis lost the entry in a failover.** Same

Now the payoff for persisting first. **In every one of these cases, the message is safely stored as 4812.** Live delivery failed, Bob's device syncs a moment or an hour later and gets it. **So the registry does not have to be correct. It has to be usually right**, which is a much easier system to build. Saying that in an interview shows the pieces fit together in your head.

### How does the call reach the gateway?

Two common wirings, both fine:

- **Direct RPC** from the chat service to the gateway's internal address, as above
- **Pub/sub**: each gateway subscribes to a channel named after itself, and the service publishes to `gw-87`

### Presence, briefly

The same registry nearly gives you "Bob is online". Be careful, because presence is deceptively expensive: if Bob has 500 contacts and his flaky connection drops and returns ten times on a train, **naive presence broadcasts 10,000 updates.** Real systems debounce it, wait some seconds before declaring someone offline and only send it to people who currently have his conversation open.

### Reading the diagram

A new box: **session registry, bob → gw 87.** The label is literally a row of the table. Follow the full journey now: Alice's phone, gateway 12, chat service, store, registry, gateway 87, Bob. Seven hops, and you should be able to say what each one contributes.

### What an interviewer will push on

*"Alice and Bob are connected to different servers. How does her message reach him?"* A session registry maps each connected device to its gateway, with TTL-based expiry refreshed by heartbeats. The chat service looks up the recipient's devices and forwards to those gateways. If the lookup is stale, sync repairs it.

> **New words**
> - **Session registry:** a store mapping each connected device to the server holding its connection.
> - **Presence:** information about whether a user is currently online.
> - **Debounce:** waiting for a short quiet period before acting on a rapidly changing signal.

### Check yourself

**1. A gateway holding 200,000 connections loses power. How do its entries leave the registry?**
They expire, since nothing refreshes them. The devices also reconnect to other gateways and overwrite their entries.

**2. The registry incorrectly says Bob is offline when a message arrives. Is the message lost?**
No. It was persisted before delivery was attempted, and Bob's device will fetch it when it syncs.

## 5
### Bob's phone is off

It is 11 pm and Bob is asleep with his phone switched off. Alice sends *"got the tickets!!"*

Look at what our system does, **with no new code**:

1. Gateway receives it. Chat service persists it as **4820.** Alice gets her tick
2. Registry lookup for Bob's devices: **nothing**
3. Nothing is delivered

And the message is fine. It is row 4820 in conversation 77, waiting. **Because we persisted first, "offline" is not a special kind of failure.** It is just step 3 finding nobody home.

So there are two things left to design: **letting Bob know** and **getting him the messages when he returns.**

### Letting him know: push notifications

An app that is not running has no WebSocket. The only way to reach a closed app on a phone is through the operating system's own channel: **APNs** for iPhones and **FCM** for Android. The phone keeps one connection to Apple or Google, shared by all its apps.

When a device registers, it gives us a **push token.** When a recipient has no live connection, we send a notification through that:

```python
async def deliver_to_user(user, msg):
    devices = await registry.devices(user)
    if devices:
        await push_live(devices, msg)
    else:
        await notify_queue.put(
            user=user,
            conversation=msg.conversation_id,
            seq=msg.seq,
        )
```

A worker takes it from the queue and calls APNs or FCM. **It goes through a queue** because those are external services that can be slow or rate-limit us, and sending a chat message must not wait for Apple.

### Treat a push as a hint

This is the important framing. A push notification:

- may arrive **late**, or **not at all**
- may be **dropped** if the phone is off for long
- may be **collapsed**: ten messages can become one notification
- may be **disabled** by the user entirely

So it must never be the way the message is delivered. **Its job is to say "come and look".** The messages themselves come from the store.

### Getting him the messages: sync

At 7 am Bob turns his phone on and opens the app. The app keeps a small note locally: **the last sequence number it has for each conversation.** For conversation 77, that is 4812.

So on connecting, it asks:

```json
{ "sync": [ { "conversation": 77, "after": 4812 },
            { "conversation": 91, "after": 330 } ] }
```

And the server answers with a range read:

```sql
SELECT * FROM messages
WHERE conversation_id = 77 AND seq > 4812
ORDER BY seq
LIMIT 500;
```

Messages 4813 to 4820, in order, including *"got the tickets!!"* The app stores them, moves its note to 4820 and sends a receipt. **Alice's message gets its second tick at 7:00:02 am**, eight hours after she sent it.

### Why this little protocol is so good

"Give me everything after N" turns out to handle a long list of situations with one code path:

| Situation | What happens |
|---|---|
| Phone off overnight | Asks for after 4812 |
| 40 seconds in a lift | Asks for after 4819 |
| A push was never delivered | Irrelevant. The sync finds the message |
| Our gateway crashed mid-delivery | Reconnect, sync |
| **A brand new tablet** | Asks for after 0, newest first and paginated |

No per-device queues of undelivered messages, and no tracking on the server of who has seen what in order to deliver. **The client knows what it has, and asks for the rest.**

### When there are many conversations

Bob is in 300 conversations, and sending 300 cursors on every reconnect is wasteful. Real systems add a level: a per-user **inbox** that records which conversations have changed since his last visit, so he first asks "what changed?" and then syncs only those four. The idea is identical, one level up.

### A privacy note

What appears in a notification passes through Apple or Google and shows on a lock screen. Keep the payload minimal, and let users hide previews. With end-to-end encryption, the notification cannot contain the text at all and the app decrypts it on the device.

### Reading the diagram

A new box: **push, offline devices**, with an arrow from the chat service. Play Bob's night on the diagram. At 11 pm, which arrows are used? At 7 am, which? Notice that the message itself travels to Bob by the same path both times: **out of the store and through a gateway.** Push only rang the doorbell.

### What an interviewer will push on

*"How do offline users get their messages?"* Messages are already persisted with per-conversation sequence numbers. We send a push notification as a hint, and on reconnect the client requests everything after its last seen sequence number. Point out that the same mechanism repairs missed live deliveries.

> **New words**
> - **APNs / FCM:** Apple's and Google's services for delivering push notifications to devices.
> - **Push token:** an identifier that lets a server send notifications to a particular app on a particular device.
> - **Sync cursor:** the position a client has reached, sent to the server to request what came after.

### Check yourself

**1. A user's phone was offline for a week and received none of the push notifications. Which messages do they miss?**
None. On reconnect the app asks for everything after its last sequence number.

**2. Why send push notifications from a queue and not inline in the send path?**
The push services are external and can be slow or fail. Sending a message should not wait for them.

## 6
### Now put 12 people in it

Alice's family has a group. She posts *"lunch on Sunday?"*

Look at how little changes. It is one conversation with 12 members.

1. **Persist once**, as the next `seq` in that conversation. Not 12 copies
2. Ack Alice
3. **Loop over the 11 other members**, look up their devices and push to the connected ones. Queue notifications for the rest

The delivery loop from step 4 already iterated over members. **A group chat is nearly free**, at this size.

### Watch it grow

The cost is in step 3, and it is proportional to the number of members. Do the multiplication as the group grows, for a conversation where someone posts once a second:

| Members | Deliveries per message | Deliveries per second |
|---:|---:|---:|
| 2 | 1 | 1 |
| 12, a family | 11 | 11 |
| 256, a building's residents | 255 | 255 |
| 10,000, a company announcements channel | 10,000 | **10,000** |
| **500,000, a public channel for a cricket team** | **500,000** | **500,000** |

One person posting *"SIX!!!"* in the last row is **half a million deliveries.** And during a match, people post far more than once a second.

This should feel familiar. **It is the celebrity problem from the news feed lesson**: fan-out on write is wonderful until one write has an enormous audience.

### So split by size

**Small conversations: push to members**, as built. A family group, a team, most of what people use.

**Very large channels: let members pull.** And here is the observation that makes it cheap. Of the 500,000 members of the cricket channel, **how many have it open on their screen right now?** Perhaps 20,000. The other 480,000 need nothing delivered at all.

So for a large channel:

1. Persist the message in the channel's log, once
2. **Deliver live only to members who currently have the channel open**
3. Everyone else reads from the log **when they open it**, with the same "after N" request from step 5
4. Unread badges are computed, and not pushed: *the channel is at 88,412, you have read to 88,390, so show 22*

To support 2, a client tells its gateway "I am viewing channel 500", and each gateway keeps a local list of its viewers. **A message is then sent once per gateway and not once per person**: 100 internal messages, each fanned out to sockets locally.

```
message ──▶ gw-12 ──▶ 214 viewers
        ──▶ gw-31 ──▶ 187 viewers
        ──▶ gw-87 ──▶ 241 viewers
```

### Notifications need the same care

Nobody wants 500,000 push notifications for *"SIX!!!"*, least of all APNs. Large channels default to **notifying only on mentions.** It is a product decision that removes an infrastructure problem, and those are worth proposing.

### Ordering, again

The callout asks you to say how the sequence is assigned, and a group is where it matters. Two members press send in the same instant. **Who is first?**

Whoever's message the conversation's sequencer processes first. All writes for conversation 77 go to **one partition, with one leader**, which hands out 4821 and then 4822. Every member then renders 4821 above 4822.

It is not necessarily the order in which thumbs hit screens, and that does not matter. **What matters is that all 12 people see the same order.**

For a very hot channel, that single sequencer has a throughput limit. It is high, thousands of appends a second, and a channel that exceeds it usually needs a product answer, such as slow mode.

### Read receipts and typing

Two small features have the same shape and are worth a sentence:

- **Read receipts** in a group of 256, sent per message per reader, would be 65,000 events for one message. So store **one number per member: the highest `seq` they have read.** "Read by 41" is a count of members whose number is at least this message's
- **Typing indicators** are ephemeral. They are never persisted, go only to people viewing the conversation and are dropped freely under load

### Membership changes

One correctness question: Om is removed from the family group at 3 pm. **He must not receive messages sent after that, and his device must not be able to sync them.** So membership is checked on the server at sync time, and a membership record carries the range of `seq` the member is entitled to see. It is the read-time permission check again.

### Reading the diagram

No new boxes. Run two messages through the existing ones: *"lunch on Sunday?"* to a family of 12 and *"SIX!!!"* to half a million. **Which arrows does each use, and how many times?** If you can narrate that difference, you have the step.

### What an interviewer will push on

*"How does your design handle a channel with a million members?"* Do not fan out per member. Persist once, push live only to members who have the channel open, batched per gateway, let everyone else read on open and compute unread counts from sequence numbers. Restrict notifications to mentions.

> **New words**
> - **Fan-out:** delivering one message to many recipients.
> - **Read watermark:** the highest sequence number a member has read in a conversation.

### Check yourself

**1. How do you show "read by 41" in a group without storing a receipt per message per member?**
Store each member's highest read sequence number. Count the members whose number is at least the message's.

**2. A channel has 300,000 members and 5,000 currently viewing it. How many live deliveries should one message cause?**
About 5,000, grouped by gateway. The rest read it when they open the channel.

## 7
### The sentence that does most of the work

We have already used it, in step 5: **"give me everything after 4,812."** It is worth a step of its own, because it is what makes the whole system reliable, and because getting its details right is a good place to show depth.

### A day in Bob's life

Follow one phone and count the ways live delivery fails it.

| Time | What happens | What the app has | What it asks |
|---|---|---|---|
| 07:00 | Switched on | up to 4812 | after 4812 → **gets 4813–4820** |
| 08:15 | Metro, no signal for 25 min | up to 4820 | on reconnect, after 4820 → gets 4821–4826 |
| 11:40 | Our gateway 87 crashes | up to 4830 | reconnects to gw-44, after 4830 |
| 14:02 | **A live push of 4838 is lost. 4839 arrives** | 4837, then 4839 | **notices the hole**, after 4837 → gets 4838 |
| 19:30 | New tablet, first sign-in | nothing | newest 50, then older on scroll |

Five completely different events. **One mechanism.**

### The 14:02 row is the clever one

Look at it again. Nothing disconnected. The app was running happily and one message simply never arrived. Without sequence numbers, **Bob would never know.** He would read a conversation with a sentence missing.

With them, the client has a free integrity check:

```python
def on_message(conv, msg):
    last = local.last_seq(conv)

    if msg.seq <= last:
        return                      # already have it
    if msg.seq == last + 1:
        local.insert(conv, msg)     # the normal case
        return
    request_sync(conv, after=last)  # a gap. Go and ask
```

Three branches, and each is a case from the real world:

- **Lower or equal**: a duplicate. Ignore it
- **Exactly next**: append and render
- **Higher than next**: something is missing. **Fetch the gap**

Because `seq` has no holes within a conversation, "4839 after 4837" is proof of loss. This is the same idea as TCP's sequence numbers, moved up to the application.

### Deduplicate on the client

That is the callout, and it needs doing in both directions.

**Incoming.** The same message can arrive twice: once by live push and once in a sync that was already in flight. The `seq <= last` check, or a check on the message id, handles it.

**Outgoing**, which is subtler. When Alice taps send, her app shows the message immediately, greyed, before any server has seen it. Otherwise the app feels broken for 300 ms. A moment later, **the same message comes back from the server as 4812.** If the app simply inserts what it receives, she sees it twice.

So it matches on the `client_id` it generated:

```python
def on_confirmed(conv, msg):
    if local.has_pending(msg.client_id):
        local.replace_pending(msg.client_id, msg)  # grey → ✓
    else:
        local.insert(conv, msg)
```

The `client_id` has now done two jobs: stopping duplicates in the database in step 3, and on the screen here.

### Edits and deletes

A good follow-up question. Bob has up to 4900, and **Alice edits message 4812.** "Give me everything after 4900" will never tell him, because 4812 is before his cursor.

The answer: **an edit is itself an event in the log.**

```
4901  edit    target: 4812   body: "running 20 min late"
4902  delete  target: 4790
```

His next sync receives 4901 and applies it. Deletes are the same. **The log becomes a history of everything that happened to the conversation**, and syncing is replaying the part you missed.

### A new device should not download five years

Sync from zero needs a cap. The tablet asks for the **newest** 50 messages in its most recent conversations, renders in a second and loads older pages as Bob scrolls up, with the mirror-image query:

```sql
WHERE conversation_id = 77 AND seq < 4790
ORDER BY seq DESC
LIMIT 50
```

The same applies to someone returning after six months: beyond some gap, say 5,000 messages, the server says "too far behind" and the client resets to the newest page.

### Reading the diagram

The same boxes as the previous step. The mechanism lives in an arrow you can now imagine drawing: **from a gateway back to the messages store, labelled "after 4,812".** Trace the 14:02 row on the diagram, from the lost push to the repaired conversation.

### What an interviewer will push on

*"How does a client know it has missed a message?"* Sequence numbers are contiguous per conversation, so receiving 4839 when the last one held was 4837 reveals a gap, and the client fetches from 4837. Then mention dedupe by id and that edits and deletes are events in the same log.

> **New words**
> - **Gap detection:** noticing missing messages from a jump in sequence numbers.
> - **Optimistic rendering:** showing a user's action in the UI before the server has confirmed it.

### Check yourself

**1. A client's last message is 120 and it receives 124. What does it do?**
Requests everything after 120, since 121 to 123 are missing.

**2. A message the client already has is edited. How does the client find out on its next sync?**
The edit is recorded as a new event with a new sequence number that targets the old message, so it falls after the client's cursor.

## 8
### 3:12 pm, and gateway 87 is gone

The last step is the failure that is specific to systems with persistent connections, and it is one that only becomes obvious once you picture it.

Gateway 87 is holding **500,000 connections.** At 3:12 pm its kernel panics.

### The first second is fine

No messages are lost. They are in the store. Half a million apps notice their socket has closed and, being well-written apps, **decide to reconnect.**

### The next second is not

**All of them, at once.** Follow what each reconnection involves:

1. A TCP and TLS handshake with some other gateway. TLS is CPU-heavy
2. **Authenticating** the session, which is a call to the auth service
3. **Writing to the session registry**: I am now on gw-44
4. **Syncing**: "give me everything after N", for several conversations each
5. **Presence**: tell my contacts I am back online

Multiply each by 500,000, in a couple of seconds:

> 500,000 logins to auth, 500,000 registry writes, **perhaps 2 million range reads on the message store** and millions of presence events

The surviving gateways spike. The auth service, sized for a few thousand logins a second, **falls over.** Now reconnections fail, **so clients retry.** Gateway 44, overloaded by handshakes, misses heartbeats from its own 500,000 existing users, **who disconnect and join the stampede.**

One server died. **Ten minutes later the whole product is down.** This is a reconnection storm, a particular form of thundering herd.

### Defence 1: clients wait a random time

The single most effective fix is in the app and it is a few lines. **Do not reconnect immediately. Wait a random amount, and wait longer after each failure.**

```python
def reconnect_delay(attempt):
    cap = min(60, 2 ** attempt)      # 1, 2, 4, 8 … 60 s
    return random.uniform(0, cap)    # full jitter
```

With the first wait spread uniformly over, say, 30 seconds, **500,000 reconnections in one second become about 17,000 a second.** A thirty-times reduction, from `random.uniform`.

Both parts matter. Backoff without jitter keeps everyone synchronised: they all wait 4 seconds and then all return together.

### Defence 2: make coming back cheap

Look at the list of five again and remove work from it.

- **Skip authentication** with a signed **resume token** issued at the last connection, which a gateway can verify locally
- **Use TLS session resumption**, which makes the handshake much cheaper
- **Sync only what changed**: the per-user inbox from step 5 says which 2 of Bob's 300 conversations have anything new, and often the answer is none
- **Do not announce presence.** If someone reconnects within 30 seconds, they never appeared to go offline

A resume can cost a small fraction of a cold connect.

### Defence 3: let servers say no

A gateway should protect itself and its existing users by **limiting how many new connections it accepts per second**, and refusing the rest with a hint to come back later. A client turned away waits and tries again.

```python
if not new_conn_limiter.allow():
    return reject(retry_after=random.randint(5, 30))
```

This is load shedding. **Protecting the 500,000 people already connected to gw-44 matters more than accepting the next one quickly.**

### Defence 4: keep spare room

If 100 gateways each run at 95% of their connection capacity, **there is nowhere for gw-87's users to go.** Run them at perhaps 70%, so the fleet can absorb the loss of a few. N+1, from the capacity lesson.

And limit how many connections any one gateway may hold in the first place, because that number **is** the blast radius of its death.

### The failure you schedule yourself

Now the callout, which is the best insight in the step: **a deploy is this exact event.** Restarting all 100 gateways to ship a new version disconnects all 20 million devices. Do it carelessly and you have caused, on purpose, a storm forty times larger than the kernel panic.

So a gateway deploy is run as a slow, controlled version of the failure:

1. Take **one** gateway out of rotation, so it receives no new connections
2. **Drain it**: send its clients a "please reconnect" message over 10 to 15 minutes, a few hundred a second
3. When it is nearly empty, restart it
4. Move on to the next

A fleet deploy may take hours. That is fine, **and it is why step 2 of this lesson kept gateways separate and rarely changed.** It also has a pleasant side effect: every deploy is a rehearsal of the recovery path, so you know it works before a kernel panic tests it.

### The whole answer, in one minute

> "Devices hold WebSockets to a gateway tier, and a registry maps each device to its gateway. A sent message is persisted first, partitioned by conversation with a per-conversation sequence number, deduplicated on a client-generated id and only then acknowledged and delivered. Live delivery is best effort: offline users get a push as a hint, and any device catches up by asking for everything after its last sequence number. Large channels deliver only to current viewers. The main operational risk is reconnection storms, so clients back off with jitter, resumes are cheap and gateway deploys drain slowly."

### Reading the diagram

The complete system. Cross out gateway 87 and narrate the next sixty seconds for three people: someone who was connected to it, someone connected to gateway 12 and someone sending a message *to* a person who was on 87. If your narration contains no lost messages, and you can say why, you have the design.

### What an interviewer will push on

*"A connection server with half a million clients crashes. What happens?"* No data loss, because messages are persisted. The risk is the reconnection storm overloading auth, the registry and the store. Jittered backoff, resume tokens, admission limits on gateways and spare capacity. Then add that deploys are the same event and are drained slowly.

> **New words**
> - **Reconnection storm:** a surge of simultaneous reconnections after many clients are disconnected at once.
> - **Jitter:** randomness added to a delay so that clients do not act in step.
> - **Connection draining:** moving clients off a server gradually before taking it down.
> - **Resume token:** a signed token that lets a client re-establish a session without a full login.

### Check yourself

**1. 300,000 clients disconnect at once and each waits a random time between 0 and 60 seconds. Roughly what reconnection rate do the servers see?**
About 5,000 a second.

**2. Why is exponential backoff without jitter not enough?**
All clients disconnected at the same moment, so identical backoff delays make them retry at the same moments, in synchronised waves.

**3. Why can deploying the gateway tier cause an outage, and how is it avoided?**
Restarting a gateway drops its connections, so restarting many at once creates a storm. Drain and restart them one at a time, over an extended period.
