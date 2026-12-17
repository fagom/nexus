## 1
### The shape of the problem

Asha and Bilal are chatting in your app. Bilal types "running 10 minutes late" and presses send. It reaches your server in 50 milliseconds.

**Asha's phone should now show it. How?**

This is harder than it sounds, because of a basic fact about HTTP: **the client speaks first, always.** A browser or app opens a request, the server answers and that is the end of the conversation. Your server has news for Asha and no way to start talking to her. She has not asked it anything.

### Attempt 1: she keeps asking

The obvious solution. Her app asks, on a timer:

```javascript
setInterval(async () => {
  const msgs = await fetch("/messages?after=" + lastId);
  show(await msgs.json());
}, 1000);
```

This is **short polling**. It works, today, in an afternoon. Let us price it.

A million people have the app open. Each asks once a second: **a million requests a second.** How often is there actually a new message for them? Perhaps once a minute on average. So **59 out of every 60 requests are answered "nothing"**, and each of those still cost a request: headers, authentication, a database or cache lookup, a log line.

On Asha's phone, it also keeps the radio awake all day, which her battery notices.

And for all that, **the message is still late.** If Bilal's message arrives just after she polled, she waits almost a full second. Poll every 5 seconds to save money and the average delay becomes 2.5 seconds, which in a chat feels broken.

### Attempt 2: she asks, and we wait to answer

A neat improvement. She sends the request, and if there is nothing for her, **the server does not reply.** It holds the request open until a message arrives or 30 seconds pass.

```
Asha   → server:  anything new?
                  ... (12 seconds of silence) ...
Bilal  → server:  running 10 minutes late
server → Asha:    yes: "running 10 minutes late"
Asha   → server:  anything new?          (and wait again)
```

This is **long polling**. Delivery is now nearly instant and the empty responses are mostly gone. It works through any proxy that allows HTTP, which is why it is still a useful fallback.

Its costs: the server holds an open request per user anyway, every message is followed by a whole new HTTP request and in a busy chat you are back to constant requests.

### Where this is heading

Look at long polling and notice what it is really doing. **It is keeping a connection open so that the server has something to talk into.** It is simulating a permanent connection out of repeated requests. The natural next question: why not just keep a connection open?

### But polling is sometimes correct

Before moving on, it is worth not dismissing it, because interviewers like candidates who can say when the simple thing is enough.

| Feature | How fresh must it be? | Reasonable choice |
|---|---|---|
| "Is my report ready?" | Within 10 seconds, for one minute | **Poll** |
| Admin dashboard, 20 users | Within 30 seconds | **Poll** |
| Order status page | Within a few seconds | Poll or SSE |
| Chat messages | Under half a second | **A persistent connection** |
| Multiplayer cursor | Under 100 ms | **A persistent connection** |

The cost of polling is **clients × frequency.** Twenty clients every 30 seconds is nothing. A million clients every second is a data centre.

### Reading the diagram

User A, user B and a chat service, with no lines between them yet. The question for the rest of the lesson is how to draw the line from the service **to** user A, which is the direction HTTP does not naturally go.

### What an interviewer will push on

*"Why not just poll every second?"* Do the multiplication aloud: connected users times one request per second, compared with actual messages per second. Then mention the delay that remains and mobile battery. Finish with a case where you would poll, to show it is a choice.

> **New words**
> - **Polling:** a client repeatedly asking a server whether there is anything new.
> - **Long polling:** a client request that the server holds open until it has something to return or a timeout passes.
> - **Push:** the server sending data to a client without a new request from the client.

### Check yourself

**1. 200,000 clients poll every 2 seconds. How many requests a second is that?**
100,000.

**2. You poll every 4 seconds. What is the average extra delay before a user sees a new message?**
About 2 seconds, half the interval.

## 2
### Keep the line open

A phone call solves what letters cannot. You connect once, and then **either side can speak whenever it has something to say.** A **WebSocket** is that, for a browser or app.

### How it starts

It begins life as an ordinary HTTP request with a special question in it:

```http
GET /chat HTTP/1.1
Connection: Upgrade
Upgrade: websocket

HTTP/1.1 101 Switching Protocols
Connection: Upgrade
Upgrade: websocket
```

Status 101 means *agreed*. From this moment the same TCP connection is no longer doing HTTP. It carries small messages, called frames, **in both directions, for as long as it lives**: minutes or hours.

On the client it is very little code:

```javascript
const ws = new WebSocket("wss://chat.example.com");
ws.onmessage = (e) => show(JSON.parse(e.data));
ws.send(JSON.stringify({ to: "asha", text: "on my way" }));
```

### Asha and Bilal again

1. Asha opens the app. It opens a WebSocket. **It sits there, costing almost nothing.**
2. Bilal presses send. The text goes up *his* open connection.
3. The server writes it down *Asha's* open connection.
4. **Her screen updates, perhaps 80 ms after he pressed send.**

No asking, no empty responses, no new handshake per message. A message frame has a few bytes of overhead where an HTTP request has hundreds.

### The middle option: Server-Sent Events

There is a simpler tool for a common special case: **only the server needs to push.** Live scores, a progress bar, tokens streaming from an AI model.

SSE is a normal HTTP response that never finishes. The server keeps writing lines into it:

```http
HTTP/1.1 200 OK
Content-Type: text/event-stream

data: {"score": "1-0", "minute": 23}

data: {"score": "1-1", "minute": 67}
```

```javascript
const events = new EventSource("/match/88/live");
events.onmessage = (e) => update(JSON.parse(e.data));
```

It is one-way. In exchange it is plain HTTP, and **the browser reconnects automatically** and tells the server the last event id it saw.

### Choosing between the four

| | Short polling | Long polling | SSE | WebSocket |
|---|---|---|---|---|
| Direction | Client asks | Client asks | **Server → client** | **Both** |
| Delay | Up to the interval | Low | Low | Lowest |
| Open connection | No | Yes | Yes | Yes |
| Reconnects by itself | n/a | You write it | **Yes** | You write it |
| Good for | Rare checks | Fallback | Feeds, progress, scores | **Chat, games, collaboration** |

A simple rule: **if the client also sends frequently, WebSocket. If it only listens, try SSE first.**

### A new kind of server appears

Holding connections open changes what a server is like, and this is the system design part of the lesson.

- A normal web server is measured in **requests per second**, and each request is over in milliseconds.
- A WebSocket server is measured in **connections held at once**, and each lasts for hours. A tuned machine can hold something like 100,000 idle ones, the limit being mostly memory and file descriptors.

And it is **stateful**, after we worked so hard to make servers stateless. Asha's connection is on one particular machine. That cannot be helped, so we contain it: put the connections on a layer of servers called **gateways, whose only job is to hold sockets and pass messages**, and keep all the chat logic in ordinary stateless services behind them.

That split pays for itself. You deploy new chat logic twenty times a week without disconnecting anybody, and the gateways, which do disconnect people when restarted, change rarely.

### Two practical details

- **Heartbeats.** A phone that drives into a tunnel does not say goodbye, so the connection looks open for a long time. Both sides send a small ping every 30 seconds or so and drop connections that stop answering. It also stops proxies closing "idle" connections.
- **Authentication happens at connect time**, and the connection then lives for hours. Decide what happens when the user's session is revoked: the server has to close their sockets.

### Reading the diagram

New boxes: gateway-17 and gateway-4, both holding WebSockets. User A is connected to one and user B to the other. Trace B's message: up to gateway-4, into the chat service, and then it has to come down **on gateway-17**. How the chat service knows that is the next step.

### What an interviewer will push on

*"How many servers to hold 5 million concurrent connections?"* Reason from connections, not requests: at about 100,000 per gateway that is 50, then add room for failures and reconnect spikes, so perhaps 75 across three zones. Mention memory per connection as the thing you would measure.

> **New words**
> - **WebSocket:** a protocol providing a long-lived, two-way connection between a client and a server.
> - **SSE (Server-Sent Events):** a long-lived HTTP response over which the server pushes text events to the client.
> - **Gateway:** a server whose job is to hold client connections and relay messages.
> - **Heartbeat:** a periodic small message used to check that a connection is still alive.

### Check yourself

**1. An AI assistant streams its answer word by word to a web page. SSE or WebSocket?**
SSE is enough. The flow during the answer is server to client only.

**2. Why keep chat logic out of the servers that hold the sockets?**
Restarting a socket server disconnects its users. If logic changes often, separating it lets you deploy without cutting connections.

## 3
### The problem the diagram just created

Bilal is connected to gateway-4. Asha is connected to gateway-17. You have 50 gateways.

Bilal's message goes up his socket to gateway-4, which hands it to the chat service. The chat service saves it and is ready to deliver it. **Asha's open connection is in the memory of exactly one machine out of fifty. Which one?**

On a single server this question did not exist: there was a dictionary from user id to socket. Across machines, it is the central problem of any real-time system.

### Idea 1: tell everyone

Send every message to all 50 gateways. Each checks whether it holds Asha, and 49 throw the message away.

This works, and for a small system it is a legitimate answer. But count: 20,000 messages a second × 50 gateways is **a million deliveries a second to move 20,000 messages.** And adding gateways to hold more users increases the work each one does, so it stops scaling exactly when you scale.

### Idea 2: write it down

Keep a shared lookup of **who is connected where.** It is called a session registry, or presence store, and Redis is a natural home for it.

```
user:asha   → gateway-17
user:bilal  → gateway-4
user:chen   → gateway-31
```

The gateways maintain it:

```python
def on_connect(user, socket):
    local[user.id] = socket
    redis.set(f"conn:{user.id}", MY_ID, ex=90)

def on_heartbeat(user):
    redis.expire(f"conn:{user.id}", 90)

def on_disconnect(user):
    local.pop(user.id, None)
    redis.delete(f"conn:{user.id}")
```

Note `ex=90`. **The entry expires by itself unless heartbeats keep refreshing it.** If gateway-17 loses power, it will never run `on_disconnect`, and without the expiry the registry would claim for ever that Asha is there.

### Follow the message end to end

1. Bilal's phone → gateway-4: *"running 10 minutes late", to Asha*, with a client-generated message id
2. gateway-4 → chat service
3. **Chat service saves the message to the database**
4. Chat service → Bilal: *saved.* His app shows one tick
5. **Chat service → registry:** where is Asha? → *gateway-17*
6. **Chat service → gateway-17:** deliver this to Asha
7. gateway-17 finds her socket in its local map and writes the message into it
8. Asha's app shows it and sends back *received*. Bilal's app shows two ticks

All of it takes tens of milliseconds.

### Why step 3 comes before step 6

This ordering is worth defending out loud. **Store the message first, then try to deliver it.** Delivery over a socket is best effort: the gateway may crash, the phone may have just lost signal. If the message exists only in flight, those events lose it. If it is stored, the worst case is that it arrives late, when she reconnects.

The general principle: **the database is the truth, and the socket is a fast notification that the truth changed.**

### The registry can be wrong

It is a cache of a fast-changing fact, so consider the races:

- **It says 17 and she has just reconnected to 31.** gateway-17 replies "I don't have her". Look up again, or fall through to the offline path. She will catch up from storage.
- **She has two devices**, a phone and a laptop. So the value must be a *set* of connections, and the message goes to each.
- **The message was delivered twice**, because of a retry. The client dedupes on the message id.

None needs exotic machinery, and mentioning one of them unprompted is a good signal.

### Group chats

A message to a group of 8 is eight lookups and up to eight deliveries. Fine. A message to a channel with 200,000 members is a different problem: you would not do 200,000 registry lookups. Large channels flip the model: **gateways subscribe to the channel** if they hold any member of it, the message is published once to each interested gateway and each gateway fans out locally to its own sockets. So a design often has both, chosen by audience size.

### Reading the diagram

A new box: the session registry, with `A → gateway-17`. Follow the arrows in order: B sends to gateway-4, up to the chat service, **a lookup** to the registry and a deliver to gateway-17. Four hops, and the lookup is the one that makes it possible.

### What an interviewer will push on

*"Messages in a conversation sometimes appear out of order on the receiving phone."* Two senders, different gateways and different paths, so arrival order is not meaningful. Assign a per-conversation sequence number when the message is stored, and have clients display by that number. Do not order by the senders' clocks.

> **New words**
> - **Session registry:** a shared store mapping each online user to the server holding their connection.
> - **Fan-out:** delivering one message to many recipients.
> - **Best effort:** attempted without a guarantee of success.

### Check yourself

**1. Why does the registry entry have a TTL?**
A gateway that crashes cannot remove its entries. Without expiry, the registry would keep routing messages to a dead machine.

**2. Should the chat service deliver over the socket first and save to the database afterwards, for speed?**
No. If anything fails in between, the message is lost. Save first, then deliver.

## 4
### Most of your users are not connected

Bilal sends "running 10 minutes late". The chat service looks Asha up in the registry. **There is no entry.**

This is not an error case. It is the *normal* case. Phones close apps in the background within minutes, laptops are shut and people sleep. At any moment a large share of your users have no connection at all. A real-time design that only works for connected users is half a design.

There are two jobs to do, and they are separate:

1. **Make sure she eventually gets the message.**
2. **Let her know there is something to come and look at.**

### Job 1 is already done

This is the payoff from storing before delivering. The message is in the database. So when Asha opens the app, the app says what it last saw:

```javascript
ws.onopen = () => ws.send(JSON.stringify({
  type: "sync",
  after: { "conv:991": 4182 },
}));
```

*In conversation 991, I have everything up to message 4182.* The server returns 4183 onwards. **Her history is complete however long she was away**, five minutes or five months.

### This needs the right kind of id

For "everything after 4182" to be a meaningful request, messages need **a sequence number that increases within the conversation**, assigned by the server when it stores them. With that, the client can also detect a hole on its own:

```
received:  4183, 4184, 4186
                      ↑ where is 4185?  → ask for it
```

This one field gives you catch-up, gap detection and correct display order. It is a good thing to put in your data model in an interview before being asked.

### The same mechanism covers short outages

Notice that "Asha was offline for a week" and "Asha's train went through a tunnel for 20 seconds" are **the same case.** Both end with a reconnect and a `sync` from her last sequence number. You do not write two code paths. That is a strong argument for the design: the recovery path is exercised constantly, so it works on the day you need it.

### Job 2: the push notification

Her app is not running, so we cannot reach it. But her phone keeps **one** connection open to Apple or Google at all times, shared by all her apps. We borrow it.

1. When she installed the app, it registered and received a **device token**, which it sent to us.
2. The chat service finds no registry entry for her.
3. It calls APNs (Apple) or FCM (Google): *"deliver this alert to this token."*
4. Her lock screen lights up: **"Bilal: running 10 minutes late".**
5. She taps it. The app opens, connects and syncs.

### What push is and is not

It is tempting to treat a push notification as the delivery mechanism. It is not.

| | Push notification | Sync on reconnect |
|---|---|---|
| Purpose | **Get her attention** | **Get her the data** |
| Guaranteed to arrive? | **No.** It may be delayed, merged or dropped, or she may have disabled it | Yes, once she connects |
| Carries | A short preview | Everything |
| If it fails | She sees the message later | |

So the rule: **nothing may depend on a push arriving.** If every notification were lost tonight, every message must still be there tomorrow.

### Details that make it good

- **Do not push if she is active on her laptop.** Check all of her connections first, or she is buzzed for a message she is reading.
- **Collapse bursts.** Bilal sends nine short messages in a row. That should be one notification, "9 new messages from Bilal", and not nine buzzes.
- **Send pushes through a queue**, since APNs and FCM are external services that are sometimes slow. The chat path must not wait for them.
- **Delete dead tokens.** When the provider says a token is no longer valid, stop using it.
- **Think about the lock screen.** For private content, the preview may need to say only "New message".

### Reading the diagram

A new branch from the chat service to "push notifications (if offline)". The label's two words are the logic: the registry lookup succeeded, go left to a gateway. It found nothing, take this arrow. Either way, the message was already stored.

### What an interviewer will push on

*"A user says they got the notification for a message and when they opened the app the message wasn't there."* A nice race. The push was sent before the write was visible to the read path, for example a read replica that was lagging when the app synced. Send the push only after the commit, and have the sync read from a source that has it, or include the sequence number in the push so the client knows to wait for it.

> **New words**
> - **Device token:** an identifier that lets a push service deliver notifications to one app on one device.
> - **APNs / FCM:** Apple Push Notification service / Firebase Cloud Messaging, the push services for iOS and Android.
> - **Sequence number:** a counter assigned to messages in order, used to detect gaps and resume.

### Check yourself

**1. A user's phone was off for three days. What brings their chat up to date?**
When the app connects, it asks for messages after the last sequence number it has for each conversation. Push notifications play no part in correctness.

**2. Why per-conversation sequence numbers and not timestamps for catch-up?**
Sequence numbers are unambiguous and gapless within a conversation. Timestamps can collide, clocks differ and a missing message is undetectable.

## 5
### The night a gateway dies

gateway-17 is holding **100,000 open WebSockets** and humming along. At 8:14 pm its hardware fails.

In a stateless web tier, a dead server is a non-event. Follow what this one does.

1. **100,000 connections drop in the same instant.**
2. Every one of those apps has sensible code: *"Disconnected? Reconnect."*
3. **All 100,000 reconnect within the same second.**
4. Each reconnect is a TLS handshake, an authentication check, a registry write and a sync query against the database.
5. The other gateways, which normally see 500 new connections a second, receive **100,000.** Their CPUs saturate on handshakes. The auth service times out. The database is hit by 100,000 sync queries.
6. A second gateway becomes unresponsive under the load. **It drops its 100,000 connections.**
7. Now there are 200,000 clients reconnecting.

One machine failed and the whole service is going down. This is a **reconnect storm**, a form of the thundering herd, and the thing that is attacking us is **our own well-behaved clients, all doing the same thing at the same moment.**

### Fix 1: make them not do it at the same moment

The most important fix is in the client, and it is a few lines. Wait a **random** time before reconnecting, and wait longer after each failure:

```javascript
function reconnectDelay(attempt) {
  const cap = 60_000;
  const max = Math.min(cap, 1000 * 2 ** attempt);
  return Math.random() * max;
}
```

`2 ** attempt` doubles the window each time: 1 s, 2 s, 4 s, up to a minute. That is **exponential backoff.** `Math.random()` picks a different moment inside the window for each client. That is **jitter.**

Spread 100,000 reconnects over 30 seconds and the gateways see about **3,300 a second** and not 100,000. Uncomfortable and survivable.

Backoff without jitter does not work, and it is worth seeing why: if all clients wait exactly 2 seconds, **they all come back together 2 seconds later.** The randomness is the active ingredient.

### Fix 2: make reconnecting cheap, and limit it

- **Cheap sync.** A client that was gone for 10 seconds should need one small indexed query, "anything after 4182?", and often the answer is nothing.
- **Admission control.** Each gateway accepts at most so many new connections a second and tells the rest to come back later. It is far better for some clients to wait 20 seconds than for the gateway to fall over and disconnect everybody it holds.
- **Headroom.** If you run gateways at 95% of their connection limit, there is nowhere for a failed peer's users to go. Run them at perhaps 60 to 70%.

### Fix 3: remember that deploys are failures too

Here is the version of this incident that is self-inflicted. You ship a new gateway release, and the deploy restarts all 50. **You have just disconnected every user you have.**

So drain them:

1. Take gateway-17 out of the load balancer, so it gets no new connections.
2. Tell its clients, a few thousand at a time, *"please reconnect"*. They move to other gateways over several minutes.
3. When it is nearly empty, restart it.
4. Move on to the next.

A gateway deploy might take an hour. That is fine, and it is another reason to keep logic out of gateways so that they are deployed rarely.

### Fix 4: do not trust the dead to clean up

gateway-17 did not delete its 100,000 registry entries on the way out. The short TTL from step 3 handles it: entries for the dead machine disappear within a minute or two, and each client's reconnect overwrites its own entry sooner. Until then, deliveries to 17 fail and fall through to "store and push", which is safe.

### How to size the whole thing

For an interview, count connections and then plan for a failure:

- 5 million concurrent users
- 100,000 connections per gateway at most, **run at 65,000**
- 5,000,000 / 65,000 ≈ **77 gateways**, spread over 3 zones
- Check the bad day: **lose a zone**, a third of them. The survivors must absorb about 1.7 million reconnects, so reconnect limits and jitter decide whether that takes two minutes or becomes an outage

### The whole design in thirty seconds

> "Clients hold a WebSocket to a fleet of gateways that do nothing but hold connections. A message is persisted with a per-conversation sequence number, then routed through a registry to the recipient's gateway, or turned into a push notification if they're offline. Clients sync from their last sequence number on every reconnect, so delivery is recoverable. The main operational risk is reconnect storms, so clients back off with jitter, gateways cap accepts and deploys drain gradually."

### Reading the diagram

The finished system. Put your thumb over gateway-17 and narrate the next two minutes: what A's phone does, what happens to a message sent to A meanwhile and how A gets it. If you can tell that story, you can handle this question in an interview.

### What an interviewer will push on

*"After a brief network blip in one zone, your auth service fell over. Why auth?"* Because every reconnecting client re-authenticates. A blip converted steady, long-lived connections into a spike of logins. Options: cheap token verification that needs no call to auth, a short-lived resume token for reconnects and jitter plus admission control at the gateways.

> **New words**
> - **Reconnect storm:** a large number of clients reconnecting simultaneously after a failure.
> - **Exponential backoff:** increasing the wait between attempts, typically by doubling.
> - **Jitter:** randomness added to a delay so that clients do not act in lockstep.
> - **Draining:** moving work or connections off a server gradually before stopping it.

### Check yourself

**1. Every client is changed to wait exactly 5 seconds before reconnecting. Is the storm fixed?**
No. It is the same storm, 5 seconds later. The delay must be randomised per client.

**2. 60,000 clients reconnect with a random delay between 0 and 30 seconds. Roughly what rate do the gateways see?**
About 2,000 connections a second.

**3. Why deploy gateways by draining them when API servers can simply be restarted in a rolling fashion?**
An API server holds only requests that last milliseconds. A gateway holds connections that last hours, and restarting it disconnects all of those users at once.
